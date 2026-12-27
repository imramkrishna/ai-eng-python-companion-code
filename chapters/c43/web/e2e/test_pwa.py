"""Smoke test: Atlas is installable, its service worker controls the page,
and navigation falls back to the offline page without a network."""

import os

import pytest
from playwright.sync_api import Browser, Page, expect, sync_playwright

BASE_URL = os.environ.get("ATLAS_URL", "http://localhost:8430")
CHROMIUM = os.environ.get("CHROMIUM_PATH")  # optional custom browser binary


@pytest.fixture(scope="module")
def browser() -> Browser:
    with sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROMIUM)
        yield browser
        browser.close()


@pytest.fixture
def page(browser: Browser) -> Page:
    context = browser.new_context(base_url=BASE_URL)
    page = context.new_page()
    page.goto("/accounts/login/")
    page.get_by_label("Username").fill("sita")
    page.get_by_label("Password").fill("atlas-demo-pass")
    page.get_by_role("button", name="Sign in").click()
    expect(page.get_by_role("heading", level=1)).to_have_text("PM2.5 alert procedure")
    yield page
    context.close()


def test_manifest_and_installability(page: Page) -> None:
    cdp = page.context.new_cdp_session(page)
    manifest = cdp.send("Page.getAppManifest")
    assert manifest["url"].endswith("/manifest.webmanifest")
    assert manifest["errors"] == []
    errors = cdp.send("Page.getInstallabilityErrors")["installabilityErrors"]
    assert errors == [], errors


def test_service_worker_controls_page(page: Page) -> None:
    scope = page.evaluate("navigator.serviceWorker.ready.then((reg) => reg.scope)")
    assert scope == f"{BASE_URL}/"
    page.reload()  # the first load is not controlled; the second one is
    assert page.evaluate("navigator.serviceWorker.controller !== null")
    cached = page.evaluate(
        """async () => {
            const names = await caches.keys();
            const cache = await caches.open(names[0]);
            return (await cache.keys()).map((r) => new URL(r.url).pathname);
        }"""
    )
    assert "/offline/" in cached
    assert not any(path.startswith("/chat/") for path in cached)


def test_offline_navigation_shows_fallback(page: Page) -> None:
    page.evaluate("navigator.serviceWorker.ready")
    page.reload()
    page.context.set_offline(True)
    page.goto("/chat/1/")
    expect(page.get_by_role("heading", name="You're offline")).to_be_visible()
    page.context.set_offline(False)


def test_streamed_answer_is_announced(page: Page) -> None:
    page.get_by_label("Ask Atlas").fill("When is PM2.5 unhealthy?")
    page.get_by_role("button", name="Send").click()
    expect(page.get_by_role("button", name="Stop")).to_be_visible()
    live = page.locator("#live-status")
    expect(live).to_have_text("Answer complete.", timeout=15_000)
    expect(page.get_by_text("Sources (2)").last).to_be_visible()
