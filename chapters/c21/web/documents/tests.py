from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse

from accounts.models import User

from .models import Document


@override_settings(MEDIA_ROOT="/tmp/atlas-test-media")
class DocumentViewTests(TestCase):
    @classmethod
    def setUpTestData(cls) -> None:
        cls.ram = User.objects.create_user("ram", password="pw-ram-123")
        cls.sita = User.objects.create_user("sita", password="pw-sita-123")

    def setUp(self) -> None:
        self.client.force_login(self.ram)

    def upload(self, name: str = "runbook.md", title: str = "Pipeline runbook"):
        file = SimpleUploadedFile(name, b"# Runbook\n", "text/markdown")
        return self.client.post(
            reverse("documents:upload"), {"title": title, "file": file}, follow=True
        )

    def test_list_requires_login(self) -> None:
        self.client.logout()
        response = self.client.get(reverse("documents:list"))
        self.assertRedirects(response, "/admin/login/?next=/documents/")

    def test_upload_sets_owner_and_flashes_message(self) -> None:
        response = self.upload()
        document = Document.objects.get()
        self.assertEqual(document.owner, self.ram)
        self.assertRedirects(response, document.get_absolute_url())
        self.assertContains(response, "Uploaded “Pipeline runbook”")

    def test_upload_rejects_bad_extension(self) -> None:
        response = self.upload(name="payload.exe")
        self.assertEqual(response.status_code, 200)
        errors = response.context["form"].errors["file"]
        self.assertIn("File extension “exe” is not allowed", errors[0])
        self.assertFalse(Document.objects.exists())

    def test_other_users_documents_are_404(self) -> None:
        self.upload()
        self.client.force_login(self.sita)
        document = Document.objects.get()
        response = self.client.get(document.get_absolute_url())
        self.assertEqual(response.status_code, 404)

    def test_titles_are_autoescaped(self) -> None:
        Document.objects.create(owner=self.ram, title="<b>bold</b>", file="x.md")
        response = self.client.get(reverse("documents:list"))
        self.assertContains(response, "&lt;b&gt;bold&lt;/b&gt;")
        self.assertNotContains(response, "<b>bold</b>")
