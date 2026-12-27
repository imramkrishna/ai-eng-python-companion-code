import os, sys, django, asyncio
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
django.setup()
from django.test import Client
from accounts.models import User
from chat.models import Conversation
sita = User.objects.get(username="sita")
Conversation.objects.filter(owner=sita).delete()
conv = Conversation.objects.create(owner=sita, title="New chat")
c = Client(); c.force_login(sita); sid = c.cookies["sessionid"].value
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=sys.argv[1] if len(sys.argv) > 1 else None)
    page = b.new_page(viewport={"width": 900, "height": 560}, device_scale_factor=2)
    page.context.add_cookies([{"name": "sessionid", "value": sid, "url": "http://localhost:8390"}])
    page.goto(f"http://localhost:8390/chat/{conv.pk}/")
    page.fill("textarea", "Who sets the Pulse alert threshold?")
    page.click("button")
    page.wait_for_function("document.querySelectorAll('article.assistant:not(.pending)').length == 1", timeout=20000)
    page.fill("textarea", "How often must API keys be rotated?")
    page.click("button")
    page.wait_for_timeout(1500)
    page.screenshot(path="/home/claude/pybook/figures/c39-chat-streaming.png")
    page.wait_for_function("document.querySelectorAll('article.assistant:not(.pending)').length == 2", timeout=20000)
    print(page.inner_text("#conversation-title"))
    print(page.locator("article").count(), "articles;", page.locator(".pending").count(), "pending")
    page.screenshot(path="/home/claude/work/c39/done.png")
    b.close()
