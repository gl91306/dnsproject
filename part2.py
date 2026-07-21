from part1 import build_query, DNSQuestion, DNSHeader
from dataclasses import dataclass

# this is the format the dns response contains
@dataclass
class DNSRecord:
    name: bytes # the domain name
    type_: int # the type: (A, AAAA, MX, NS, TXT). its represetend by an int
    class_: int # always 1
    ttl: int # how long to cache (were gona use dis later)
    data: bytes # the content (example the ip, or the redirect to another domain, or whatever)


import struct

# unpacks the header struct and formats it with our created DNSRecord class
def parse_header(reader):
    items = struct.unpack('!HHHHHH', reader.read(12))
    return DNSHeader(*items)


from io import BytesIO

# after reading the header from the response, the question is next
# we have a subfunction here to parse the domain (this is incorrect but we will fix it later)
def decode_name_simple(reader):
    parts = []
    while (length := reader.read(1)[0]) != 0:
        parts.append(reader.read(length))
    return b'.'.join(parts)

# heres the question parser question. it uses the dnsquestion class we made in part1
# decode_name_simple works for this
def parse_question(reader):
    name = decode_name_simple(reader)
    data = reader.read(4)
    type_, class_ = struct.unpack('!HH', data)
    return DNSQuestion(name, type_, class_)


from io import BytesIO

# parses record (this is for answers, authorites and additionals)
# decode_name_simple isnt gonna work so we update it later to handle compressed records
def parse_record(reader):
    name = decode_name_simple(reader)
    data = reader.read(10)
    type_, class_, ttl, data_len = struct.unpack('!HHIH', data)
    data = reader.read(data_len)
    return DNSRecord(name, type_, class_, ttl, data)

# decode name function but if its compressed it decodes compressed names with said function
def decode_name(reader):
    parts = []
    while (length := reader.read(1)[0]) != 0:
        if length & 192:
            parts.append(decode_compressed_name(length, reader))
            break
        else:
            parts.append(reader.read(length))
    return b'.'.join(parts)

# decodes compressed name
def decode_compressed_name(length, reader):
    pointer_bytes = bytes([length & 63]) + reader.read(1)
    pointer = struct.unpack('!H', pointer_bytes)[0]
    current_pos = reader.tell()
    reader.seek(pointer)
    result = decode_name(reader)
    reader.seek(current_pos)
    return result

# updated parse record that handles compressed name
def parse_record(reader):
    name = decode_name(reader)
    data = reader.read(10)
    type_, class_, ttl, data_len = struct.unpack('!HHIH', data)
    data = reader.read(data_len)
    return DNSRecord(name, type_, class_, ttl, data)


from typing import List

# class for storing parsed dnspacket data
@dataclass
class DNSPacket:
    header: DNSHeader
    questions: List[DNSQuestion]
    answers: List[DNSRecord]
    authorities: List[DNSRecord]
    additionals: List[DNSRecord]

# first we parse the header, then the questions, then the rest with records
def parse_dns_packet(data):
    reader = BytesIO(data)
    header = parse_header(reader)
    questions = [parse_question(reader) for _ in range(header.num_questions)]
    answers = [parse_record(reader) for _ in range(header.num_answers)]
    authorities = [parse_record(reader) for _ in range(header.num_authorities)]
    additionals = [parse_record(reader) for _ in range(header.num_additionals)]
    return DNSPacket(header, questions, answers, authorities, additionals)

# simple helper function for ip to string
def ip_to_string(ip):
    return '.'.join([str(x) for x in ip])


import socket
TYPE_A = 1

# function for testing lookup
def lookup_domain(domain_name):
    query = build_query(domain_name, TYPE_A)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.sendto(query, ('8.8.8.8', 53))
    data, _ = sock.recvfrom(1024)
    response = parse_dns_packet(data)
    return ip_to_string(response.answers[0].data)

# testing
#print(lookup_domain("example.com"))
#print(lookup_domain("recurse.com"))
#print(lookup_domain("metafilter.com"))
# this has a bug because of the record type but we will fix in part 3
#print(lookup_domain("www.facebook.com"))
# in the example this shouldent work but they changed it so it works not
#print(lookup_domain("www.metafilter.com"))