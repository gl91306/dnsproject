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
                                                  
Test Cases and Results:                                                  

1. Resolve several standard domains (e.g., `example.com`, `google.com`, `cloudflare.com`) and verify that each returned A record matches the output of `dig <domain>`.

CODE [From Part 3]:
python -c "from part3 import resolve,TYPE_A; [print(f'{d}: {resolve(d,TYPE_A)}') for d in ('example.com','google.com','cloudflare.com')]"

RESULT:
Querying 198.41.0.4 for example.com
Querying 192.41.162.30 for example.com
Querying 108.162.192.162 for example.com
example.com: 104.20.23.154
Querying 198.41.0.4 for google.com
Querying 192.41.162.30 for google.com
Querying 216.239.34.10 for google.com
google.com: 142.251.219.174
Querying 198.41.0.4 for cloudflare.com
Querying 192.41.162.30 for cloudflare.com
Querying 162.159.0.33 for cloudflare.com
cloudflare.com: 104.16.133.229


CODE [Dig]
dig example.com +short && dig google.com +short && dig cloudflare.com +short

RESULT:
104.20.23.154
172.66.147.243
142.251.218.78
104.16.133.229
104.16.132.229


EXPLANATION:
PASS — The resolver successfully returned valid A records for all three domains.
The addresses for example.com and cloudflare.com directly matched addresses shown by dig.
The Google address differed because large domains may return different valid A records depending on timing, server location, or load balancing.


----------------------------------------------
2. Resolve a domain that is known to have multiple A records (e.g., google.com or www.microsoft.com) and verify that the resolver returns a valid A record by comparing it with the output of dig.

CODE [From Part 3]:
python -c "from part3 import resolve,TYPE_A; print(resolve('google.com',TYPE_A))"

RESULT:
Querying 198.41.0.4 for google.com
Querying 192.41.162.30 for google.com
Querying 216.239.34.10 for google.com
142.251.219.174


CODE [Dig]:
dig google.com +short

RESULT:
142.251.218.142


EXPLANATION:
PASS — The resolver returned a valid A record for a domain that uses multiple addresses.
The resolver and dig returned different Google IP addresses, but both can still be valid for the same domain.
This difference is expected because the implementation returns only the first A record found in the DNS answer section.


----------------------------------------------
3. Resolve a subdomain (e.g., `www.example.com`) and verify that the result matches `dig`.

CODE [From Part 3]:
python -c "from part3 import resolve,TYPE_A; print(resolve('www.example.com',TYPE_A))"

RESULT:
Querying 198.41.0.4 for www.example.com
Querying 192.41.162.30 for www.example.com
Querying 108.162.192.162 for www.example.com
104.20.23.154


CODE [Dig]:
dig www.example.com +short

RESULT:
172.66.147.243
104.20.23.154


EXPLANATION:
PASS — The resolver returned a valid A record for a domain that uses multiple addresses.
The resolver and dig returned different Google IP addresses, but both can still be valid for the same domain.
This difference is expected because the implementation returns only the first A record found in the DNS answer section.

3. EXPLANATION:

PASS — The resolver correctly resolved the www.example.com subdomain.
The returned address, 104.20.23.154, appeared directly in the output produced by dig.
Although dig listed two addresses, the resolver is designed to return only one valid A record.


----------------------------------------------
4. Query a nonexistent domain (e.g., this-domain-should-not-exist-12345.com) and verify that the resolver terminates gracefully by reporting an error rather than returning an incorrect IP address or crashing. Compare the result with dig to confirm that the domain does not exist (NXDOMAIN).

CODE [From Part 3]:
python -c "from part3 import resolve,TYPE_A; exec(\"try: print(resolve('this-domain-should-not-exist-12345.com',TYPE_A))\nexcept Exception as e: print(type(e).__name__, e)\")"

RESULT:
Querying 198.41.0.4 for this-domain-should-not-exist-12345.com
Querying 192.41.162.30 for this-domain-should-not-exist-12345.com
Exception something went wrong


CODE [Dig]:
dig this-domain-should-not-exist-12345.com

RESULT:
; <<>> DiG 9.17.12 <<>> this-domain-should-not-exist-12345.com
;; global options: +cmd
;; Got answer:
;; ->>HEADER<<- opcode: QUERY, status: NXDOMAIN, id: 34492
;; flags: qr rd ra; QUERY: 1, ANSWER: 0, AUTHORITY: 1, ADDITIONAL: 1

;; OPT PSEUDOSECTION:
; EDNS: version: 0, flags:; udp: 512
;; QUESTION SECTION:
;this-domain-should-not-exist-12345.com.        IN A

;; AUTHORITY SECTION:
com.                    900     IN      SOA     a.gtld-servers.net. nstld.verisign-grs.com. 1784375472 1800 900 604800 900

;; Query time: 50 msec
;; SERVER: 75.75.75.75#53(75.75.75.75) (UDP)
;; WHEN: Sat Jul 18 04:51:36 Pacific Daylight Time 2026
;; MSG SIZE  rcvd: 140


EXPLANATION:
PASS — The resolver handled the nonexistent domain without returning an incorrect IP address.
The resolver raised a controlled exception, while dig confirmed that the domain produced an NXDOMAIN response.
Although the resolver reports a general error rather than explicitly stating NXDOMAIN, the test confirms that the failed lookup was handled safely.


----------------------------------------------
5. Query a malformed or invalid hostname (e.g., invalid..domain.com) and verify that the resolver does not return an incorrect IP address and instead reports an error. Compare the behavior with dig, which rejects the hostname as syntactically invalid.

CODE [From Part 3]:
python -c "from part3 import resolve,TYPE_A; exec(\"try: print(resolve('invalid..domain.com',TYPE_A))\nexcept Exception as e: print(type(e).__name__, e)\")"

RESULT:
Querying 198.41.0.4 for invalid..domain.com
Exception something went wrong


CODE [Dig]:
dig invalid..domain.com

RESULT:
dig: 'invalid..domain.com' is not a legal name (empty label)


EXPLANATION:
PASS — The resolver did not return an IP address for the malformed hostname.
The resolver raised an exception, while dig identified the exact syntax problem as an empty domain label.
The implementation does not validate the hostname before sending the query, but it still reports an error instead of producing an invalid result.


----------------------------------------------
6. Perform repeated lookups of the same domain (e.g., `example.com` several times) and verify that the resolver consistently returns the same results (or exhibits expected caching behavior, if implemented).

CODE [From Part 3]:
python -c "from part3 import resolve,TYPE_A; [print(resolve('example.com',TYPE_A)) for _ in range(5)]"

RESULT:
Querying 198.41.0.4 for example.com
Querying 192.41.162.30 for example.com
Querying 108.162.192.162 for example.com
172.66.147.243
Querying 198.41.0.4 for example.com
Querying 192.41.162.30 for example.com
Querying 108.162.192.162 for example.com
104.20.23.154
Querying 198.41.0.4 for example.com
Querying 192.41.162.30 for example.com
Querying 108.162.192.162 for example.com
172.66.147.243
Querying 198.41.0.4 for example.com
Querying 192.41.162.30 for example.com
Querying 108.162.192.162 for example.com
172.66.147.243
Querying 198.41.0.4 for example.com
Querying 192.41.162.30 for example.com
Querying 108.162.192.162 for example.com
172.66.147.243


CODE [Dig]:
for /L %i in (1,1,5) do dig example.com +short

RESULT:
172.66.147.243
104.20.23.154

172.66.147.243
104.20.23.154

172.66.147.243
104.20.23.154

172.66.147.243
104.20.23.154

104.20.23.154
172.66.147.243


EXPLANATION:
PASS — Every repeated lookup returned a valid A record for example.com.
The resolver alternated between the two addresses also shown by dig, which is normal when a domain has multiple A records.
Because the full query sequence appeared each time, the results also show that the current implementation does not use DNS caching.


----------------------------------------------
7. Resolve a large, commonly used domain (e.g., `amazon.com`) and verify that the returned A record(s) match the output of `dig`, demonstrating correct behavior across different authoritative DNS infrastructures.

CODE [From Part 3]:
python -c "from part3 import resolve,TYPE_A; print(resolve('amazon.com',TYPE_A))"

RESULT:
Querying 198.41.0.4 for amazon.com
Querying 192.41.162.30 for amazon.com
Querying 205.251.193.8 for amazon.com
98.82.161.185


CODE [Dig]:
dig amazon.com +short

RESULT:
98.87.170.71
98.87.170.74
98.82.161.185


EXPLANATION:
PASS — The resolver successfully resolved amazon.com using Amazon’s authoritative DNS infrastructure.
The returned address, 98.82.161.185, appeared directly among the addresses produced by dig.
The resolver returned only one address because its implementation selects the first valid A record from the answer section.


################################################################

  _____  _                      _______            
 |  __ \| |                    |__   __|           
 | |__) | |__   __ _ ___  ___     | |_      _____  
 |  ___/| '_ \ / _` / __|/ _ \    | \ \ /\ / / _ \ 
 | |    | | | | (_| \__ \  __/    | |\ V  V / (_) |
 |_|    |_| |_|\__,_|___/\___|    |_| \_/\_/ \___/ 
                                                   
Test Cases and Results:                                                  
                                            


  _____  _                      _______ _                   
 |  __ \| |                    |__   __| |                  
 | |__) | |__   __ _ ___  ___     | |  | |__  _ __ ___  ___ 
 |  ___/| '_ \ / _` / __|/ _ \    | |  | '_ \| '__/ _ \/ _ \
 | |    | | | | (_| \__ \  __/    | |  | | | | | |  __/  __/
 |_|    |_| |_|\__,_|___/\___|    |_|  |_| |_|_|  \___|\___|
                                                            
Test Cases and Results:                                                  
                                                            
