from django.test import TestCase


class PWAEndpointTests(TestCase):
    def test_manifest_is_served_with_the_right_type(self) -> None:
        response = self.client.get("/manifest.webmanifest")
        self.assertEqual(response["Content-Type"], "application/manifest+json")
        data = response.json()
        self.assertEqual(data["display"], "standalone")
        sizes = {icon["sizes"] for icon in data["icons"]}
        self.assertTrue({"192x192", "512x512"} <= sizes)

    def test_service_worker_is_javascript_and_never_stale(self) -> None:
        response = self.client.get("/sw.js")
        self.assertEqual(response["Content-Type"], "application/javascript")
        self.assertIn("no-cache", response["Cache-Control"])
        self.assertContains(response, 'const CACHE = "atlas-v3";')

    def test_offline_page_needs_no_login(self) -> None:
        response = self.client.get("/offline/")
        self.assertContains(response, "You're offline")
