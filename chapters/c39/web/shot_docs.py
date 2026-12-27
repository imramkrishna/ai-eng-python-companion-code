import os, sys, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "atlas_web.settings")
django.setup()
from django.test import Client
from accounts.models import User
from documents.models import Document
sita = User.objects.get(username="sita")
Document.objects.filter(owner=sita).delete()
c = Client(); c.force_login(sita); sid = c.cookies["sessionid"].value
from playwright.sync_api import sync_playwright
docs = "/home/claude/work/c39/data/docs/"
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=sys.argv[1])
    page = b.new_page(viewport={"width": 900, "height": 520}, device_scale_factor=2)
    page.context.add_cookies([{"name": "sessionid", "value": sid, "url": "http://localhost:8390"}])
    ws_frames = []
    page.on("websocket", lambda ws: ws.on("framereceived", lambda f: ws_frames.append(f)))
    page.goto("http://localhost:8390/documents/")
    for title, name in [("Employee handbook", "employee-handbook.md"),
                        ("Pipeline runbook", "pipeline-runbook.md")]:
        page.fill("#id_title", title)
        page.set_input_files("#id_file", docs + name)
        page.click("#upload-form button")
        page.wait_for_timeout(700)
    page.screenshot(path="/home/claude/pybook/figures/c39-documents-live.png")
    page.wait_for_function("document.querySelectorAll('.status.ready').length == 2", timeout=20000)
    print(page.inner_text("tbody"))
    print(len(ws_frames), "websocket frames")
    page.screenshot(path="/home/claude/work/c39/docs-done.png")
    b.close()
