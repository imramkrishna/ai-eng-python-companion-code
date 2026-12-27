from django import forms
from django.conf import settings
from django.core.validators import FileExtensionValidator

from .models import Document


class DocumentUploadForm(forms.ModelForm):
    class Meta:
        model = Document
        fields = ["title", "file"]

    def clean_file(self):
        upload = self.cleaned_data["file"]
        FileExtensionValidator(["md", "txt", "pdf"])(upload)
        if upload.size > settings.ATLAS_MAX_UPLOAD_MB * 1024 * 1024:
            raise forms.ValidationError(
                f"The limit is {settings.ATLAS_MAX_UPLOAD_MB} MB."
            )
        return upload
