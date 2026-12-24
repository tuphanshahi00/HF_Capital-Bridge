import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class RewardOrder(models.Model):
    class Status(models.TextChoices):
        AWAITING_SURVEY = "awaiting_survey", "Awaiting survey"
        ADDRESS_REQUIRED = "address_required", "Address required"
        PROCESSING = "processing", "Processing"
        READY_TO_SHIP = "ready_to_ship", "Ready to ship"
        SHIPPED = "shipped", "Shipped"
        DELIVERED = "delivered", "Delivered"
        ISSUE = "issue", "Issue"
        CANCELLED = "cancelled", "Cancelled"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order_reference = models.CharField(max_length=40, unique=True)
    donation = models.OneToOneField("finance.DonationIntent", on_delete=models.PROTECT, related_name="reward_order")
    campaign = models.ForeignKey("campaigns.Campaign", on_delete=models.PROTECT, related_name="reward_orders")
    supporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reward_orders")
    reward_tier = models.ForeignKey("campaigns.CampaignRewardTier", on_delete=models.PROTECT, null=True, blank=True, related_name="orders")
    reward_title_snapshot = models.CharField(max_length=180)
    quantity = models.PositiveSmallIntegerField(default=1)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="NPR")
    status = models.CharField(max_length=24, choices=Status.choices)
    shipping_required = models.BooleanField(default=False)
    shipping_ciphertext = models.BinaryField(null=True, blank=True)
    shipping_submitted_at = models.DateTimeField(null=True, blank=True)
    survey_ciphertext = models.BinaryField(null=True, blank=True)
    # Freeze the exact questions shown when the verified reward order is created.
    # NULL is reserved for legacy orders predating this snapshot field.
    survey_questions_snapshot = models.JSONField(null=True, blank=True, default=None)
    survey_submitted_at = models.DateTimeField(null=True, blank=True)
    carrier = models.CharField(max_length=100, blank=True)
    tracking_number = models.CharField(max_length=180, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "fulfilment_reward_order"
        ordering = ("-created_at",)
        indexes = [
            models.Index(fields=("supporter", "created_at"), name="ful_order_supporter_idx"),
            models.Index(fields=("campaign", "status"), name="ful_order_campaign_idx"),
        ]
        constraints = [
            models.CheckConstraint(condition=models.Q(amount__gt=0), name="ful_order_amount_positive"),
            models.CheckConstraint(condition=models.Q(currency="NPR"), name="ful_order_npr_only"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="ful_order_quantity_positive"),
        ]


class RewardOrderAddOn(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(RewardOrder, on_delete=models.CASCADE, related_name="add_ons")
    title_snapshot = models.CharField(max_length=180)
    unit_amount = models.DecimalField(max_digits=14, decimal_places=2)
    quantity = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "fulfilment_reward_order_addon"
        constraints = [
            models.CheckConstraint(condition=models.Q(unit_amount__gt=0), name="ful_order_addon_amount_positive"),
            models.CheckConstraint(condition=models.Q(quantity__gt=0), name="ful_order_addon_quantity_positive"),
        ]


class RewardSurveyQuestion(models.Model):
    class FieldType(models.TextChoices):
        TEXT = "text", "Text"
        TEXTAREA = "textarea", "Long text"
        EMAIL = "email", "Email"
        NUMBER = "number", "Number"
        CHOICE = "choice", "Choice"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey("campaigns.Campaign", on_delete=models.CASCADE, related_name="reward_survey_questions")
    reward_tier = models.ForeignKey("campaigns.CampaignRewardTier", on_delete=models.CASCADE, null=True, blank=True, related_name="survey_questions")
    label = models.CharField(max_length=240)
    field_type = models.CharField(max_length=16, choices=FieldType.choices, default=FieldType.TEXT)
    options = models.JSONField(default=list, blank=True)
    required = models.BooleanField(default=False)
    is_active = models.BooleanField(default=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reward_survey_questions_created")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "fulfilment_reward_survey_question"
        ordering = ("sort_order", "created_at")
        constraints = [models.CheckConstraint(condition=models.Q(field_type__in=["text", "textarea", "email", "number", "choice"]), name="ful_survey_field_type_valid")]


class RewardFulfilmentEvent(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    order = models.ForeignKey(RewardOrder, on_delete=models.PROTECT, related_name="events")
    actor = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="reward_fulfilment_events")
    from_status = models.CharField(max_length=24, blank=True)
    to_status = models.CharField(max_length=24)
    note = models.CharField(max_length=500, blank=True)
    carrier_snapshot = models.CharField(max_length=100, blank=True)
    tracking_snapshot = models.CharField(max_length=180, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "fulfilment_reward_event"
        ordering = ("-created_at",)
