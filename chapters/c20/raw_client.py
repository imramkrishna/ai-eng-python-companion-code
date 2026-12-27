"""Speak HTTP/1.1 by hand over a TCP socket and print the raw response."""

import socket
import sys


def raw_get(host: str, port: int, path: str = "/") -> bytes:
    request = (
        f"GET {path} HTTP/1.1\r\n"
        f"Host: {host}:{port}\r\n"
        "User-Agent: raw-client/0.1\r\n"
        "Accept: */*\r\n"
        "Connection: close\r\n"
        "\r\n"  # the blank line ends the headers
    )
    with socket.create_connection((host, port), timeout=5) as sock:
        sock.sendall(request.encode("ascii"))
        chunks = []
        while chunk := sock.recv(4096):  # read until the server closes
            chunks.append(chunk)
    return b"".join(chunks)


if __name__ == "__main__":
    host, port, path = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    print(raw_get(host, port, path).decode("utf-8", errors="replace"))
