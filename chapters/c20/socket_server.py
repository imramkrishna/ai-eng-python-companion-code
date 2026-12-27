"""A deliberately tiny HTTP/1.1 server built directly on a TCP socket."""

import json
import socket
from urllib.parse import parse_qs, urlsplit

HOST, PORT = "127.0.0.1", 8201
REASONS = {200: "OK", 400: "Bad Request", 404: "Not Found", 405: "Method Not Allowed"}


def parse_request(raw: bytes) -> tuple[str, str, dict[str, str], bytes]:
    head, _, body = raw.partition(b"\r\n\r\n")
    request_line, *header_lines = head.decode("iso-8859-1").split("\r\n")
    method, target, _version = request_line.split(" ", 2)
    headers = {}
    for line in header_lines:
        name, _, value = line.partition(":")
        headers[name.strip().lower()] = value.strip()  # names are case-insensitive
    return method, target, headers, body


def build_response(status: int, body: bytes, content_type: str) -> bytes:
    head = (
        f"HTTP/1.1 {status} {REASONS[status]}\r\n"
        f"Content-Type: {content_type}\r\n"
        f"Content-Length: {len(body)}\r\n"
        "Connection: close\r\n"
        "\r\n"
    )
    return head.encode("iso-8859-1") + body


def handle(method: str, target: str) -> tuple[int, bytes, str]:
    url = urlsplit(target)
    if method != "GET":
        return 405, b"Only GET is supported\n", "text/plain; charset=utf-8"
    if url.path == "/":
        return 200, b"<h1>Hello from a raw socket</h1>\n", "text/html; charset=utf-8"
    if url.path == "/aqi":
        params = parse_qs(url.query)  # {"city": ["dharan"]}
        city = params.get("city", ["kathmandu"])[0]
        payload = {"city": city, "pm2_5": 41.7, "category": "USG"}
        return 200, json.dumps(payload).encode() + b"\n", "application/json"
    return 404, b"Not found\n", "text/plain; charset=utf-8"


def serve() -> None:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as server:
        server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        server.bind((HOST, PORT))
        server.listen()
        print(f"Listening on http://{HOST}:{PORT}", flush=True)
        while True:
            conn, addr = server.accept()  # blocks until a client connects
            with conn:
                raw = conn.recv(65536)  # good enough for small requests
                try:
                    method, target, headers, _ = parse_request(raw)
                except ValueError:
                    conn.sendall(build_response(400, b"Bad request\n", "text/plain"))
                    continue
                status, body, ctype = handle(method, target)
                print(f"{addr[0]} {method} {target} -> {status}", flush=True)
                conn.sendall(build_response(status, body, ctype))


if __name__ == "__main__":
    serve()
