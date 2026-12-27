"""Turn model Markdown into HTML that is safe to put in a page."""

from urllib.parse import urlsplit

import nh3
from markdown_it import MarkdownIt

ALLOWED_TAGS = {"p", "ul", "ol", "li", "strong", "em", "code", "pre",
                "blockquote", "a", "img", "table", "thead", "tbody", "tr",
                "th", "td", "h3", "h4", "br"}  # fmt: skip
ALLOWED_ATTRS = {"a": {"href", "title"}, "img": {"src", "alt"}}
TRUSTED_HOSTS = frozenset({"atlas.pulselabs.example", "docs.pulselabs.example"})

_md = MarkdownIt("commonmark", {"html": False}).enable("table")


def is_trusted_url(url: str) -> bool:
    """Relative same-site paths, or https on an allowlisted host."""
    parts = urlsplit(url)
    if not parts.scheme and not parts.netloc:
        return url.startswith("/")  # same-site relative link
    return parts.scheme == "https" and parts.hostname in TRUSTED_HOSTS


def _filter(tag: str, attr: str, value: str) -> str | None:
    if attr in ("href", "src") and not is_trusted_url(value):
        return None  # drop the attribute: no request leaves the browser
    return value


def render_answer(markdown: str) -> str:
    """Markdown -> sanitized HTML with links/images limited to trusted hosts."""
    raw_html = _md.render(markdown)
    return nh3.clean(
        raw_html,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRS,
        attribute_filter=_filter,
        url_schemes={"https"},
    )
