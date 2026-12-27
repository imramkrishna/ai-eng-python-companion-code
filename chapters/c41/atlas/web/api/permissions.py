from rest_framework.permissions import BasePermission


class IsOwner(BasePermission):
    """Object-level check: only the owner may see or change a resource."""

    message = "You do not own this resource."

    def has_object_permission(self, request, view, obj) -> bool:
        owner = getattr(obj, "owner", None)
        if owner is None and hasattr(obj, "conversation"):
            owner = obj.conversation.owner  # messages inherit their owner
        return owner == request.user
