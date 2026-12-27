"""The same app with output encoding, sanitization and a CSP header."""

import nh3
from flask import Flask, Response, render_template_string, request

app = Flask(__name__)
COMMENTS: list[str] = []

ALLOWED_TAGS = {"p", "b", "i", "em", "strong", "code", "ul", "ol", "li", "a"}
ALLOWED_ATTRIBUTES = {"a": {"href", "title"}}

SEARCH_PAGE = "<h1>Results for {{ q }}</h1><p>No documents found.</p>"
# |safe is acceptable here only because every comment was sanitized on the way in
COMMENTS_PAGE = "<ul>{% for c in comments %}<li>{{ c|safe }}</li>{% endfor %}</ul>"


@app.get("/search")
def search() -> str:
    return render_template_string(SEARCH_PAGE, q=request.args.get("q", ""))


@app.post("/comments")
def add_comment() -> tuple[str, int]:
    clean = nh3.clean(
        request.form["body"],
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        url_schemes={"http", "https", "mailto"},
    )
    COMMENTS.append(clean)
    return "saved", 201


@app.get("/comments")
def list_comments() -> str:
    return render_template_string(COMMENTS_PAGE, comments=COMMENTS)


@app.after_request
def add_csp(response: Response) -> Response:
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; object-src 'none'; "
        "base-uri 'none'; frame-ancestors 'none'"
    )
    return response
