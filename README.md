Team Group 7

Members:
- Geo Lalu
- Alisher Nurmatov


  _____  _                       ____             
 |  __ \| |                     / __ \            
 | |__) | |__   __ _ ___  ___  | |  | |_ __   ___ 
 |  ___/| '_ \ / _` / __|/ _ \ | |  | | '_ \ / _ \
 | |    | | | | (_| \__ \  __/ | |__| | | | |  __/
 |_|    |_| |_|\__,_|___/\___|  \____/|_| |_|\___|
                                                  
phase 1 - test cases and results:

how it works:
  resolver.py walks root -> TLD -> authoritative server using only socket
  and struct, then prints the IP All the functions are imported from parts
  1 to 3 and resolver.py simply gets the argv[1] and calls resolve

----------------------------------------------
1. Several different domains resolving correctly (compare against dig)

COMMAND: python resolver.py example.com
OUTPUT:
  Querying 198.41.0.4 for example.com
  Querying 192.41.162.30 for example.com
  Querying 108.162.192.162 for example.com
  104.20.23.154

COMMAND: python resolver.py google.com
OUTPUT:
  Querying 198.41.0.4 for google.com
  Querying 192.41.162.30 for google.com
  Querying 216.239.34.10 for google.com
  142.251.32.174

COMMAND: python resolver.py cloudflare.com
OUTPUT:
  Querying 198.41.0.4 for cloudflare.com
  Querying 192.41.162.30 for cloudflare.com
  Querying 162.159.0.33 for cloudflare.com
  104.16.132.229

DIG VERIFICATION (dig <domain> +short):
  dig example.com +short   -> 104.20.23.154  (exact match)
  dig google.com +short    -> 142.251.218.78  (valid; differs due to load balancing)
  dig cloudflare.com +short -> 104.16.133.229 / 104.16.132.229  (exact match for one address)

explanation:
pass - all three returned valid A records. example.com and cloudflare.com
matched dig exactly; google.com was diffrent due to load balancing.

----------------------------------------------
2. A domain with multiple A records (google.com)

COMMAND: python resolver.py google.com
OUTPUT:
  Querying 198.41.0.4 for google.com
  Querying 192.41.162.30 for google.com
  Querying 216.239.34.10 for google.com
  142.251.32.174

DIG VERIFICATION:
  dig google.com +short -> 142.251.218.142 (different address, same valid pool)

explanation:
pass - returned a valid A record. the differences from dig were expected for
large domains that serve many addresses.


----------------------------------------------
3. A subdomain (www.example.com)

COMMAND: python resolver.py www.example.com
OUTPUT:
  Querying 198.41.0.4 for www.example.com
  Querying 192.41.162.30 for www.example.com
  Querying 108.162.192.162 for www.example.com
  104.20.23.154

DIG VERIFICATION:
  dig www.example.com +short -> 172.66.147.243 / 104.20.23.154 (second address matches)

explanation:
pass - it correctly resolved the subdomain. 104.20.23.154 matched one of dig's addresses.


----------------------------------------------
4. A nonexistent domain (error case)

COMMAND: python resolver.py this-domain-should-not-exist-12345.com
OUTPUT:
  Querying 198.41.0.4 for this-domain-should-not-exist-12345.com
  Querying 192.41.162.30 for this-domain-should-not-exist-12345.com
  Traceback (most recent call last):
    File "resolver.py", line 6, in <module>
      resolved = resolve(website_name, 1)
    File "part3.py", line 133, in resolve
      raise Exception('something went wrong')
  Exception: something went wrong

DIG VERIFICATION:
  dig this-domain-should-not-exist-12345.com
  -> status: NXDOMAIN, ANSWER: 0, AUTHORITY: 1 (SOA record from .com TLD)

explanation:
pass - raised an exception instead of returning a wrong IP.
dig confirmed NXDOMAIN.


----------------------------------------------
5. A malformed / invalid hostname (invalid..domain.com)

COMMAND: python resolver.py invalid..domain.com
OUTPUT:
  Querying 198.41.0.4 for invalid..domain.com
  Traceback (most recent call last):
    File "resolver.py", line 6, in <module>
      resolved = resolve(website_name, 1)
    File "part3.py", line 133, in resolve
      raise Exception('something went wrong')
  Exception: something went wrong

DIG VERIFICATION:
  dig invalid..domain.com
  -> dig: 'invalid..domain.com' is not a legal name (empty label)

explanation:
pass - raised an exception. the empty label is rejected by nameservers so
no IP is returned. dig flagged it as a syntax error without sending a query.


----------------------------------------------
6. Repeated lookups of the same domain (no caching - each call walks from root)

COMMAND (run twice): python resolver.py example.com
OUTPUT (run 1):
  Querying 198.41.0.4 for example.com
  Querying 192.41.162.30 for example.com
  Querying 108.162.192.162 for example.com
  172.66.147.243

OUTPUT (run 2):
  Querying 198.41.0.4 for example.com
  Querying 192.41.162.30 for example.com
  Querying 108.162.192.162 for example.com
  104.20.23.154

DIG VERIFICATION:
  dig example.com +short -> 172.66.147.243 / 104.20.23.154 (both addresses are valid)

explanation:
pass - both runs returned valid addresses. the full query trace on each
run confirms no caching.


----------------------------------------------
7. A large domain with its own authoritative infrastructure (amazon.com)

COMMAND: python resolver.py amazon.com
OUTPUT:
  Querying 198.41.0.4 for amazon.com
  Querying 192.41.162.30 for amazon.com
  Querying 205.251.193.8 for amazon.com
  98.87.170.74

DIG VERIFICATION:
  dig amazon.com +short -> 98.87.170.71 / 98.87.170.74 / 98.82.161.185

explanation:
pass - walked Amazon's own nameservers (205.251.193.x).
98.87.170.74 matched dig's output.


################################################################

  _____  _                      _______            
 |  __ \| |                    |__   __|           
 | |__) | |__   __ _ ___  ___     | |_      _____  
 |  ___/| '_ \ / _` / __|/ _ \    | \ \ /\ / / _ \ 
 | |    | | | | (_| \__ \  __/    | |\ V  V / (_) |
 |_|    |_| |_|\__,_|___/\___|    |_| \_/\_/ \___/ 
                                                   
Test Cases and Results:                                                  

phase 2 - add caching

how it works:
  dict cache keyed by (name, type) storing (data, expiry_timestamp).
  ns records accumulate as a list per zone. all records from every response
  are cached (answers, authorities, additionals).
  TTL_OVERRIDE caps stored TTLs to a fixed number of seconds for testing.

----------------------------------------------
1. Repeated lookup served from cache (no new network queries on 2nd call)

COMMANDS (same Python session):
  from phase2resolver import resolve, TYPE_A
  resolve('example.com', TYPE_A)   # lookup 1
  resolve('example.com', TYPE_A)   # lookup 2

OUTPUT:
  --- lookup 1 ---
  querying 198.41.0.4 for example.com
  querying 192.41.162.30 for example.com
  querying 108.162.192.162 for example.com
  --- lookup 2 ---
  [cache hit] example.com -> 104.20.23.154

explanation:
pass - first lookup sent 3 queries; second returned instantly from
cache with no network traffic.


----------------------------------------------
2. Entry re-fetched after TTL expires (TTL_OVERRIDE=2, sleep 3s)

COMMANDS (same Python session):
  import phase2resolver, time
  phase2resolver.TTL_OVERRIDE = 2
  phase2resolver.resolve('example.com', 1)  # lookup 1, ttl stored as 2s
  time.sleep(3)                              # wait for ttl to expire
  phase2resolver.resolve('example.com', 1)  # lookup 2, cache expired

OUTPUT:
  --- lookup 1 (ttl capped to 2s) ---
  querying 198.41.0.4 for example.com
  querying 192.41.162.30 for example.com
  querying 108.162.192.162 for example.com
  104.20.23.154
  --- sleeping 3 seconds ---
  --- lookup 2 (ttl expired, must re-query) ---
  querying 198.41.0.4 for example.com
  querying 192.41.162.30 for example.com
  querying 108.162.192.162 for example.com
  104.20.23.154

explanation:
pass - after sleep(3) with TTL=2, the expired entry was evicted and
the second call re-walked the full hierarchy.


----------------------------------------------
3. Different name under same TLD reuses cached NS/glue (skips root + TLD)

COMMANDS (same Python session):
  from phase2resolver import resolve, TYPE_A
  resolve('example.com', TYPE_A)    # warms .com NS/glue cache
  resolve('cloudflare.com', TYPE_A) # different name, same TLD

OUTPUT:
  --- example.com ---
  querying 198.41.0.4 for example.com
  querying 192.41.162.30 for example.com
  querying 108.162.192.162 for example.com
  --- cloudflare.com ---
  [cache] reusing cached ns for zone "com": 192.41.162.30
  querying 192.41.162.30 for cloudflare.com
  querying 162.159.0.33 for cloudflare.com

explanation:
pass - after example.com warmed the .com NS cache, cloudflare.com
skipped the root query and jumped to the TLD directly (2 queries instead of 3).
                                            


  _____  _                      _______ _                   
 |  __ \| |                    |__   __| |                  
 | |__) | |__   __ _ ___  ___     | |  | |__  _ __ ___  ___ 
 |  ___/| '_ \ / _` / __|/ _ \    | |  | '_ \| '__/ _ \/ _ \
 | |    | | | | (_| \__ \  __/    | |  | | | | | |  __/  __/
 |_|    |_| |_|\__,_|___/\___|    |_|  |_| |_|_|  \___|\___|
                                                            
Test Cases and Results:                                                  
                                                            
