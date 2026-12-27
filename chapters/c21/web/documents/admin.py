from django.contrib import admin

from .models import Document


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ["title", "owner", "status", "created_at"]
    list_filter = ["status", "created_at"]
    search_fields = ["title", "owner__username"]
    date_hierarchy = "created_at"
    list_select_related = ["owner"]
    readonly_fields = ["created_at"]
    actions = ["mark_ready"]

    @admin.action(description="Mark selected documents as ready")
    def mark_ready(self, request, queryset):
        updated = queryset.update(status=Document.Status.READY)
        self.message_user(request, f"{updated} document(s) marked ready.")
