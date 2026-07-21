import time, sys
from part3 import send_query, get_answer, get_nameserver_ip, get_nameserver, TYPE_A, TYPE_NS

# cache: (name_bytes_lowercase, record_type) -> (data, expiry_timestamp)
# ns records are stored as (list_of_ns_names, expiry) so all nameservers for a zone are kept
cache = {}

# set to a small number to force fast ttl expiry (useful for testing)
TTL_OVERRIDE = None


def cache_store(records):
    # stores all records into the cache. skips ttl records that are 0
    now = time.time()
    for r in records:
        if r.ttl == 0:
            continue
        ttl = TTL_OVERRIDE if TTL_OVERRIDE is not None else r.ttl
        key = (r.name.lower(), r.type_)
        if r.type_ == TYPE_NS:
            # puts all ns names for a zone into a list
            existing = cache.get(key)
            ns_list = existing[0] if existing else []
            if r.data not in ns_list:
                cache[key] = (ns_list + [r.data], now + ttl)
        else:
            cache[key] = (r.data, now + ttl)


def cache_get(name, type_):
    # return cached data if present and not yet expired, otherwise None
    key = (name.lower() if isinstance(name, bytes) else name.lower().encode(), type_)
    entry = cache.get(key)
    if entry:
        data, expires = entry
        if time.time() < expires:
            return data
        del cache[key]  # expired -> remove stale entry
    return None


def find_cached_ns_ip(domain_name):
    # walk up the domain hierarchy looking for a cached ns + glue ip pair
    parts = domain_name.encode().split(b'.')
    for i in range(len(parts)):
        zone = b'.'.join(parts[i:])
        entry = cache.get((zone, TYPE_NS))
        if entry:
            ns_list, expires = entry
            if time.time() >= expires:
                del cache[(zone, TYPE_NS)]
                continue
            for ns in ns_list:
                ip = cache_get(ns, TYPE_A)
                if ip:
                    print(f'[cache] reusing cached ns for zone "{zone.decode()}": {ip}')
                    return ip
    return None

# modified resolve function with cacheing
def resolve(domain_name, record_type):
    # return a cached final answer if available
    if (cached := cache_get(domain_name, record_type)):
        print(f'[cache hit] {domain_name} -> {cached}')
        return cached

    # start from a known cached nameserver if possible, else root
    nameserver = find_cached_ns_ip(domain_name) or '198.41.0.4'

    while True:
        print(f'querying {nameserver} for {domain_name}')
        response = send_query(nameserver, domain_name, record_type)

        # cache every record we learn: answers, ns referrals, and glue a records
        cache_store(response.answers + response.authorities + response.additionals)

        if (ip := get_answer(response)):
            return ip
        elif (ns_ip := get_nameserver_ip(response)):
            nameserver = ns_ip
        elif (ns_domain := get_nameserver(response)):
            nameserver = resolve(ns_domain, TYPE_A)
        else:
            raise Exception('something went wrong')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        print('usage: python phase2resolver.py <domain>')
        sys.exit(1)
    print(resolve(sys.argv[1], TYPE_A))
