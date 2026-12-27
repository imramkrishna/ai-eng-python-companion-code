"""Capture Atlas at phone and desktop widths, and print PWA diagnostics."""

import json
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

BASE_URL = "http://localhost:8430"
OUT = Path("/home/claude/pybook/figures")


def login(page: Page) -> None:
    page.goto("/accounts/login/")
    page.get_by_label("Username").fill("sita")
    page.get_by_label("Password").fill("atlas-demo-pass")
    page.get_by_role("button", name="Sign in").click()
    page.wait_for_url("**/chat/1/")


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch()
        phone = browser.new_context(
            base_url=BASE_URL,
            viewport={"width": 390, "height": 760},
            device_scale_factor=2,
            is_mobile=True,
            has_touch=True,
        )
        page = phone.new_page()
        login(page)
        cdp = phone.new_cdp_session(page)
        manifest = cdp.send("Page.getAppManifest")
        print("manifest url:", manifest["url"].removeprefix(BASE_URL))
        print("manifest errors:", manifest["errors"])
        print(
            "installability errors:",
            cdp.send("Page.getInstallabilityErrors")["installabilityErrors"],
        )
        print(
            "sw scope:",
            page.evaluate("navigator.serviceWorker.ready.then((r) => r.scope)"),
        )
        print("display:", json.loads(manifest["data"])["display"])
        page.get_by_label("Ask Atlas").fill("Who is on call this week?")
        page.get_by_role("button", name="Send").click()
        page.wait_for_timeout(1200)  # mid-stream: Stop button and timer visible
        page.screenshot(path=OUT / "c43-chat-mobile.png")
        page.wait_for_function(
            "document.getElementById('live-status').textContent.includes('complete')"
        )
        phone.set_offline(True)
        page.goto("/chat/1/")
        page.screenshot(path=OUT / "c43-offline-mobile.png")
        phone.close()

        desktop = browser.new_context(
            base_url=BASE_URL, viewport={"width": 1280, "height": 760}
        )
        page = desktop.new_page()
        login(page)
        page.screenshot(path=OUT / "c43-chat-desktop.png")
        browser.close()


if __name__ == "__main__":
    main()
