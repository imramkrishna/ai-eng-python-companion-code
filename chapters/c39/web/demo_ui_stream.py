"""Call the AI SDK endpoint with a JWT minted by Django, as a Next.js app would."""

import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
os.environ["STUB_TOKEN_DELAY"] = "0"
django.setup()

from fastapi.testclient import TestClient  # noqa: E402
from rest_framework_simplejwt.tokens import AccessToken, RefreshToken  # noqa: E402

from accounts.models import User  # noqa: E402
from services.atlas_ai.ui_app import app  # noqa: E402

sita = User.objects.get(username="sita")
access = str(AccessToken.for_user(sita))
client = TestClient(app)
body = {
    "id": "chat-1",
    "messages": [
        {
            "id": "m1",
            "role": "user",
            "parts": [{"type": "text", "text": "Key rotation?"}],
        }
    ],
    "trigger": "submit-message",
}

print("no token:", client.post("/v1/ui/chat", json=body).status_code)
refresh = str(RefreshToken.for_user(sita))
refresh_auth = {"Authorization": f"Bearer {refresh}"}
r = client.post("/v1/ui/chat", json=body, headers=refresh_auth)
print("refresh token:", r.status_code, r.json())

headers = {"Authorization": f"Bearer {access}"}
with client.stream("POST", "/v1/ui/chat", json=body, headers=headers) as r:
    print(r.status_code, r.headers["x-vercel-ai-ui-message-stream"])
    lines = [line for line in r.iter_lines() if line]
for line in [*lines[:4], "...", *lines[-5:]]:
    print(line if len(line) <= 84 else line[:81] + "...")
