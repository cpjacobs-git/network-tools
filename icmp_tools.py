import socket
import time
import struct
import os
import argparse

ICMP_ECHO_REQUEST = 8
ICMP_CODE = 0
ICMP_HEADER_FORMAT = '!BBHHH'
PING_TIMEOUT = 1
TRACE_TIMEOUT = 2
MAX_HOPS = 30
PAYLOAD = b'icmp network tool payload'


def checksum(data):
    if len(data) % 2:
        data += b'\x00'
    s = 0
    for i in range(0, len(data), 2):
        word = (data[i] << 8) + data[i + 1]
        s += word
        s = (s & 0xffff) + (s >> 16)
    return ~s & 0xffff


def create_packet(identifier, sequenceNumber):
    header = struct.pack(ICMP_HEADER_FORMAT, ICMP_ECHO_REQUEST, ICMP_CODE, 0, identifier, sequenceNumber)
    checksumVal = checksum(header + PAYLOAD)
    header = struct.pack(ICMP_HEADER_FORMAT, ICMP_ECHO_REQUEST, ICMP_CODE, checksumVal, identifier, sequenceNumber)
    return header + PAYLOAD


def resolve(destination):
    try:
        return socket.gethostbyname(destination)
    except socket.gaierror:
        print(f"Cannot resolve {destination}")
        return None


def ping(destination, n):
    destIP = resolve(destination)
    if destIP is None:
        return

    print(f"Pinging {destination} ({destIP}) with {n} packet(s):")
    sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
    sock.settimeout(PING_TIMEOUT)
    identifier = os.getpid() & 0xffff

    sent = 0
    received = 0
    totalRTT = 0.0

    for seq in range(1, n + 1):
        packet = create_packet(identifier, seq)
        sent += 1
        startTime = time.time()
        sock.sendto(packet, (destIP, 0))

        try:
            receivedPacket, addr = sock.recvfrom(1024)
            endTime = time.time()
            icmpHeader = receivedPacket[20:28]
            icmpType, code, receivedChecksum, receivedID, receivedSequence = struct.unpack(ICMP_HEADER_FORMAT, icmpHeader)

            if receivedID == identifier and receivedSequence == seq:
                rtt = (endTime - startTime) * 1000
                received += 1
                totalRTT += rtt
                print(f"Reply from {destIP}: seq={seq} time={rtt:.2f} ms")
            else:
                print(f"Request timeout for seq={seq}")
        except socket.timeout:
            print(f"Request timeout for seq={seq}")

        if seq < n:
            time.sleep(1)

    sock.close()

    print("\n--- Ping Statistics ---")
    lost = sent - received
    lossPercent = (lost / sent) * 100
    print(f"Packets: Sent = {sent}, Received = {received}, Lost = {lost} ({lossPercent:.1f}% loss)")
    if received > 0:
        print(f"Average RTT = {totalRTT / received:.2f} ms")
    else:
        print("Average RTT = N/A (no replies)")


def traceroute(destination):
    destIP = resolve(destination)
    if destIP is None:
        return

    print(f"Tracing route to {destination} ({destIP}), max {MAX_HOPS} hops")
    identifier = os.getpid() & 0xffff

    for ttl in range(1, MAX_HOPS + 1):
        sock = socket.socket(socket.AF_INET, socket.SOCK_RAW, socket.IPPROTO_ICMP)
        sock.settimeout(TRACE_TIMEOUT)
        sock.setsockopt(socket.IPPROTO_IP, socket.IP_TTL, ttl)

        packet = create_packet(identifier, ttl)
        startTime = time.time()
        sock.sendto(packet, (destIP, 0))

        try:
            recvPack, address = sock.recvfrom(1024)
            endTime = time.time()
            rtt = (endTime - startTime) * 1000
            replyIP = address[0]
            print(f"{ttl} {replyIP} {rtt:.2f} ms")

            if replyIP == destIP:
                sock.close()
                break
        except socket.timeout:
            print(f"{ttl} *")

        sock.close()

        if ttl < MAX_HOPS:
            time.sleep(1)


def main():
    parser = argparse.ArgumentParser(description="Low-level ICMP network utilities (ping and traceroute) built on raw sockets.")
    sub = parser.add_subparsers(dest="command", required=True)

    pingParser = sub.add_parser("ping", help="Send ICMP echo requests to a host.")
    pingParser.add_argument("host")
    pingParser.add_argument("-n", type=int, default=1, help="Number of packets to send (default: 1).")

    traceParser = sub.add_parser("traceroute", help="Trace the route to a host hop by hop.")
    traceParser.add_argument("host")

    args = parser.parse_args()

    if args.command == "ping":
        ping(args.host, args.n)
    elif args.command == "traceroute":
        traceroute(args.host)


if __name__ == "__main__":
    main()
