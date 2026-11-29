# network-tools

Command-line networking tools written from scratch in Python on raw sockets, with no third-party libraries. The tools build and parse packets by hand to show how reachability, latency, routing, and HTTP work at the packet level.

## Tools

### `icmp_tools.py`: ping and traceroute

Builds ICMP Echo Request packets by hand, computes the Internet checksum, and sends them over a raw socket.

- **ping** sends echo requests, matches each reply by identifier and sequence number, and reports per-packet round-trip time along with packet loss and average RTT.
- **traceroute** raises the IP TTL one hop at a time. Each router where the TTL expires sends back an ICMP Time Exceeded message, so the tool can record that router's address and the RTT. It stops when the destination answers with an Echo Reply or after 30 hops.

```bash
# Raw sockets need elevated privileges, so run these with sudo
sudo python3 icmp_tools.py ping example.com -n 4
sudo python3 icmp_tools.py traceroute example.com
```

### `http_client.py`: HTTP/1.1 client

An HTTP/1.1 client built directly on TCP sockets, with optional TLS. It times each phase of the request (TCP connect, TLS handshake, and transfer) separately so you can see where the latency comes from.

```bash
python3 http_client.py --host example.com --port 80 --path /
python3 http_client.py --host example.com --port 443 --path / --tls
```

## Sample output

<!-- Replace this with real output from running the tools yourself -->

```
$ sudo python3 icmp_tools.py traceroute example.com
(paste real output here)
```

## Requirements

- Python 3 (standard library only)
- Root/administrator privileges for `ping` and `traceroute`, which use raw sockets

## Implementation notes

- ICMP replies are parsed by skipping a standard 20-byte IPv4 header. Packets with IP options aren't handled.
- Traceroute sends one probe per hop and waits up to 2 seconds for a reply. A hop that doesn't answer is shown as `*`.
- The HTTP client sends `Connection: close` and reads until the server closes the socket, so it handles one request and response per run.
