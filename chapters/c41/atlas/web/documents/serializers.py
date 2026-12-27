from pathlib import Path

from rest_framework import serializers

from .models import Document

ALLOWED_SUFFIXES = {".md", ".txt", ".pdf"}
MAX_UPLOAD_BYTES = 5 * 1024 * 1024  # 5 MiB


class DocumentSerializer(serializers.ModelSerializer):
    url = serializers.HyperlinkedIdentityField(view_name="document-detail")
    owner = serializers.ReadOnlyField(source="owner.username")
    size = serializers.SerializerMethodField()

    class Meta:
        model = Document
        fields = ["id", "url", "title", "file", "size", "status", "owner", "created_at"]
        read_only_fields = ["status", "created_at"]
        extra_kwargs = {"title": {"required": False}}

    def get_size(self, obj: Document) -> int:
        return obj.file.size

    def validate_file(self, file):
        suffix = Path(file.name).suffix.lower()
        if suffix not in ALLOWED_SUFFIXES:
            allowed = ", ".join(sorted(ALLOWED_SUFFIXES))
            raise serializers.ValidationError(
                f"Unsupported type {suffix!r}; use {allowed}."
            )
        if file.size > MAX_UPLOAD_BYTES:
            raise serializers.ValidationError("File is larger than 5 MiB.")
        return file

    def validate_title(self, value: str) -> str:
        value = " ".join(value.split())  # collapse runs of whitespace
        if len(value) < 3:
            raise serializers.ValidationError("Title must be at least 3 characters.")
        return value

    def validate(self, attrs: dict) -> dict:
        # Object-level rule: default the title, then keep titles unique per owner.
        if self.instance is None and not attrs.get("title"):
            attrs["title"] = Path(attrs["file"].name).stem.replace("-", " ").title()
        user = self.context["request"].user
        clash = Document.objects.filter(owner=user, title=attrs.get("title"))
        if self.instance is not None:
            clash = clash.exclude(pk=self.instance.pk)
        if "title" in attrs and clash.exists():
            raise serializers.ValidationError({"title": "You already have this title."})
        return attrs
