import socket
import ssl
import time
import argparse

def main():
    parser = argparse.ArgumentParser(description="Minimal HTTP/1.1 client built on raw sockets.")
    parser.add_argument("--host", required=True)
    parser.add_argument("--port", type=int, required=True)
    parser.add_argument("--path", required=True)
    parser.add_argument("--tls", action="store_true")
    args = parser.parse_args()

    host = args.host
    port = args.port
    path = args.path
    useTLS = args.tls

    reqLines = [f"GET {path} HTTP/1.1", f"Host: {host}", "User-Agent: simple-http-client/1.0", "Connection: close"]
    request = "\r\n".join(reqLines) + "\r\n\r\n"
    trueStart = time.time()

    tcpStart = time.time()
    sockRaw = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sockRaw.connect((host, port))
    tcpStopwatch = (time.time() - tcpStart) * 1000.0

    tlsStopwatch = 0.0
    cipherInfo = None
    if useTLS:
        context = ssl.create_default_context()
        tlsStart = time.time()
        sock = context.wrap_socket(sockRaw, server_hostname=host)
        tlsStopwatch = (time.time() - tlsStart) * 1000.0

        cipher = sock.cipher()
        if cipher:
            cipherInfo = f"{cipher[0]} ({cipher[1]}, {cipher[2]}-bit)"
    else:
        sock = sockRaw

    transferStart = time.time()
    try:
        sock.sendall(request.encode("iso-8859-1"))
        chunks = []
        while True:
            data = sock.recv(4096)
            if not data:
                break
            chunks.append(data)
    finally:
        try:
            sock.close()
        except OSError:
            pass

    transferStopwatch = (time.time() - transferStart) * 1000.0
    trueStopwatch = (time.time() - trueStart) * 1000.0
    response = b"".join(chunks)

    headerEnd = response.find(b"\r\n\r\n")
    if headerEnd == -1:
        headerBlock = response
        body = b""
    else:
        headerBlock = response[:headerEnd]
        body = response[headerEnd + 4:]

    headerText = headerBlock.decode("iso-8859-1", errors="replace")
    headerLines = headerText.split("\r\n")
    statusLine = headerLines[0] if headerLines else ""
    responseHeaderLines = headerLines[1:]

    print("=== Connection Info ===")
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"TLS enabled: {useTLS}")
    print("=== Request Sent ===")
    for line in reqLines:
        print(line)
    if useTLS:
        print("=== TLS Info ===")
        print(f"Cipher: {cipherInfo}")
    print("=== Response Summary ===")
    print(f"Status Line: {statusLine}")
    print("=== Response Headers ===")
    for line in responseHeaderLines:
        print(line)
    print("=== Body Preview (first 200 chars) ===")
    bodyPreview = body[:200].decode("iso-8859-1", errors="replace")
    print(bodyPreview)
    print("=== Timing ===")
    print(f"TCP connect time: {tcpStopwatch:.2f} ms")
    if useTLS:
        print(f"TLS handshake time: {tlsStopwatch:.2f} ms")
    print(f"Response transfer time: {transferStopwatch:.2f} ms")
    print(f"Total transaction time: {trueStopwatch:.2f} ms")


if __name__ == "__main__":
    main()
