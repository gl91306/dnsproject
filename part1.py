from dataclasses import dataclass
import dataclasses
import struct


@dataclass
class DNSHeader:
    id: int
    flags: int
    # Number of entries in each section of the DNS message
    num_questions: int = 0
    num_answers: int = 0
    num_authorities: int = 0
    num_additionals: int = 0


@dataclass
class DNSQuestion:
    name: bytes  # Domain name (encoded in DNS wire format)
    type_: int   # Record type (information being request for the domain)
    class_: int  # Record class (defines protocol namespace for the query)
    
    # Note: most standard Internet DNS queries use the IN (internet) class


# Convert DNSHeader object into byte strings  
def header_to_bytes(header):
    fields = dataclasses.astuple(header)
    return struct.pack('!HHHHHH', *fields) 
    # '!HHHHHH' formats the arguments as six 2-byte integers
        # Each 'H' represents a field -- one unsigned 16-bit integer
    # '!' tells Python to use the byte order for computer networking
        # In network packets, integers are encoded Big Endian


# Convert DNSQuestion object into byte strings 
def question_to_bytes(question):
    return question.name + struct.pack('!HH', question.type_, question.class_)
    # '!HH' formats the arguments as two 2-byte integers


# Build DNS query
# Encode textual domain name into DNS wire format before sending
def encode_dns_name(domain_name):
    encoded = b''
    
    # Split domain name into parts (e.g. ["hostname", "com"])
    for part in domain_name.encode('ascii').split(b'.'): 
        
        # Prefix part with single byte containing label length (e.g. "hostname" becomes b"\x08hostname")
        encoded += bytes([len(part)]) + part 
    
    # Append a zero-length label to mark the end of the domain name
    return encoded + b'\x00' 


import random
TYPE_A = 1
CLASS_IN = 1
# Above constants relevant to the DNS numeric codes for the A record type and IN record class
    # Found in RFC 1035 sections 3.2.2 to 3.2.4


def build_query(domain_name, record_type):
    name = encode_dns_name(domain_name)
    
    # Generate a random unsigned 16-bit transaction identifier
    id = random.randint(0, 65535) 
    
    # Flag set during every communication with a DNS resolver
    RECURSION_DESIRED = 1 << 8 
        # Found in RFC 1035 section 4.1.1
        # SYNTAX: m << n
            # Shift the binary bits of m to the left by n positions
        # 1 << 8 produces 100000000 in binary
        
    # Query header contains one question and no response records
    header = DNSHeader(id=id, num_questions=1, flags=RECURSION_DESIRED)
    
    question = DNSQuestion(name=name, type_=record_type, class_=CLASS_IN)
    
    # Combine the 12-byte DNS header with the encoded question section
    return header_to_bytes(header) + question_to_bytes(question)


import socket