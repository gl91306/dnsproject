import argparse
import socket
import struct
import sys
from io import BytesIO

from part1 import DNSHeader, header_to_bytes, question_to_bytes, encode_dns_name
from part2 import parse_header, parse_question
from phase3part1 import (
    CLASS_IN,
    TYPE_A,
    TYPE_CNAME,
    TYPE_HINFO,
    TYPE_MINFO,
    TYPE_MX,
    TYPE_NS,
    TYPE_NULL,
    TYPE_PTR,
    TYPE_SOA,
    TYPE_TXT,
    TYPE_WKS,
    record_type_to_name,
    resolve,
)

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 53
DEFAULT_TTL = 300
MAX_PACKET_SIZE = 4096

# DNS response codes
RCODE_NOERROR = 0
RCODE_FORMERR = 1
RCODE_SERVFAIL = 2
RCODE_NOTIMP = 4


def encode_character_string(value):
    data = str(value).encode("utf-8")
    if len(data) > 255:
        raise ValueError("DNS character-string cannot exceed 255 bytes")
    return bytes([len(data)]) + data


def encode_rdata(record_type, answer):
    """Convert a parsed Phase 3 Part 1 answer back into DNS wire format."""
    if record_type == TYPE_A:
        return socket.inet_aton(answer)

    if record_type in {TYPE_NS, TYPE_CNAME, TYPE_PTR}:
        return encode_dns_name(answer.rstrip("."))

    if record_type == TYPE_MX:
        preference = int(answer["preference"])
        exchange = encode_dns_name(answer["exchange"].rstrip("."))
        return struct.pack("!H", preference) + exchange

    if record_type == TYPE_SOA:
        return (
            encode_dns_name(answer["primary_nameserver"].rstrip("."))
            + encode_dns_name(answer["responsible_mailbox"].rstrip("."))
            + struct.pack(
                "!IIIII",
                int(answer["serial"]),
                int(answer["refresh"]),
                int(answer["retry"]),
                int(answer["expire"]),
                int(answer["minimum"]),
            )
        )

    if record_type == TYPE_HINFO:
        return (
            encode_character_string(answer["cpu"])
            + encode_character_string(answer["os"])
        )

    if record_type == TYPE_MINFO:
        return (
            encode_dns_name(answer["responsible_mailbox"].rstrip("."))
            + encode_dns_name(answer["error_mailbox"].rstrip("."))
        )

    if record_type == TYPE_WKS:
        return (
            socket.inet_aton(answer["address"])
            + bytes([int(answer["protocol"])])
            + answer["bitmap"]
        )

    if record_type == TYPE_TXT:
        strings = answer if isinstance(answer, list) else [answer]
        return b"".join(encode_character_string(value) for value in strings)

    if record_type == TYPE_NULL:
        return answer if isinstance(answer, bytes) else bytes(answer)

    # MD, MF, MB, MG, and MR use the same single-domain-name RDATA format.
    if record_type in {3, 4, 7, 8, 9}:
        return encode_dns_name(str(answer).rstrip("."))

    if isinstance(answer, bytes):
        return answer

    raise ValueError(f"Cannot encode DNS type {record_type_to_name(record_type)}")


def build_resource_record(owner_name, record_type, answer, ttl=DEFAULT_TTL):
    # Use a pointer to byte 12, where the original question name begins.
    owner_pointer = b"\xc0\x0c"
    rdata = encode_rdata(record_type, answer)
    return (
        owner_pointer
        + struct.pack("!HHIH", record_type, CLASS_IN, ttl, len(rdata))
        + rdata
    )


def parse_client_query(data):
    if len(data) < 12:
        raise ValueError("DNS message is shorter than its 12-byte header")

    reader = BytesIO(data)
    header = parse_header(reader)

    if header.num_questions != 1:
        raise NotImplementedError("Exactly one DNS question is supported")

    question = parse_question(reader)
    question_end = reader.tell()
    raw_question = data[12:question_end]

    try:
        domain_name = question.name.decode("ascii")
    except UnicodeDecodeError as error:
        raise ValueError("Only ASCII DNS names are supported") from error

    return header, question, raw_question, domain_name


def build_error_response(query_data, rcode):
    transaction_id = struct.unpack("!H", query_data[:2])[0] if len(query_data) >= 2 else 0
    request_flags = struct.unpack("!H", query_data[2:4])[0] if len(query_data) >= 4 else 0
    rd_flag = request_flags & 0x0100
    flags = 0x8000 | 0x0080 | rd_flag | rcode  # QR=1, RA=1

    raw_question = b""
    question_count = 0
    try:
        _, _, raw_question, _ = parse_client_query(query_data)
        question_count = 1
    except Exception:
        pass

    header = DNSHeader(
        id=transaction_id,
        flags=flags,
        num_questions=question_count,
        num_answers=0,
        num_authorities=0,
        num_additionals=0,
    )
    return header_to_bytes(header) + raw_question


def answer_query(query_data):
    try:
        request_header, question, raw_question, domain_name = parse_client_query(query_data)

        # Only standard queries are implemented. OPCODE occupies bits 11-14.
        if request_header.flags & 0x7800:
            return build_error_response(query_data, RCODE_NOTIMP)

        if question.class_ != CLASS_IN:
            return build_error_response(query_data, RCODE_NOTIMP)

        answers = resolve(domain_name, question.type_)
        answer_records = b"".join(
            build_resource_record(domain_name, question.type_, answer)
            for answer in answers
        )

        rd_flag = request_header.flags & 0x0100
        response_flags = 0x8000 | 0x0080 | rd_flag | RCODE_NOERROR
        response_header = DNSHeader(
            id=request_header.id,
            flags=response_flags,
            num_questions=1,
            num_answers=len(answers),
            num_authorities=0,
            num_additionals=0,
        )

        return header_to_bytes(response_header) + raw_question + answer_records

    except NotImplementedError as error:
        print(f"Not implemented: {error}")
        return build_error_response(query_data, RCODE_NOTIMP)
    except (ValueError, IndexError, struct.error) as error:
        print(f"Malformed request: {error}")
        return build_error_response(query_data, RCODE_FORMERR)
    except Exception as error:
        # The current iterative resolver does not expose NXDOMAIN separately,
        # so unresolved names are returned as SERVFAIL rather than a false answer.
        print(f"Resolution failed: {error}")
        return build_error_response(query_data, RCODE_SERVFAIL)


def run_server(host=DEFAULT_HOST, port=DEFAULT_PORT):
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as server_socket:
        # Prevent Windows from crashing on ICMP Port Unreachable messages
        if sys.platform == "win32":
            try:
                SIO_UDP_CONNRESET = 0x9800000C
                server_socket.ioctl(SIO_UDP_CONNRESET, False)
            except Exception:
                pass  # best-effort; not critical for server operation

        server_socket.bind((host, port))
        print(f"DNS server listening on {host}:{port}")
        print(f"Test with: dig @{host} -p {port} example.com")

        while True:
            try:
                query_data, client_address = server_socket.recvfrom(MAX_PACKET_SIZE)
            except ConnectionResetError:
                # Client closed the socket before receiving response; skip and keep running
                continue

            print(f"\nRequest from {client_address[0]}:{client_address[1]}")
            
            try:
                response_data = answer_query(query_data)
                server_socket.sendto(response_data, client_address)
            except Exception as e:
                print(f"Error handling request from {client_address}: {e}")


def main():
    parser = argparse.ArgumentParser(
        description="Run the Phase 3 resolver as a local UDP DNS server."
    )
    parser.add_argument("--host", default=DEFAULT_HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    try:
        run_server(args.host, args.port)
        return 0
    except KeyboardInterrupt:
        print("\nDNS server stopped.")
        return 0
    except OSError as error:
        print(f"Server error: {error}")
        return 1


if __name__ == "__main__":
    sys.exit(main())