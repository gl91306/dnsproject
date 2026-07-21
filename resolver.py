import sys
from part3 import resolve

if len(sys.argv) == 2:
    website_name = sys.argv[1]
    resolved = resolve(website_name, TYPE_A)
    print(resolved)
else:
    print("incorret format")
    print("format is: python resolver.py example.com")