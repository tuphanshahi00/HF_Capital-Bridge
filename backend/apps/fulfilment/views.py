from django.core.exceptions import ImproperlyConfigured
from django.db import transaction
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404
from rest_framework import permissions, status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsEmailVerified
from apps.campaigns.models import Campaign, CampaignTeamMembership
from apps.organizations.models import OrganizationMembership
from .models import RewardOrder, RewardSurveyQuestion
from .serializers import BackerRewardOrderSerializer, CreatorRewardOrderSerializer, RewardSurveyQuestionSerializer
from .services import submit_survey, submit_shipping_address, update_fulfilment_status


def can_manage_fulfilment(user, campaign):
    if not user or not user.is_authenticated or not user.is_active:
        return False
    if campaign.creator_id == user.pk:
        return True
    if campaign.organization_id and OrganizationMembership.objects.filter(
        organization_id=campaign.organization_id,
        user=user,
        status=OrganizationMembership.Status.ACTIVE,
        role__in=(OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN),
    ).exists():
        return True
    return CampaignTeamMembership.objects.filter(
        campaign=campaign, user=user, active=True,
        role=CampaignTeamMembership.Role.FULFILMENT_MANAGER,
    ).exists()


class BackerRewardOrdersView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request):
        qs = RewardOrder.objects.filter(supporter=request.user).select_related(
            "campaign", "reward_tier", "donation", "supporter"
        ).prefetch_related("add_ons").order_by("-created_at")[:200]
        return Response({"results": BackerRewardOrderSerializer(qs, many=True).data})


class BackerRewardSurveyView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def post(self, request):
        order = get_object_or_404(RewardOrder.objects.select_related("campaign", "reward_tier"), pk=request.data.get("order_id"), supporter=request.user)
        try:
            order = submit_survey(order=order, supporter=request.user, answers=request.data.get("answers", {}))
        except ImproperlyConfigured as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except ValidationError:
            raise
        return Response(BackerRewardOrderSerializer(order).data)


class BackerRewardShippingView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def post(self, request):
        order = get_object_or_404(RewardOrder.objects.select_related("campaign", "reward_tier"), pk=request.data.get("order_id"), supporter=request.user)
        try:
            order = submit_shipping_address(order=order, supporter=request.user, address=request.data.get("shipping_address", {}))
        except ImproperlyConfigured as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response(BackerRewardOrderSerializer(order).data)


class CreatorRewardOrdersView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request):
        from apps.campaigns.models import CampaignTeamMembership
        campaign_ids = set(Campaign.objects.filter(creator=request.user).values_list("pk", flat=True))
        campaign_ids.update(Campaign.objects.filter(
            organization__memberships__user=request.user,
            organization__memberships__status=OrganizationMembership.Status.ACTIVE,
            organization__memberships__role__in=(OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN),
        ).values_list("pk", flat=True))
        campaign_ids.update(CampaignTeamMembership.objects.filter(
            user=request.user, active=True, role=CampaignTeamMembership.Role.FULFILMENT_MANAGER,
        ).values_list("campaign_id", flat=True))
        qs = RewardOrder.objects.filter(campaign_id__in=campaign_ids).select_related(
            "campaign", "reward_tier", "donation", "supporter"
        ).prefetch_related("add_ons").order_by("-created_at")[:300]
        try:
            rows = CreatorRewardOrderSerializer(qs, many=True).data
        except ImproperlyConfigured as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        return Response({"results": rows})


class CreatorRewardOrderUpdateView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    @transaction.atomic
    def patch(self, request):
        order = get_object_or_404(RewardOrder.objects.select_for_update(of=("self",)).select_related("campaign", "supporter"), pk=request.data.get("order_id"))
        if not can_manage_fulfilment(request.user, order.campaign):
            raise PermissionDenied("Only the creator, organization owner/admin or assigned fulfilment manager can update this order.")
        next_status = str(request.data.get("fulfilment_status") or request.data.get("status") or "")
        try:
            order = update_fulfilment_status(
                order=order,
                actor=request.user,
                next_status=next_status,
                tracking_number=request.data.get("tracking_number", ""),
                carrier=request.data.get("carrier", ""),
            )
        except ValidationError:
            raise
        try:
            return Response(CreatorRewardOrderSerializer(order).data)
        except ImproperlyConfigured as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)


class CreatorSurveyCampaignsView(APIView):
    """List only reward campaigns where the current user can configure fulfilment."""
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]

    def get(self, request):
        campaign_ids = set(Campaign.objects.filter(creator=request.user).values_list("pk", flat=True))
        campaign_ids.update(Campaign.objects.filter(
            organization__memberships__user=request.user,
            organization__memberships__status=OrganizationMembership.Status.ACTIVE,
            organization__memberships__role__in=(OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN),
        ).values_list("pk", flat=True))
        campaign_ids.update(CampaignTeamMembership.objects.filter(
            user=request.user, active=True, role=CampaignTeamMembership.Role.FULFILMENT_MANAGER,
        ).values_list("campaign_id", flat=True))
        campaigns = Campaign.objects.filter(
            pk__in=campaign_ids, campaign_model=Campaign.Model.REWARD,
        ).annotate(
            active_question_count=Count("reward_survey_questions", filter=Q(reward_survey_questions__is_active=True)),
        ).order_by("title")[:300]
        return Response({"results": [{
            "id": str(campaign.pk),
            "slug": campaign.slug,
            "title": campaign.title,
            "status": campaign.status,
            "active_question_count": campaign.active_question_count,
        } for campaign in campaigns]})


class CampaignSurveyQuestionsView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "fulfilment_survey"

    def get_campaign(self, slug):
        return get_object_or_404(Campaign, slug=slug)

    def get(self, request, slug):
        campaign = self.get_campaign(slug)
        if not can_manage_fulfilment(request.user, campaign):
            raise PermissionDenied()
        qs = RewardSurveyQuestion.objects.filter(campaign=campaign).select_related("reward_tier")
        return Response({"results": RewardSurveyQuestionSerializer(qs, many=True).data})

    def post(self, request, slug):
        campaign = self.get_campaign(slug)
        if not can_manage_fulfilment(request.user, campaign):
            raise PermissionDenied()
        if campaign.campaign_model != Campaign.Model.REWARD:
            raise ValidationError("Surveys can only be configured for reward-based campaigns.")
        label = str(request.data.get("label") or "").strip()
        field_type = str(request.data.get("field_type") or "text")
        options = request.data.get("options") or []
        valid_types = {choice for choice, _ in RewardSurveyQuestion.FieldType.choices}
        if not 3 <= len(label) <= 240 or field_type not in valid_types:
            raise ValidationError({"label": "Question label must contain 3–240 characters.", "field_type": "Choose a supported survey field type."})
        if not isinstance(options, list):
            raise ValidationError({"options": "Options must be a list."})
        normalized_options = []
        if field_type == RewardSurveyQuestion.FieldType.CHOICE:
            if not 2 <= len(options) <= 20:
                raise ValidationError({"options": "Choice questions require between 2 and 20 options."})
            seen_values = set()
            for item in options:
                if isinstance(item, dict):
                    value = str(item.get("value") or item.get("label") or "").strip()
                    option_label = str(item.get("label") or value).strip()
                else:
                    value = str(item or "").strip()
                    option_label = value
                if not value or not option_label or len(value) > 160 or len(option_label) > 160 or value.casefold() in seen_values:
                    raise ValidationError({"options": "Choice options must contain unique values and labels up to 160 characters."})
                seen_values.add(value.casefold())
                normalized_options.append({"value": value, "label": option_label})
        elif options:
            raise ValidationError({"options": "Only choice questions can define selectable options."})
        required_value = request.data.get("required", False)
        if not isinstance(required_value, bool):
            raise ValidationError({"required": "This value must be true or false."})
        try:
            sort_order = int(request.data.get("sort_order") or 0)
        except (TypeError, ValueError):
            raise ValidationError({"sort_order": "Enter a valid whole number."})
        if sort_order < 0 or sort_order > 32767:
            raise ValidationError({"sort_order": "Sort order must be between 0 and 32,767."})
        tier_id = request.data.get("reward_tier_id")
        tier = None
        if tier_id:
            from apps.campaigns.models import CampaignRewardTier
            tier = get_object_or_404(CampaignRewardTier, pk=tier_id, campaign=campaign)
        question = RewardSurveyQuestion.objects.create(
            campaign=campaign, reward_tier=tier, label=label, field_type=field_type,
            options=normalized_options, required=required_value,
            sort_order=sort_order, created_by=request.user,
        )
        return Response(RewardSurveyQuestionSerializer(question).data, status=status.HTTP_201_CREATED)


class CampaignSurveyQuestionDetailView(APIView):
    permission_classes = [permissions.IsAuthenticated, IsEmailVerified]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "fulfilment_survey"

    @transaction.atomic
    def patch(self, request, slug, question_id):
        campaign = get_object_or_404(Campaign, slug=slug)
        if not can_manage_fulfilment(request.user, campaign):
            raise PermissionDenied()
        question = get_object_or_404(RewardSurveyQuestion.objects.select_for_update(of=("self",)), campaign=campaign, pk=question_id)
        is_active = request.data.get("is_active")
        if not isinstance(is_active, bool):
            raise ValidationError({"is_active": "This value must be true or false."})
        question.is_active = is_active
        question.save(update_fields=["is_active"])
        return Response(RewardSurveyQuestionSerializer(question).data)
