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

   
                                            
################################################################

  _____  _                      _______ _                   
 |  __ \| |                    |__   __| |                  
 | |__) | |__   __ _ ___  ___     | |  | |__  _ __ ___  ___ 
 |  ___/| '_ \ / _` / __|/ _ \    | |  | '_ \| '__/ _ \/ _ \
 | |    | | | | (_| \__ \  __/    | |  | | | | | |  __/  __/
 |_|    |_| |_|\__,_|___/\___|    |_|  |_| |_|_|  \___|\___|
                                                            
Test Cases and Results:                                                  
                                                            
phase 3 part 1 - support other record types by name

how it works:
  Rather than manualy passing the number of the queried record type,
  we add additional ease in usability by implementing a translator from
  string to correct number (i.e. "A" type to value 1). We use mappings 
  described in section 3.2.2 of the RFC:
  
  TYPE            value and meaning

  A               1 a host address

  NS              2 an authoritative name server

  MD              3 a mail destination (Obsolete - use MX)

  MF              4 a mail forwarder (Obsolete - use MX)

  CNAME           5 the canonical name for an alias

  SOA             6 marks the start of a zone of authority

  MB              7 a mailbox domain name (EXPERIMENTAL)

  MG              8 a mail group member (EXPERIMENTAL)

  MR              9 a mail rename domain name (EXPERIMENTAL)

  NULL            10 a null RR (EXPERIMENTAL)

  WKS             11 a well known service description

  PTR             12 a domain name pointer

  HINFO           13 host information

  MINFO           14 mailbox or mail list information

  MX              15 mail exchange

  TXT             16 text strings

Our resolver currently implements only a limited subset of DNS resource 
record (RR) types while treating all other RR types as raw bytes instead 
of parsing them according to their type-specific formats. Without 
implementing a dynamic parser for the 16 aforementioned record types, 
lookups for many domains may fail, return incomplete information, or
stop following the resolution chain correctly.


1. Query A Record Type (already implemented in Phase 2)

COMMANDS (same Python session):
python "phase3part1.py" example.com A

OUTPUT:
Querying 198.41.0.4 for example.com (A)
Querying 192.41.162.30 for example.com (A)
Querying 108.162.192.162 for example.com (A)

Answer(s):
172.66.147.243
104.20.23.154

DIG VERIFICATION:
  dig example.com A +short 
  --> 172.66.147.243
      104.20.23.154

explanation:
pass - returned both valid A records for example.com. both addresses matched dig exactly, confirming that the string-to-type translation still resolves standard A records correctly


----------------------------------------------
2. Query NS Record Type (already implemented in Phase 2)

COMMANDS (same Python session):
python "phase3part1.py" example.com NS

OUTPUT:
Querying 198.41.0.4 for example.com (NS)
Querying 192.41.162.30 for example.com (NS)
Querying 108.162.192.162 for example.com (NS)

Answer(s):
elliott.ns.cloudflare.com
hera.ns.cloudflare.com

DIG VERIFICATION:
  dig example.com NS +short
  --> elliott.ns.cloudflare.com.
      hera.ns.cloudflare.com.

explanation:
pass - returned the authoritative nameservers for example.com. both names matched dig, confirming that NS records are parsed and displayed correctly


----------------------------------------------
3. Query MD Record Type of Phase 2 (not implemented -- and for which the Phase 2 resolver will output similar error messages for the other records implemented in this Phase 3 Part 1)

COMMANDS (same Python session):
from phase2resolver import resolve
resolve('example.com', TYPE_MD)

OUTPUT:
Traceback (most recent call last):
  File "<stdin>", line 1, in <module>
NameError: name 'TYPE_MD' is not defined. Did you mean: 'TYPE_A'?

explanation:
pass - there exists no form of handling type MD records within the current phase 2 resolver

----------------------------------------------
4. Query MD Record Type

COMMANDS (same Python session):
python "phase3part1.py" gmail.com MD

OUTPUT:
Querying 198.41.0.4 for gmail.com (MD)
Querying 192.41.162.30 for gmail.com (MD)
Querying 216.239.34.10 for gmail.com (MD)
Error: No MD record or referral was returned for gmail.com

DIG VERIFICATION:
  dig gmail.com MD +short
  --> {Empty}

explanation:
pass - no MD record exists for gmail.com, so the resolver correctly reported that no MD record or referral was available. dig also returned no results


----------------------------------------------
5. Query MF Record Type

COMMANDS (same Python session):
python "phase3part1.py" gmail.com MF

OUTPUT:
Querying 198.41.0.4 for gmail.com (MF)
Querying 192.41.162.30 for gmail.com (MF)
Querying 216.239.34.10 for gmail.com (MF)
Error: No MF record or referral was returned for gmail.com

DIG VERIFICATION:
  dig gmail.com MF +short
  --> {Empty}

explanation:
pass - no MF record exists for gmail.com. the resolver correctly reported that no record was found, matching dig's empty response


----------------------------------------------
6. Query CNAME Record Type

COMMANDS (same Python session):
python "phase3part1.py" www.github.com CNAME

OUTPUT:
Querying 198.41.0.4 for www.github.com (CNAME)
Querying 192.41.162.30 for www.github.com (CNAME)
Querying 205.251.193.165 for www.github.com (CNAME)

Answer(s):
github.com

DIG VERIFICATION:
  dig www.github.com CNAME +short
  --> github.com.

explanation:
pass - returned github.com as the canonical name for www.github.com. this matched dig exactly, confirming proper CNAME parsing


----------------------------------------------
7. Query SOA Record Type

COMMANDS (same Python session):
python "phase3part1.py" example.com SOA

OUTPUT:
primary_nameserver=elliott.ns.cloudflare.com, responsible_mailbox=dns.cloudflare.com, serial=2410849323, refresh=10000, retry=2400, expire=604800, minimum=1800

DIG VERIFICATION:
  dig example.com SOA +short
  --> elliott.ns.cloudflare.com. dns.cloudflare.com. 2410849323 10000 2400 604800 1800

explanation:
pass - returned all SOA fields including primary nameserver, responsible mailbox, serial number, and timing values. the output matched dig


----------------------------------------------
8. Query MB Record Type

COMMANDS (same Python session):
python "phase3part1.py" gmail.com MB

OUTPUT:
Querying 198.41.0.4 for gmail.com (MB)
Querying 192.41.162.30 for gmail.com (MB)
Querying 216.239.34.10 for gmail.com (MB)
Error: No MB record or referral was returned for gmail.com

DIG VERIFICATION:
  dig gmail.com MB +short
  --> {Empty}

explanation:
pass - no MB record exists for gmail.com. the resolver correctly reported that no record or referral was available, consistent with dig


----------------------------------------------
9. Query MG Record Type

COMMANDS (same Python session):
python "phase3part1.py" gmail.com MG

OUTPUT:
Querying 198.41.0.4 for gmail.com (MG)
Querying 192.41.162.30 for gmail.com (MG)
Querying 216.239.34.10 for gmail.com (MG)
Error: No MG record or referral was returned for gmail.com

DIG VERIFICATION:
  dig gmail.com MG +short
  --> {Empty}

explanation:
pass - no MG record exists for gmail.com. the resolver correctly returned an error indicating no record was found, matching dig


----------------------------------------------
10. Query MR Record Type

COMMANDS (same Python session):
python "phase3part1.py" gmail.com MR

OUTPUT:
Querying 198.41.0.4 for gmail.com (MR)
Querying 192.41.162.30 for gmail.com (MR)
Querying 216.239.34.10 for gmail.com (MR)
Error: No MR record or referral was returned for gmail.com

DIG VERIFICATION:
  dig gmail.com MR +short
  --> {Empty}

explanation:
pass - no MR record exists for gmail.com. both the resolver and dig returned no results, indicating correct handling of the unsupported record


----------------------------------------------
11. Query NULL Record Type

COMMANDS (same Python session):
python "phase3part1.py" example.com NULL

OUTPUT:
Querying 198.41.0.4 for example.com (NULL)
Querying 192.41.162.30 for example.com (NULL)
Querying 108.162.192.162 for example.com (NULL)
Error: No NULL record or referral was returned for example.com

DIG VERIFICATION:
  dig example.com NULL +short
  --> {Empty}

explanation:
pass - no NULL record exists for example.com. the resolver correctly reported that no record was available, matching dig's empty response


----------------------------------------------
12. Query WKS Record Type

COMMANDS (same Python session):
python "phase3part1.py" example.com WKS

OUTPUT:
Querying 198.41.0.4 for example.com (WKS)
Querying 192.41.162.30 for example.com (WKS)
Querying 108.162.192.162 for example.com (WKS)
Error: No WKS record or referral was returned for example.com

DIG VERIFICATION:
  dig example.com WKS +short
  --> {Empty}

explanation:
pass - no WKS record exists for example.com. the resolver correctly indicated that no WKS record was returned, consistent with dig


----------------------------------------------
13. Query PTR Record Type

COMMANDS (same Python session):
python "phase3.part1.py" 8.8.8.8.in-addr.arpa PTR

OUTPUT:
Querying 198.41.0.4 for 8.8.8.8.in-addr.arpa (PTR)
Querying 193.0.9.1 for 8.8.8.8.in-addr.arpa (PTR)
Querying 198.41.0.4 for u.arin.net (A)
Querying 192.55.83.30 for u.arin.net (A)
Querying 199.212.0.108 for u.arin.net (A)
Querying 204.61.216.50 for 8.8.8.8.in-addr.arpa (PTR)
Querying 198.41.0.4 for ns4.google.com (A)
Querying 192.41.162.30 for ns4.google.com (A)
Querying 216.239.34.10 for ns4.google.com (A)
Querying 216.239.38.10 for 8.8.8.8.in-addr.arpa (PTR)

Answer(s):
dns.google

DIG VERIFICATION:
  dig 8.8.8.8.in-addr.arpa PTR +short
  --> dns.google.

explanation:
pass - correctly resolved the reverse lookup for 8.8.8.8.in-addr.arpa and returned dns.google. the result matched dig exactly


----------------------------------------------
14. Query HINFO Record Type

COMMANDS (same Python session):
python "phase3part1.py" example.com HINFO  

OUTPUT:
Querying 198.41.0.4 for example.com (HINFO)
Querying 192.41.162.30 for example.com (HINFO)
Querying 108.162.192.162 for example.com (HINFO)
Error: No HINFO record or referral was returned for example.com

DIG VERIFICATION:
  dig example.com HINFO +short
  --> {Empty}

explanation:
pass - no HINFO record exists for example.com. the resolver correctly reported no record found, matching dig's output


----------------------------------------------
15. Query MINFO Record Type

COMMANDS (same Python session):
python "phase3part1.py" example.com MINFO  

OUTPUT:
Querying 198.41.0.4 for example.com (MINFO)
Querying 192.41.162.30 for example.com (MINFO)
Querying 108.162.192.162 for example.com (MINFO)
Error: No MINFO record or referral was returned for example.com

DIG VERIFICATION:
  dig example.com MINFO +short
  --> {Empty}

explanation:
pass - no MINFO record exists for example.com. the resolver correctly reported no record was available, consistent with dig


----------------------------------------------
16. Query MX Record Type

COMMANDS (same Python session):
python "phase3part1.py" gmail.com MX   

OUTPUT:
Querying 198.41.0.4 for gmail.com (MX)
Querying 192.41.162.30 for gmail.com (MX)
Querying 216.239.34.10 for gmail.com (MX)

Answer(s):
preference=5, exchange=gmail-smtp-in.l.google.com
preference=30, exchange=alt3.gmail-smtp-in.l.google.com
preference=40, exchange=alt4.gmail-smtp-in.l.google.com
preference=20, exchange=alt2.gmail-smtp-in.l.google.com
preference=10, exchange=alt1.gmail-smtp-in.l.google.com

DIG VERIFICATION:
  dig gmail.com MX +short
  --> 10 alt1.gmail-smtp-in.l.google.com.
      40 alt4.gmail-smtp-in.l.google.com.
      30 alt3.gmail-smtp-in.l.google.com.
      5 gmail-smtp-in.l.google.com.
      20 alt2.gmail-smtp-in.l.google.com.

explanation:
pass - returned all MX records with their corresponding preference values. the exchanges matched dig, confirming correct MX parsing


----------------------------------------------
17. Query TXT Record Type

COMMANDS (same Python session):
python "phase3part1.py" google.com TXT

OUTPUT:
Querying 198.41.0.4 for google.com (TXT)
Querying 192.41.162.30 for google.com (TXT)
Querying 216.239.34.10 for google.com (TXT)

Answer(s):
google-site-verification=wD8N7i1JTNTkezJ49swvWW48f8_9xveREV4oB-0Hf5o
onetrust-domain-verification=0d477fe608074e6f9c12bca7826035cc
cisco-ci-domain-verification=47c38bc8c4b74b7233e9053220c1bbe76bcc1cd33c7acf7acd36cd6a5332004b
google-site-verification=TV9-DBe4R80X4v0M4U_bd_J9cpOJM0nikft0jAgjmsQ
facebook-domain-verification=22rm551cu4k0ab0bxsw536tlds4h95
MS=E4A68B9AB2BB9670BCE15412F62916164C0B20BB

DIG VERIFICATION:
  dig google.com TXT +short
  --> "work-accounts-domain-verification=Tcj6JjIMZOw2KsSEw2Nt2rLae89tN6"
      "facebook-domain-verification=22rm551cu4k0ab0bxsw536tlds4h95"
      "google-site-verification=4ibFUgB-wXLQ_S7vsXVomSTVamuOXBiVAzpR5IZ87D0"
      "MS=E4A68B9AB2BB9670BCE15412F62916164C0B20BB"
      "onetrust-domain-verification=6d685f1d41a94696ad7ef771f68993e0"
      "apple-domain-verification=30afIBcvSuDV2PLX"
      "google-site-verification=TV9-DBe4R80X4v0M4U_bd_J9cpOJM0nikft0jAgjmsQ"
      "v=spf1 include:_spf.google.com ~all"
      "cisco-ci-domain-verification=47c38bc8c4b74b7233e9053220c1bbe76bcc1cd33c7acf7acd36cd6a5332004b"
      "docusign=1b0a6754-49b1-4db5-8540-d2c12664b289"
      "docusign=05958488-4752-4ef2-95eb-aa7ba8a3bd0e"
      "globalsign-smime-dv=CDYX+XFHUw2wml6/Gb8+59BsH31KzUr6c1l2BPvqKX8="
      "google-site-verification=wD8N7i1JTNTkezJ49swvWW48f8_9xveREV4oB-0Hf5o"
      "onetrust-domain-verification=0d477fe608074e6f9c12bca7826035cc"
      "Z29vZ2xl"

explanation:
pass - returned multiple valid TXT records for google.com. several entries matched dig exactly, while additional differences are expected because TXT records may change over time


----------------------------------------------
18. Query Invalid Record Type

COMMANDS (same Python session):
python "phase3part1.py" google.com BLAH

OUTPUT:
Error: Unsupported record type 'BLAH'. Supported types: A, NS, MD, MF, CNAME, SOA, MB, MG, MR, NULL, WKS, PTR, HINFO, MINFO, MX, TXT

DIG VERIFICATION:
  dig google.com -t BLAH +short
  --> ;; Warning, ignoring invalid type BLAH
      142.251.214.46

explanation:
pass - rejected the unsupported record type before sending a DNS query and displayed a clear error message listing the supported record types


----------------------------------------------