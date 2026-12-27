"""The smallest useful WSGI application."""

from wsgiref.simple_server import make_server


def app(environ: dict, start_response) -> list[bytes]:
    method = environ["REQUEST_METHOD"]
    path = environ["PATH_INFO"]
    query = environ["QUERY_STRING"]
    body = f"{method} {path} query={query!r}\n".encode()
    start_response(
        "200 OK",
        [
            ("Content-Type", "text/plain; charset=utf-8"),
            ("Content-Length", str(len(body))),
        ],
    )
    return [body]


if __name__ == "__main__":
    with make_server("127.0.0.1", 8203, app) as server:
        server.serve_forever()
