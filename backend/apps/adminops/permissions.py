from rest_framework.permissions import BasePermission

from apps.accounts.permissions import IsEmailVerified, user_has_staff_role


def _has_any_role(user, roles):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if getattr(user, "is_superuser", False):
        return True
    return any(user_has_staff_role(user, role) for role in roles)


def is_platform_administrator(user):
    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and getattr(user, "email_verified_at", None) is not None
        and (getattr(user, "is_superuser", False) or user_has_staff_role(user, "administrator"))
    )


class IsVerifiedAdmin(IsEmailVerified):
    message = "An authenticated, verified platform staff account is required."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and is_platform_administrator(request.user)


class IsVerifiedAdminOrSecurity(IsEmailVerified):
    message = "An active security administrator or platform administrator role is required."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and _has_any_role(
            request.user, ("administrator", "security_admin")
        )


class IsVerifiedAdminOrSupport(IsEmailVerified):
    message = "An active support or platform administrator role is required."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and _has_any_role(
            request.user, ("administrator", "support")
        )


class IsVerifiedAdminOrReviewer(IsEmailVerified):
    message = "An active verification reviewer or platform administrator role is required."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and _has_any_role(
            request.user, ("administrator", "verification_reviewer")
        )


class IsVerifiedAdminOrFinance(IsEmailVerified):
    message = "An active finance reviewer or platform administrator role is required."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and _has_any_role(
            request.user, ("administrator", "finance_reviewer")
        )


class IsVerifiedStaff(IsEmailVerified):
    message = "An active platform staff role is required."

    def has_permission(self, request, view):
        if not super().has_permission(request, view):
            return False
        if getattr(request.user, "is_superuser", False):
            return True
        return request.user.staff_role_assignments.filter(revoked_at__isnull=True).exists()


class IsVerifiedAdminOrModerator(IsEmailVerified):
    message = "An active moderator or platform administrator role is required."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and _has_any_role(
            request.user, ("administrator", "moderator", "verification_reviewer")
        )


class IsVerifiedAdminOrFinanceOrSecurity(IsEmailVerified):
    message = "An active administrator, finance reviewer or security administrator role is required."

    def has_permission(self, request, view):
        return super().has_permission(request, view) and _has_any_role(
            request.user, ("administrator", "finance_reviewer", "security_admin")
        )
