from django.core.exceptions import PermissionDenied
from django.shortcuts import get_object_or_404

from accounts.models import User

from .models import Document


def get_document_for(user: User, pk: int) -> Document:
    """Fetch a document the user may see, or raise 404."""
    if user.role == User.Role.ADMIN:
        return get_object_or_404(Document, pk=pk)
    return get_object_or_404(Document, pk=pk, owner=user)


def require_analyst(user: User) -> None:
    if not user.is_analyst:
        raise PermissionDenied("Analyst role required.")
