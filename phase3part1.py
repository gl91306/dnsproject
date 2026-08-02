import random
import socket
import struct
import time, sys
from io import BytesIO

from part2 import DNSPacket, DNSRecord, parse_header, parse_question, decode_name, ip_to_string
from part3 import build_query

# RFC 1035 section 3.2.2 record type values
TYPE_A = 1
TYPE_NS = 2
TYPE_MD = 3
TYPE_MF = 4
TYPE_CNAME = 5
TYPE_SOA = 6
TYPE_MB = 7
TYPE_MG = 8
TYPE_MR = 9
TYPE_NULL = 10
TYPE_WKS = 11
TYPE_PTR = 12
TYPE_HINFO = 13
TYPE_MINFO = 14
TYPE_MX = 15
TYPE_TXT = 16

CLASS_IN = 1

RECORD_TYPES = {
    "A": TYPE_A,
    "NS": TYPE_NS,
    "MD": TYPE_MD,
    "MF": TYPE_MF,
    "CNAME": TYPE_CNAME,
    "SOA": TYPE_SOA,
    "MB": TYPE_MB,
    "MG": TYPE_MG,
    "MR": TYPE_MR,
    "NULL": TYPE_NULL,
    "WKS": TYPE_WKS,
    "PTR": TYPE_PTR,
    "HINFO": TYPE_HINFO,
    "MINFO": TYPE_MINFO,
    "MX": TYPE_MX,
    "TXT": TYPE_TXT,
}

TYPE_NAMES = {number: name for name, number in RECORD_TYPES.items()}

# These records contain one encoded DNS domain name in RDATA.
DOMAIN_NAME_TYPES = {
    TYPE_NS,
    TYPE_MD,
    TYPE_MF,
    TYPE_CNAME,
    TYPE_MB,
    TYPE_MG,
    TYPE_MR,
    TYPE_PTR,
}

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

# Record-type translation

def record_type_from_name(type_name):
    # Translate a record name such as 'MX' into its numeric DNS type.
    normalized = type_name.strip().upper()

    if normalized not in RECORD_TYPES:
        valid = ", ".join(RECORD_TYPES)
        raise ValueError(
            f"Unsupported record type '{type_name}'. Supported types: {valid}"
        )

    return RECORD_TYPES[normalized]


def record_type_to_name(type_number):
    # Translate a numeric record type into a readable name.
    return TYPE_NAMES.get(type_number, f"TYPE{type_number}")


def parse_dns_packet(data):
    reader = data if isinstance(data, BytesIO) else BytesIO(data)

    header = parse_header(reader)

    questions = [
        parse_question(reader)
        for _ in range(header.num_questions)
    ]

    answers = [
        parse_record(reader)
        for _ in range(header.num_answers)
    ]

    authorities = [
        parse_record(reader)
        for _ in range(header.num_authorities)
    ]

    additionals = [
        parse_record(reader)
        for _ in range(header.num_additionals)
    ]

    return DNSPacket(
        header,
        questions,
        answers,
        authorities,
        additionals
    )
    
def send_query(server, domain_name, record_type):
    query = build_query(domain_name, record_type)

    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(15)

        sock.sendto(query, (server, 53))

        response_data, _ = sock.recvfrom(4096)

    return parse_dns_packet(response_data)


# RDATA helpers
def decode_name_text(reader):
    # Decode a DNS name and return normal text instead of bytes.
    return decode_name(reader).decode("utf-8")


def read_character_string(reader, end_position=None):
    # Read one DNS <character-string>: one length byte followed by data.
    if end_position and reader.tell() >= end_position:
        return ""

    length_data = reader.read(1)
    
    length = length_data[0]

    value = reader.read(length)
    if len(value) != length:
        raise ValueError("Incomplete DNS character-string")

    return value.decode("utf-8")


def parse_soa_record(reader):
    primary_nameserver = decode_name_text(reader)
    responsible_mailbox = decode_name_text(reader)

    numeric_data = reader.read(20)

    serial, refresh, retry, expire, minimum = struct.unpack("!IIIII", numeric_data)

    return {
        "primary_nameserver": primary_nameserver,
        "responsible_mailbox": responsible_mailbox,
        "serial": serial,
        "refresh": refresh,
        "retry": retry,
        "expire": expire,
        "minimum": minimum,
    }


def parse_wks_record(reader, data_len):
    if data_len < 5:
        raise ValueError("WKS record must contain at least five bytes")

    address = ip_to_string(reader.read(4))
    protocol_data = reader.read(1)

    return {
        "address": address,
        "protocol": protocol_data[0],
        "bitmap": reader.read(data_len - 5),
    }


def parse_hinfo_record(reader, rdata_end):
    return {
        "cpu": read_character_string(reader, rdata_end),
        "os": read_character_string(reader, rdata_end),
    }


def parse_minfo_record(reader):
    return {
        "responsible_mailbox": decode_name_text(reader),
        "error_mailbox": decode_name_text(reader),
    }


def parse_mx_record(reader):
    preference_data = reader.read(2)
    if len(preference_data) != 2:
        raise ValueError("Incomplete MX preference field")

    preference = struct.unpack("!H", preference_data)[0]
    exchange = decode_name_text(reader)

    return {
        "preference": preference,
        "exchange": exchange,
    }


def parse_txt_record(reader, rdata_end):
    strings = []

    while reader.tell() < rdata_end:
        strings.append(read_character_string(reader, rdata_end))

    return strings


# Resource-record and packet parsing
# This parse_record overrides Part 3's A/NS-only parser.

def parse_record(reader):
    name = decode_name(reader)
    data = reader.read(10)
    type_, class_, ttl, data_len = struct.unpack("!HHIH", data)

    rdata_start = reader.tell()
    rdata_end = rdata_start + data_len

    if type_ == TYPE_A:
        data = ip_to_string(reader.read(data_len))

    elif type_ in DOMAIN_NAME_TYPES:
        data = decode_name_text(reader)

    elif type_ == TYPE_SOA:
        data = parse_soa_record(reader)

    elif type_ == TYPE_NULL:
        data = reader.read(data_len)

    elif type_ == TYPE_WKS:
        data = parse_wks_record(reader, data_len)

    elif type_ == TYPE_HINFO:
        data = parse_hinfo_record(reader, rdata_end)

    elif type_ == TYPE_MINFO:
        data = parse_minfo_record(reader)

    elif type_ == TYPE_MX:
        data = parse_mx_record(reader)

    elif type_ == TYPE_TXT:
        data = parse_txt_record(reader, rdata_end)

    else:
        data = reader.read(data_len)

    reader.seek(rdata_end)

    return DNSRecord(name, type_, class_, ttl, data)


# Response-selection helpers
# These replace Part 3's A-only get_answer behavior.

def get_answers(packet, requested_type):
    # Return every answer whose type matches the requested type.
    return [
        record.data
        for record in packet.answers
        if record.type_ == requested_type
    ]

def get_answer(packet, requested_type=TYPE_A):
    answers = get_answers(packet, requested_type)
    return answers[0] if answers else None


def get_cname(packet):
    # Return the first CNAME target in the answer section.
    return get_answer(packet, TYPE_CNAME)


def get_nameserver_ip(packet):
    # Return the first IPv4 glue address from the additional section.
    for record in packet.additionals:
        if record.type_ == TYPE_A:
            return record.data

def get_nameserver(packet):
    # Return the first NS referral from the authority section.
    for record in packet.authorities:
        if record.type_ == TYPE_NS:
            return record.data

def get_rcode(packet):
    # Extract the four-bit DNS response code from the header flags.
    return packet.header.flags & 0x000F


# Iterative resolver

def resolve(domain_name, record_type, _depth=0, _visited=None):
    # Resolve one domain iteratively from a root server.
    # Returns a list because a DNS answer can contain multiple records of the requested type.
    
    if isinstance(record_type, str):
        record_type = record_type_from_name(record_type)

    if _depth > 20:
        raise RuntimeError("Maximum DNS resolution depth exceeded")

    if _visited is None:
        _visited = set()

    visit_key = (domain_name.lower(), record_type)

    _visited.add(visit_key)

    nameserver = find_cached_ns_ip(domain_name) or '198.41.0.4'

    while True:
        print(
            f"Querying {nameserver} for {domain_name} "
            f"({record_type_to_name(record_type)})"
        )

        response = send_query(nameserver, domain_name, record_type)

        # cache everything learned from this response so later hops skip root/TLD
        cache_store(response.answers + response.authorities + response.additionals)

        answers = get_answers(response, record_type)
        if answers:
            return answers

        # An alias must be resolved using the originally requested type.
        cname = get_cname(response)
        if cname:
            # if the same response already includes A records for the cname target,
            # return them directly without starting a new resolution cycle
            inline = [r.data for r in response.answers if r.name.lower() == cname.lower().encode() and r.type_ == record_type]
            if inline:
                return inline
            return resolve(cname, record_type, _depth=_depth + 1, _visited=_visited)

        # Prefer glue records when the referral supplies one directly.
        nameserver_ip = get_nameserver_ip(response)
        if nameserver_ip:
            nameserver = nameserver_ip
            continue

        # Otherwise resolve the referred nameserver's own A record first.
        nameserver_domain = get_nameserver(response)
        if nameserver_domain:
            ns_addresses = resolve(nameserver_domain, TYPE_A, _depth=_depth + 1, _visited=_visited)

            if not ns_addresses:
                raise LookupError(
                    f"Could not find an address for nameserver"
                    f"{nameserver_domain}"
                )

            nameserver = ns_addresses[0]
        else :
            raise LookupError(
                f"No {record_type_to_name(record_type)} record or referral "
                f"was returned for {domain_name}"
            )


# Output formatting and command-line entry point

def format_answer(answer):
    # Make structured record data readable when printed.
    if isinstance(answer, bytes):
        return answer.hex()

    if isinstance(answer, list):
        return " | ".join(str(value) for value in answer)

    if isinstance(answer, dict):
        return ", ".join(
            f"{key}={value}"
            for key, value in answer.items()
        )

    return str(answer)




def main():
    if len(sys.argv) != 3:
        print("Usage: python phase3part1resolver.py <domain> <record-type>")
        print("Example: python phase3part1resolver.py gmail.com MX")
        print("Supported types: " + ", ".join(RECORD_TYPES))
        return 1

    domain_name = sys.argv[1]

    try:
        record_type = record_type_from_name(sys.argv[2])
        answers = resolve(domain_name, record_type)

        print("\nAnswer(s):")
        for answer in answers:
            print(format_answer(answer))

        return 0

    except (ValueError, LookupError, RuntimeError, socket.timeout) as error:
        print(f"Error: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())