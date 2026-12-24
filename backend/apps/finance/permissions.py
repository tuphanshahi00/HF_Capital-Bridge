from rest_framework.permissions import BasePermission

from apps.accounts.permissions import IsEmailVerified, user_has_staff_role


class IsFinanceReviewer(BasePermission):
    message = "An active finance-reviewer or administrator role is required."

    def has_permission(self, request, view):
        return user_has_staff_role(request.user, "finance_reviewer") or user_has_staff_role(request.user, "administrator")


class IsVerifiedAccount(IsEmailVerified):
    message = "Verify your email before using financial features."
