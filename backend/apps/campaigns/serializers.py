from decimal import Decimal

from django.utils import timezone
from rest_framework import serializers
from rest_framework.reverse import reverse

from apps.accounts.models import User
from apps.organizations.models import OrganizationMembership
from .category_policy import is_campaign_model_available
from .models import (
    Campaign,
    CampaignBudgetItem,
    CampaignEvidence,
    CampaignEvidenceReviewEvent,
    CampaignFAQ,
    CampaignMedia,
    CampaignMilestone,
    CampaignRewardAddOn,
    CampaignRewardTier,
    CampaignReviewEvent,
    CampaignTeamMembership,
    CampaignUpdate,
)
from .permissions import can_view_campaign_draft, can_review_campaign
from .uploads import inspect_campaign_upload


class CampaignBudgetItemSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(required=False)

    class Meta:
        model = CampaignBudgetItem
        fields = ("id", "label", "amount", "details", "sort_order")
        read_only_fields = ("sort_order",)

    def validate_amount(self, value):
        if value <= Decimal("0"):
            raise serializers.ValidationError("Budget amount must be greater than zero.")
        return value


class CampaignMilestoneSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(required=False)
    # HTML date inputs commonly submit an empty string when no date is selected.
    # Treat that as "no due date" rather than rejecting the entire campaign save.
    due_date = serializers.DateField(required=False, allow_null=True)

    def to_internal_value(self, data):
        if isinstance(data, dict) and data.get("due_date") == "":
            data = {**data, "due_date": None}
        return super().to_internal_value(data)

    class Meta:
        model = CampaignMilestone
        fields = ("id", "title", "due_date", "description", "sort_order")
        read_only_fields = ("sort_order",)

    def get_claimed_quantity(self, obj):
        annotated = getattr(obj, "claimed_quantity", None)
        if annotated is not None:
            return int(annotated)
        from apps.finance.models import DonationIntent
        return obj.donation_intents.filter(
            status__in=(DonationIntent.Status.CREATED, DonationIntent.Status.PENDING, DonationIntent.Status.SUCCEEDED)
        ).count()

    def validate(self, attrs):
        title = str(attrs.get("title", "")).strip()
        description = str(attrs.get("description", "")).strip()
        if not title or not description:
            raise serializers.ValidationError("Each milestone needs a title and description.")
        if attrs.get("due_date") and attrs["due_date"] < timezone.localdate():
            raise serializers.ValidationError({"due_date": "Milestone date cannot be in the past."})
        attrs["title"] = title
        attrs["description"] = description
        return attrs


class CampaignFAQSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(required=False)

    class Meta:
        model = CampaignFAQ
        fields = ("id", "question", "answer", "sort_order", "is_public")
        read_only_fields = ("sort_order", "is_public")

    def validate(self, attrs):
        question = str(attrs.get("question", "")).strip()
        answer = str(attrs.get("answer", "")).strip()
        if not question or not answer:
            raise serializers.ValidationError("Each FAQ needs a question and answer.")
        attrs["question"] = question
        attrs["answer"] = answer
        return attrs


class CampaignRewardAddOnSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(required=False)

    class Meta:
        model = CampaignRewardAddOn
        fields = ("id", "title", "description", "amount", "sort_order")
        read_only_fields = ("sort_order",)

    def validate(self, attrs):
        title = str(attrs.get("title", "")).strip()
        amount = attrs.get("amount")
        if not title or amount is None or amount <= Decimal("0"):
            raise serializers.ValidationError("Each add-on needs a title and a positive amount.")
        attrs["title"] = title
        return attrs


class CampaignRewardTierSerializer(serializers.ModelSerializer):
    id = serializers.UUIDField(required=False)
    add_ons = CampaignRewardAddOnSerializer(many=True, required=False)
    claimed_quantity = serializers.SerializerMethodField()

    class Meta:
        model = CampaignRewardTier
        fields = (
            "id", "title", "description", "amount", "quantity_limit",
            "estimated_delivery", "requires_shipping", "sort_order", "is_active", "add_ons", "claimed_quantity",
        )
        read_only_fields = ("sort_order", "is_active")
        extra_kwargs = {"quantity_limit": {"max_value": 1_000_000, "min_value": 1}}

    def get_claimed_quantity(self, obj):
        annotated = getattr(obj, "claimed_quantity", None)
        if annotated is not None:
            return int(annotated)
        from apps.finance.models import DonationIntent
        return obj.donation_intents.filter(
            status__in=(DonationIntent.Status.CREATED, DonationIntent.Status.PENDING, DonationIntent.Status.SUCCEEDED)
        ).count()

    def validate(self, attrs):
        title = str(attrs.get("title", "")).strip()
        amount = attrs.get("amount")
        if not title or amount is None or amount <= Decimal("0"):
            raise serializers.ValidationError("Each reward tier needs a title and a positive amount.")
        delivery = str(attrs.get("estimated_delivery", "") or "")
        if delivery and (len(delivery) != 7 or delivery[4] != "-" or not delivery[:4].isdigit() or not delivery[5:].isdigit() or not 1 <= int(delivery[5:]) <= 12):
            raise serializers.ValidationError({"estimated_delivery": "Use YYYY-MM for estimated delivery."})
        attrs["title"] = title
        attrs["estimated_delivery"] = delivery
        return attrs


class CampaignMediaSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = CampaignMedia
        fields = ("id", "kind", "original_filename", "mime_type", "file_size", "alt_text", "sort_order", "is_public", "file_url", "created_at")
        read_only_fields = fields

    def get_file_url(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not obj.is_public and not (can_view_campaign_draft(user, obj.campaign) or can_review_campaign(user, obj.campaign)):
            return None
        path = reverse("campaign-media-file", kwargs={"slug": obj.campaign.slug, "media_id": obj.pk}, request=request)
        return path


class CampaignMediaUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = CampaignMedia
        fields = ("sort_order", "alt_text")

    def validate_alt_text(self, value):
        value = str(value or "").strip()
        return value


class CampaignEvidenceReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=(
        CampaignEvidence.Status.VERIFIED,
        CampaignEvidence.Status.CHANGES_REQUESTED,
        CampaignEvidence.Status.REJECTED,
    ))
    note = serializers.CharField(required=False, allow_blank=True, max_length=2000)

    def validate(self, attrs):
        note = str(attrs.get("note", "")).strip()
        if attrs["decision"] in {CampaignEvidence.Status.CHANGES_REQUESTED, CampaignEvidence.Status.REJECTED} and not note:
            raise serializers.ValidationError({"note": "A clear reason is required for this evidence decision."})
        attrs["note"] = note
        return attrs


class CampaignEvidenceReviewEventSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.CharField(source="reviewer.display_name", read_only=True)

    class Meta:
        model = CampaignEvidenceReviewEvent
        fields = ("id", "decision", "note", "reviewer_name", "created_at")
        read_only_fields = fields


class CampaignEvidenceSerializer(serializers.ModelSerializer):
    reviewed_by_name = serializers.CharField(source="reviewed_by.display_name", read_only=True, allow_null=True)

    class Meta:
        model = CampaignEvidence
        fields = ("id", "evidence_type", "original_filename", "mime_type", "file_size", "status", "review_note", "reviewed_by_name", "created_at")
        read_only_fields = fields


class CampaignSummarySerializer(serializers.ModelSerializer):
    creator_name = serializers.CharField(source="creator.display_name", read_only=True)
    confirmed_amount_raised = serializers.SerializerMethodField()
    confirmed_supporter_count = serializers.SerializerMethodField()
    media = CampaignMediaSerializer(source="media_items", many=True, read_only=True)

    class Meta:
        model = Campaign
        fields = (
            "id", "creator", "creator_name", "organization", "title", "slug", "short_description",
            "campaign_model", "category", "country", "location", "beneficiary_name",
            "goal_amount", "currency", "deadline", "status", "created_at", "updated_at",
            "confirmed_amount_raised", "confirmed_supporter_count", "media",
        )
        read_only_fields = fields

    def get_confirmed_amount_raised(self, obj):
        if not hasattr(obj, "_confirmed_gross") or not hasattr(obj, "_processed_refunds"):
            return None
        net_amount = max(Decimal("0.00"), obj._confirmed_gross - obj._processed_refunds)
        return f"{net_amount:.2f}"

    def get_confirmed_supporter_count(self, obj):
        if not hasattr(obj, "_confirmed_supporter_total"):
            return None
        return max(0, int(obj._confirmed_supporter_total or 0))


class CampaignSerializer(serializers.ModelSerializer):
    creator_name = serializers.CharField(source="creator.display_name", read_only=True)
    confirmed_amount_raised = serializers.SerializerMethodField()
    confirmed_supporter_count = serializers.SerializerMethodField()
    budget_items = CampaignBudgetItemSerializer(many=True, read_only=True)
    milestones = CampaignMilestoneSerializer(many=True, read_only=True)
    faqs = CampaignFAQSerializer(many=True, read_only=True)
    reward_tiers = CampaignRewardTierSerializer(many=True, read_only=True)
    media = CampaignMediaSerializer(source="media_items", many=True, read_only=True)

    class Meta:
        model = Campaign
        fields = (
            "id", "creator", "creator_name", "organization", "title", "slug", "short_description", "story",
            "campaign_model", "category", "country", "location", "beneficiary_name", "beneficiary_relationship",
            "beneficiary_consent", "goal_amount", "currency", "deadline", "status", "identity_verification_status",
            "beneficiary_verification_status", "campaign_verification_status", "payment_eligibility", "featured",
            "submitted_at", "published_at", "created_at", "updated_at", "confirmed_amount_raised",
            "confirmed_supporter_count", "budget_items", "milestones", "faqs", "reward_tiers", "media",
        )
        read_only_fields = (
            "id", "creator", "status", "identity_verification_status", "beneficiary_verification_status",
            "campaign_verification_status", "payment_eligibility", "featured", "submitted_at", "published_at",
            "created_at", "updated_at", "confirmed_amount_raised", "confirmed_supporter_count",
            "budget_items", "milestones", "faqs", "reward_tiers", "media",
        )

    def get_confirmed_amount_raised(self, obj):
        if not hasattr(obj, "_confirmed_gross") or not hasattr(obj, "_processed_refunds"):
            return None
        net_amount = max(Decimal("0.00"), obj._confirmed_gross - obj._processed_refunds)
        return f"{net_amount:.2f}"

    def get_confirmed_supporter_count(self, obj):
        if not hasattr(obj, "_confirmed_supporter_total"):
            return None
        return max(0, int(obj._confirmed_supporter_total or 0))

    def validate_organization(self, organization):
        if organization is None:
            return organization
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not user or not user.is_authenticated:
            raise serializers.ValidationError("Sign in before attaching a campaign to an organization.")
        allowed_roles = (OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN, OrganizationMembership.Role.EDITOR)
        has_access = OrganizationMembership.objects.filter(
            organization=organization, user=user, status=OrganizationMembership.Status.ACTIVE, role__in=allowed_roles
        ).exists()
        if not has_access:
            raise serializers.ValidationError("You need an active organization owner, admin or editor membership to create or attach campaigns.")
        return organization

    def validate(self, attrs):
        instance = self.instance
        model = attrs.get("campaign_model", getattr(instance, "campaign_model", Campaign.Model.DONATION))
        if not is_campaign_model_available(model):
            raise serializers.ValidationError({"campaign_model": "This model is disabled pending Nepal legal and provider review."})
        amount = attrs.get("goal_amount", getattr(instance, "goal_amount", None))
        if amount is not None and amount <= 0:
            raise serializers.ValidationError({"goal_amount": "Goal amount must be greater than zero."})
        # A goal change through the legacy campaign-detail route must still
        # respect already-persisted budget allocations.
        if instance and amount is not None and "budget_items" not in attrs:
            current_budget_total = sum(instance.budget_items.values_list("amount", flat=True), Decimal("0.00"))
            if current_budget_total > amount:
                raise serializers.ValidationError({"goal_amount": "The new campaign goal cannot be lower than the saved budget breakdown."})
        if instance and model != Campaign.Model.REWARD and "reward_tiers" not in attrs and instance.reward_tiers.exists():
            raise serializers.ValidationError({"campaign_model": "Remove the existing reward tiers in Creator Studio before switching this campaign to donation-based."})
        currency = attrs.get("currency", getattr(instance, "currency", "NPR"))
        if currency != currency.upper() or len(currency) != 3:
            raise serializers.ValidationError({"currency": "Use a three-letter uppercase ISO currency code."})
        deadline = attrs.get("deadline", getattr(instance, "deadline", None))
        if deadline and deadline < timezone.localdate():
            raise serializers.ValidationError({"deadline": "Deadline cannot be in the past."})
        if attrs.get("beneficiary_consent") is False and instance and instance.beneficiary_consent:
            attrs["beneficiary_consent_confirmed_at"] = None
        elif attrs.get("beneficiary_consent") is True and (not instance or not instance.beneficiary_consent):
            attrs["beneficiary_consent_confirmed_at"] = timezone.now()
        return attrs


class CampaignStudioSerializer(CampaignSerializer):
    budget_items = CampaignBudgetItemSerializer(many=True, required=False)
    milestones = CampaignMilestoneSerializer(many=True, required=False)
    faqs = CampaignFAQSerializer(many=True, required=False)
    reward_tiers = CampaignRewardTierSerializer(many=True, required=False)

    NESTED_FIELDS = ("budget_items", "milestones", "faqs", "reward_tiers")

    def validate(self, attrs):
        attrs = super().validate(attrs)
        goal = attrs.get("goal_amount", getattr(self.instance, "goal_amount", None))
        currency = attrs.get("currency", getattr(self.instance, "currency", "NPR"))
        budget_items = attrs.get("budget_items")
        if budget_items is not None:
            total = sum((item["amount"] for item in budget_items), Decimal("0.00"))
            if goal is not None and total > goal:
                raise serializers.ValidationError({"budget_items": "The budget breakdown cannot exceed the campaign goal."})
        reward_tiers = attrs.get("reward_tiers")
        model = attrs.get("campaign_model", getattr(self.instance, "campaign_model", Campaign.Model.DONATION))
        if reward_tiers is not None and model != Campaign.Model.REWARD and reward_tiers:
            raise serializers.ValidationError({"reward_tiers": "Reward tiers are only available for reward-based campaigns."})
        for field in ("budget_items", "milestones", "faqs", "reward_tiers"):
            values = attrs.get(field)
            if values is not None and len(values) > 50:
                raise serializers.ValidationError({field: "A campaign can contain at most 50 entries in this section."})
        return attrs

    @staticmethod
    def _sync_simple_rows(*, campaign, field, model, rows):
        existing = {str(item.pk): item for item in getattr(campaign, field).all()}
        retained = set()
        for index, payload in enumerate(rows):
            row = dict(payload)
            row_id = row.pop("id", None)
            if row_id is not None:
                key = str(row_id)
                item = existing.get(key)
                if item is None:
                    raise serializers.ValidationError({field: f"Entry {key} does not belong to this campaign."})
                for name, value in row.items():
                    setattr(item, name, value)
                item.sort_order = index
                item.save()
            else:
                item = model.objects.create(campaign=campaign, sort_order=index, **row)
            retained.add(str(item.pk))
        # These sections have no financial or fulfilment references; rows
        # omitted from the submitted authoritative list can be removed.
        for key, item in existing.items():
            if key not in retained:
                item.delete()

    @staticmethod
    def _sync_reward_tiers(*, campaign, rows):
        existing = {str(item.pk): item for item in campaign.reward_tiers.prefetch_related("add_ons").all()}
        retained = set()
        for index, payload in enumerate(rows):
            row = dict(payload)
            row_id = row.pop("id", None)
            add_ons = row.pop("add_ons", None)
            if row_id is not None:
                key = str(row_id)
                tier = existing.get(key)
                if tier is None:
                    raise serializers.ValidationError({"reward_tiers": f"Reward tier {key} does not belong to this campaign."})
                has_claims = tier.donation_intents.exists() or tier.orders.exists()
                if has_claims:
                    protected_fields = ("title", "description", "amount", "quantity_limit", "estimated_delivery", "requires_shipping")
                    changed = [name for name in protected_fields if name in row and getattr(tier, name) != row[name]]
                    if changed:
                        raise serializers.ValidationError({
                            "reward_tiers": f"Reward tier '{tier.title}' already has donations or orders; its purchased terms cannot be changed ({', '.join(changed)})."
                        })
                for name, value in row.items():
                    setattr(tier, name, value)
                tier.sort_order = index
                tier.save()
            else:
                tier = CampaignRewardTier.objects.create(campaign=campaign, sort_order=index, **row)
            retained.add(str(tier.pk))
            if add_ons is not None:
                CampaignStudioSerializer._sync_add_ons(tier=tier, rows=add_ons)

        for key, tier in existing.items():
            if key in retained:
                continue
            if tier.donation_intents.exists() or tier.orders.exists() or tier.survey_questions.exists():
                # Preserve historical foreign-key targets and survey setup.
                tier.is_active = False
                tier.save(update_fields=("is_active",))
            else:
                tier.delete()

    @staticmethod
    def _sync_add_ons(*, tier, rows):
        existing = {str(item.pk): item for item in tier.add_ons.all()}
        retained = set()
        for index, payload in enumerate(rows):
            row = dict(payload)
            row_id = row.pop("id", None)
            if row_id is not None:
                key = str(row_id)
                add_on = existing.get(key)
                if add_on is None:
                    raise serializers.ValidationError({"add_ons": f"Add-on {key} does not belong to this reward tier."})
                if add_on.donation_selections.exists():
                    changed = [name for name in ("title", "description", "amount") if name in row and getattr(add_on, name) != row[name]]
                    if changed:
                        raise serializers.ValidationError({
                            "add_ons": f"Add-on '{add_on.title}' has already been selected; its terms cannot be changed."
                        })
                for name, value in row.items():
                    setattr(add_on, name, value)
                add_on.sort_order = index
                add_on.save()
            else:
                add_on = CampaignRewardAddOn.objects.create(reward_tier=tier, sort_order=index, **row)
            retained.add(str(add_on.pk))
        for key, add_on in existing.items():
            if key not in retained:
                if add_on.donation_selections.exists():
                    raise serializers.ValidationError({
                        "add_ons": f"Add-on '{add_on.title}' has already been selected and cannot be removed."
                    })
                add_on.delete()

    def create(self, validated_data):
        nested = {field: validated_data.pop(field) for field in self.NESTED_FIELDS if field in validated_data}
        from django.db import transaction
        with transaction.atomic():
            campaign = super().create(validated_data)
            if "budget_items" in nested:
                self._sync_simple_rows(campaign=campaign, field="budget_items", model=CampaignBudgetItem, rows=nested["budget_items"])
            if "milestones" in nested:
                self._sync_simple_rows(campaign=campaign, field="milestones", model=CampaignMilestone, rows=nested["milestones"])
            if "faqs" in nested:
                self._sync_simple_rows(campaign=campaign, field="faqs", model=CampaignFAQ, rows=nested["faqs"])
            if "reward_tiers" in nested:
                self._sync_reward_tiers(campaign=campaign, rows=nested["reward_tiers"])
        return campaign

    def update(self, instance, validated_data):
        nested = {field: validated_data.pop(field) for field in self.NESTED_FIELDS if field in validated_data}
        from django.db import transaction
        with transaction.atomic():
            instance = super().update(instance, validated_data)
            if "budget_items" in nested:
                self._sync_simple_rows(campaign=instance, field="budget_items", model=CampaignBudgetItem, rows=nested["budget_items"])
            if "milestones" in nested:
                self._sync_simple_rows(campaign=instance, field="milestones", model=CampaignMilestone, rows=nested["milestones"])
            if "faqs" in nested:
                self._sync_simple_rows(campaign=instance, field="faqs", model=CampaignFAQ, rows=nested["faqs"])
            if "reward_tiers" in nested:
                self._sync_reward_tiers(campaign=instance, rows=nested["reward_tiers"])
        return instance


class CampaignMediaUploadSerializer(serializers.Serializer):
    kind = serializers.ChoiceField(choices=CampaignMedia.Kind.choices)
    file = serializers.FileField()
    client_upload_id = serializers.UUIDField(required=False)
    sort_order = serializers.IntegerField(required=False, min_value=0, max_value=255, default=0)
    alt_text = serializers.CharField(required=False, allow_blank=True, max_length=300)

    def validate(self, attrs):
        kind = attrs["kind"]
        purpose = "video" if kind == CampaignMedia.Kind.VIDEO else "image"
        attrs.update(inspect_campaign_upload(attrs["file"], purpose=purpose))
        return attrs


class CampaignEvidenceUploadSerializer(serializers.Serializer):
    evidence_type = serializers.ChoiceField(choices=CampaignEvidence.EvidenceType.choices)
    file = serializers.FileField()
    client_upload_id = serializers.UUIDField(required=False)

    def validate(self, attrs):
        attrs.update(inspect_campaign_upload(attrs["file"], purpose="evidence"))
        return attrs


class CampaignSubmitSerializer(serializers.Serializer):
    confirm_accuracy = serializers.BooleanField()

    def validate_confirm_accuracy(self, value):
        if not value:
            raise serializers.ValidationError("Confirm the campaign information is accurate before submission.")
        return value


class ReviewDecisionSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=["changes_requested", "rejected", "approved"])
    note = serializers.CharField(required=False, allow_blank=True, max_length=3000)

    def validate(self, attrs):
        decision = attrs["decision"]
        note = attrs.get("note", "").strip()
        if decision in {"changes_requested", "rejected"} and not note:
            raise serializers.ValidationError({"note": "A clear reason is required for this decision."})
        attrs["note"] = note
        return attrs


class ReviewAssignmentSerializer(serializers.Serializer):
    reviewer_id = serializers.UUIDField()
    note = serializers.CharField(required=False, allow_blank=True, max_length=1000)


class CampaignReviewEventSerializer(serializers.ModelSerializer):
    reviewer_name = serializers.CharField(source="reviewer.display_name", read_only=True)
    reviewer_email = serializers.EmailField(source="reviewer.email", read_only=True)

    class Meta:
        model = CampaignReviewEvent
        fields = ("id", "decision", "note", "reviewer_name", "reviewer_email", "created_at")
        read_only_fields = fields


class CampaignTeamSerializer(serializers.ModelSerializer):
    user = serializers.PrimaryKeyRelatedField(queryset=User.objects.all(), required=False)
    email = serializers.EmailField(write_only=True, required=False, allow_blank=False)
    user_name = serializers.CharField(source="user.display_name", read_only=True)
    user_email = serializers.EmailField(source="user.email", read_only=True)

    class Meta:
        model = CampaignTeamMembership
        fields = ("id", "user", "email", "user_name", "user_email", "role", "active", "created_at")
        read_only_fields = ("id", "user_name", "user_email", "active", "created_at")

    def validate_user(self, user):
        if not user.is_active or not user.email_verified_at:
            raise serializers.ValidationError("Team members must be active accounts with a verified email.")
        return user

    def validate(self, attrs):
        request = self.context.get("request")
        provided_user = attrs.get("user")
        provided_email = attrs.pop("email", None)
        if bool(provided_user) == bool(provided_email):
            raise serializers.ValidationError({"email": "Provide exactly one existing account ID or verified account email."})
        if provided_email:
            normalized_email = provided_email.strip().lower()
            provided_user = User.objects.filter(email__iexact=normalized_email).first()
            if provided_user is None:
                raise serializers.ValidationError({"email": "No account with this email address was found. The person must register first."})
            attrs["user"] = self.validate_user(provided_user)
        if request and provided_user and provided_user.pk == request.user.pk:
            raise serializers.ValidationError({"email": "The campaign creator already has owner access and cannot be added as a team member."})
        return attrs


class CampaignUpdateSerializer(serializers.ModelSerializer):
    # Public visibility is an explicit creator decision, never inferred from
    # campaign status alone. The view additionally enforces public campaign state.
    publish_publicly = serializers.BooleanField(write_only=True, required=False)

    class Meta:
        model = CampaignUpdate
        fields = ("id", "campaign", "author", "title", "body", "is_public", "publish_publicly", "created_at", "updated_at")
        read_only_fields = ("id", "campaign", "author", "is_public", "created_at", "updated_at")

    def validate_title(self, value):
        value = str(value or "").strip()
        if not value:
            raise serializers.ValidationError("Add a title for this campaign update.")
        return value

    def validate_body(self, value):
        value = str(value or "").strip()
        if not value:
            raise serializers.ValidationError("Add the update content before saving.")
        return value

