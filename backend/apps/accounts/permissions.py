from rest_framework.permissions import BasePermission


class IsEmailVerified(BasePermission):
    message = "Verify your email address before using this feature."

    def has_permission(self, request, view):
        return bool(
            request.user
            and request.user.is_authenticated
            and request.user.is_active
            and request.user.email_verified_at is not None
        )


def user_has_staff_role(user, role: str) -> bool:
    """Check an active staff grant; callers must still enforce object/case scope."""
    if not user or not user.is_authenticated or not user.is_active:
        return False
    return user.staff_role_assignments.filter(role=role, revoked_at__isnull=True).exists()
