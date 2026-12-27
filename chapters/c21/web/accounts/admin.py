from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import User


@admin.register(User)
class AtlasUserAdmin(UserAdmin):
    list_display = ["username", "email", "role", "is_staff"]
    list_filter = [*UserAdmin.list_filter, "role"]
    fieldsets = [*UserAdmin.fieldsets, ("Atlas", {"fields": ["role"]})]
