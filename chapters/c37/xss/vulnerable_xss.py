"""A deliberately vulnerable search-and-comments app. Run locally only."""

from flask import Flask, render_template_string, request

app = Flask(__name__)
COMMENTS: list[str] = []


@app.get("/search")
def search():
    q = request.args.get("q", "")
    # VULNERABLE: user input pasted straight into HTML
    return f"<h1>Results for {q}</h1><p>No documents found.</p>"


@app.post("/comments")
def add_comment():
    COMMENTS.append(request.form["body"])
    return "saved", 201


@app.get("/comments")
def list_comments():
    # VULNERABLE: |safe switches off Jinja's autoescaping
    return render_template_string(
        "<ul>{% for c in comments %}<li>{{ c|safe }}</li>{% endfor %}</ul>",
        comments=COMMENTS,
    )
