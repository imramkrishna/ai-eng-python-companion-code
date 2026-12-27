def sse_event(event: str, data: str) -> str:
    """Format one Server-Sent Event; multi-line data needs one data: per line."""
    lines = "".join(f"data: {line}\n" for line in data.split("\n"))
    return f"event: {event}\n{lines}\n"
