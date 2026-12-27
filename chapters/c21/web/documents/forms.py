from django import forms
from django.conf import settings

from .models import Document


class DocumentSearchForm(forms.Form):
    """A plain Form: validates query-string input that is not a model."""

    q = forms.CharField(required=False, max_length=100, label="Title contains")
    status = forms.ChoiceField(
        required=False,
        choices=[("", "Any status"), *Document.Status.choices],
    )


class DocumentUploadForm(forms.ModelForm):
    """A ModelForm: fields, widgets and validators come from Document."""

    class Meta:
        model = Document
        fields = ["title", "file"]
        help_texts = {"file": "Markdown, text or PDF, up to 10 MB."}

    def clean_title(self) -> str:
        title = self.cleaned_data["title"].strip()
        if len(title) < 3:
            raise forms.ValidationError("Use at least 3 characters.")
        return title

    def clean_file(self):
        upload = self.cleaned_data["file"]
        limit = settings.ATLAS_MAX_UPLOAD_MB * 1024 * 1024
        if upload.size > limit:
            raise forms.ValidationError(
                f"File is {upload.size / 1_048_576:.1f} MB; "
                f"the limit is {settings.ATLAS_MAX_UPLOAD_MB} MB."
            )
        return upload
