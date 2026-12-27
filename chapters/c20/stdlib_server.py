"""Sessions on a stateless protocol, with the standard library's http.server."""

import json
import secrets
from http import HTTPStatus
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SESSIONS: dict[str, dict] = {}  # session id -> data; lives in this process only


class PulseHandler(BaseHTTPRequestHandler):
    server_version = "PulseDemo/0.1"

    def send_json(self, status: HTTPStatus, data: object, cookie: str = "") -> None:
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if cookie:
            self.send_header("Set-Cookie", cookie)
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path != "/visits":
            return self.send_json(HTTPStatus.NOT_FOUND, {"error": "not found"})
        cookies = SimpleCookie(self.headers.get("Cookie", ""))
        sid = cookies["sid"].value if "sid" in cookies else ""
        cookie = ""
        if sid not in SESSIONS:  # no cookie, or one we do not recognize
            sid = secrets.token_urlsafe(16)  # unguessable, unlike an incrementing id
            SESSIONS[sid] = {"visits": 0}
            cookie = f"sid={sid}; Path=/; HttpOnly; SameSite=Lax"
        SESSIONS[sid]["visits"] += 1
        self.send_json(HTTPStatus.OK, {"visits": SESSIONS[sid]["visits"]}, cookie)


if __name__ == "__main__":
    ThreadingHTTPServer(("127.0.0.1", 8202), PulseHandler).serve_forever()
