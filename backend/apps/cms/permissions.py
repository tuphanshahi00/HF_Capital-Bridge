from rest_framework.permissions import BasePermission

from apps.accounts.permissions import IsEmailVerified, user_has_staff_role

EDITOR_ROLES = ("administrator", "moderator")


def _verified_active(user):
    return bool(user and user.is_authenticated and user.is_active and user.email_verified_at is not None)


def can_edit_content(user):
    return _verified_active(user) and (
        user.is_superuser or any(user_has_staff_role(user, role) for role in EDITOR_ROLES)
    )


def can_publish_content(user):
    return _verified_active(user) and (user.is_superuser or user_has_staff_role(user, "administrator"))


class IsContentEditor(IsEmailVerified):
    message = "An active moderator or administrator role is required to manage content."

    def has_permission(self, request, view):
        return can_edit_content(request.user)
