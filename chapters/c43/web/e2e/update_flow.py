"""Manual check of the update flow: run once, bump the cache version, run again."""

import sys

from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    ctx = p.chromium.launch_persistent_context(
        "/home/claude/work/c43/profile", base_url="http://localhost:8430"
    )
    page = ctx.new_page()
    page.goto("/accounts/login/")
    page.evaluate("navigator.serviceWorker.ready")
    if sys.argv[1:] == ["second"]:
        page.goto("/accounts/login/")
        page.evaluate("navigator.serviceWorker.ready.then((r) => r.update())")
        page.locator("#update-toast").wait_for(state="visible", timeout=10_000)
        print("toast visible:", page.locator("#update-toast").is_visible())
        with page.expect_event("load"):
            page.get_by_role("button", name="Reload").click()
        print("caches after reload:", page.evaluate("caches.keys()"))
    else:
        print("caches:", page.evaluate("caches.keys()"))
    ctx.close()
