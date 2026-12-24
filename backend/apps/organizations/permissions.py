from rest_framework.permissions import BasePermission

from .models import OrganizationMembership


def get_active_membership(user, organization, *, for_update=False):
    if not user or not user.is_authenticated:
        return None
    queryset = OrganizationMembership.objects.filter(
        user=user, organization=organization, status=OrganizationMembership.Status.ACTIVE
    )
    if for_update:
        queryset = queryset.select_for_update(of=("self",))
    return queryset.first()


class IsOrganizationMember(BasePermission):
    def has_object_permission(self, request, view, obj):
        organization = obj if hasattr(obj, "memberships") else getattr(obj, "organization", None)
        return bool(get_active_membership(request.user, organization))


class IsOrganizationManager(BasePermission):
    def has_object_permission(self, request, view, obj):
        organization = obj if hasattr(obj, "memberships") else getattr(obj, "organization", None)
        membership = get_active_membership(request.user, organization)
        return bool(membership and membership.role in {
            OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN
        })
