"""A tiny Pulse site on miniweb: routes, a template, JSON and two middlewares."""

import json
import logging
from html import escape
from string import Template
from wsgiref.simple_server import make_server

from miniweb import Router, error_middleware, logging_middleware

LATEST = {"kathmandu": 58.3, "pokhara": 21.4, "dharan": 38.2}  # fake "model" data

PAGE = Template("""<!doctype html>
<title>$city air quality</title>
<h1>$city</h1>
<p>PM2.5: <strong>$pm25</strong> µg/m³</p>
""")

router = Router()


@router.route("GET", "/cities/{city}")
def city_page(environ: dict, city: str) -> tuple[str, str, bytes]:
    if city not in LATEST:
        return "404 Not Found", "text/plain", f"No city {city!r}\n".encode()
    html = PAGE.substitute(city=escape(city.title()), pm25=LATEST[city])
    return "200 OK", "text/html; charset=utf-8", html.encode()


@router.route("GET", "/api/cities/{city}")
def city_json(environ: dict, city: str) -> tuple[str, str, bytes]:
    body = json.dumps({"city": city, "pm2_5": LATEST.get(city)}).encode()
    return "200 OK", "application/json", body


@router.route("GET", "/boom")
def boom(environ: dict) -> tuple[str, str, bytes]:
    raise RuntimeError("database is down")


app = logging_middleware(error_middleware(router))  # outermost runs first

if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(name)s %(levelname)s %(message)s")
    with make_server("127.0.0.1", 8204, app) as server:
        server.serve_forever()
