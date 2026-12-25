from rest_framework.permissions import BasePermission, SAFE_METHODS

from apps.accounts.permissions import IsEmailVerified, user_has_staff_role
from apps.organizations.models import OrganizationMembership
from .models import Campaign, CampaignTeamMembership


def _active_team_role(user, campaign, roles):
    if not user or not user.is_authenticated:
        return False
    return CampaignTeamMembership.objects.filter(
        campaign=campaign,
        user=user,
        active=True,
        role__in=roles,
    ).exists()


def is_campaign_organization_manager(user, campaign):
    if not user or not user.is_authenticated or not campaign.organization_id:
        return False
    return OrganizationMembership.objects.filter(
        organization_id=campaign.organization_id,
        user=user,
        status=OrganizationMembership.Status.ACTIVE,
        role__in=(
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
            OrganizationMembership.Role.EDITOR,
        ),
    ).exists()


def can_manage_campaign(user, campaign):
    """Permission to edit core campaign information; never grants finance rights."""
    if not user or not user.is_authenticated:
        return False
    if campaign.creator_id == user.id or is_campaign_organization_manager(user, campaign):
        return True
    return _active_team_role(user, campaign, (CampaignTeamMembership.Role.EDITOR,))


def can_manage_campaign_updates(user, campaign):
    if can_manage_campaign(user, campaign):
        return True
    return _active_team_role(
        user,
        campaign,
        (CampaignTeamMembership.Role.STORY_MANAGER, CampaignTeamMembership.Role.UPDATES_MANAGER),
    )


def can_manage_campaign_team(user, campaign):
    if not user or not user.is_authenticated:
        return False
    if campaign.creator_id == user.id:
        return True
    return is_campaign_organization_manager(user, campaign)


def can_view_campaign_draft(user, campaign):
    if can_manage_campaign(user, campaign):
        return True
    return _active_team_role(
        user,
        campaign,
        (
            CampaignTeamMembership.Role.STORY_MANAGER,
            CampaignTeamMembership.Role.ANALYST,
            CampaignTeamMembership.Role.UPDATES_MANAGER,
            CampaignTeamMembership.Role.FULFILMENT_MANAGER,
            CampaignTeamMembership.Role.VIEWER,
        ),
    )


def can_review_campaign(user, campaign):
    # Keep object-level review permissions aligned with the admin panel's
    # platform-administrator semantics: verified superusers are administrators
    # even when they do not have a separate StaffRoleAssignment row.
    if user and user.is_authenticated and user.is_active and (user.is_superuser or user_has_staff_role(user, "administrator")):
        return True
    if not user_has_staff_role(user, "verification_reviewer"):
        return False
    latest_assignment = campaign.review_events.filter(
        decision="assigned"
    ).order_by("-created_at", "-id").first()
    return latest_assignment is None or latest_assignment.reviewer_id == user.id


def can_manage_campaign_evidence(user, campaign):
    """Private beneficiary documents are limited to accountable principals and reviewers."""
    if not user or not user.is_authenticated:
        return False
    if campaign.creator_id == user.id:
        return True
    if campaign.organization_id and OrganizationMembership.objects.filter(
        organization_id=campaign.organization_id,
        user=user,
        status=OrganizationMembership.Status.ACTIVE,
        role__in=(OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN),
    ).exists():
        return True
    return False


class IsVerifiedCampaignCreator(IsEmailVerified):
    message = "Verify your email before creating or editing campaigns."


class CampaignObjectPermission(BasePermission):
    def has_object_permission(self, request, view, obj):
        if request.method in SAFE_METHODS:
            return obj.status in {
                Campaign.Status.PUBLISHED,
                Campaign.Status.ACTIVE,
                Campaign.Status.COMPLETED,
                Campaign.Status.EXPIRED,
            }
        return can_manage_campaign(request.user, obj)


class IsCampaignReviewer(BasePermission):
    message = "An active verification-reviewer or administrator grant is required."

    def has_permission(self, request, view):
        return user_has_staff_role(request.user, "verification_reviewer") or user_has_staff_role(request.user, "administrator")
