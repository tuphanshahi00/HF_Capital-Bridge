import uuid
from decimal import Decimal
from django.conf import settings
from django.db import models
from django.db.models import Q
from django.utils import timezone


class PaymentQuote(models.Model):
    """Short-lived server-calculated quote; never proof of payment."""
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CONSUMED = "consumed", "Consumed"
        EXPIRED = "expired", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    supporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payment_quotes")
    campaign = models.ForeignKey("campaigns.Campaign", on_delete=models.PROTECT, related_name="payment_quotes")
    reward_tier = models.ForeignKey(
        "campaigns.CampaignRewardTier", on_delete=models.PROTECT, null=True, blank=True,
        related_name="payment_quotes",
    )
    currency = models.CharField(max_length=3, default="NPR")
    subtotal = models.DecimalField(max_digits=14, decimal_places=2)
    platform_fee = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    processing_fee = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    total = models.DecimalField(max_digits=14, decimal_places=2)
    line_items = models.JSONField(default=list)
    selected_add_ons = models.JSONField(default=list, blank=True)
    is_anonymous = models.BooleanField(default=False)
    donor_display_name = models.CharField(max_length=120, blank=True)
    message_to_creator = models.CharField(max_length=500, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    expires_at = models.DateTimeField()
    consumed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "payments_quote"
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(condition=Q(currency="NPR"), name="pay_quote_npr_only"),
            models.CheckConstraint(condition=Q(subtotal__gt=0), name="pay_quote_subtotal_positive"),
            models.CheckConstraint(condition=Q(platform_fee__gte=0) & Q(processing_fee__gte=0), name="pay_quote_fees_nonnegative"),
            models.CheckConstraint(condition=Q(total__gt=0), name="pay_quote_total_positive"),
        ]


class PaymentAttempt(models.Model):
    class Provider(models.TextChoices):
        MOCK = "mock", "Mock sandbox"
        ESEWA = "esewa", "eSewa (not configured)"
        KHALTI = "khalti", "Khalti (not configured)"
        FONEPAY = "fonepay", "Fonepay (not configured)"
        CONNECTIPS = "connectips", "connectIPS (not configured)"

    class Status(models.TextChoices):
        CREATED = "created", "Created"
        PENDING = "pending", "Pending"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
        EXPIRED = "expired", "Expired"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donation = models.ForeignKey("finance.DonationIntent", on_delete=models.PROTECT, related_name="payment_attempts")
    provider = models.CharField(max_length=16, choices=Provider.choices)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.CREATED)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="NPR")
    merchant_reference = models.CharField(max_length=80, unique=True)
    idempotency_key = models.CharField(max_length=128, unique=True)
    provider_reference = models.CharField(max_length=180, blank=True)
    expires_at = models.DateTimeField(null=True, blank=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    failure_reason = models.CharField(max_length=500, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "payments_attempt"
        ordering = ("-created_at",)
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="pay_attempt_amount_positive"),
            models.CheckConstraint(condition=Q(currency="NPR"), name="pay_attempt_npr_only"),
            models.UniqueConstraint(
                fields=("provider", "provider_reference"),
                condition=~Q(provider_reference=""),
                name="pay_provider_ref_uniq",
            ),
        ]


class ProviderEvent(models.Model):
    class ProcessingStatus(models.TextChoices):
        RECEIVED = "received", "Received"
        VERIFIED = "verified", "Verified"
        REJECTED = "rejected", "Rejected"
        PROCESSED = "processed", "Processed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    attempt = models.ForeignKey(PaymentAttempt, on_delete=models.PROTECT, related_name="events")
    provider = models.CharField(max_length=16, choices=PaymentAttempt.Provider.choices)
    event_id = models.CharField(max_length=180)
    payload_sha256 = models.CharField(max_length=64)
    signature_valid = models.BooleanField(default=False)
    processing_status = models.CharField(max_length=16, choices=ProcessingStatus.choices, default=ProcessingStatus.RECEIVED)
    received_at = models.DateTimeField(default=timezone.now, editable=False)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "payments_provider_event"
        constraints = [models.UniqueConstraint(fields=("provider", "event_id"), name="uniq_provider_event_id")]
        ordering = ("-received_at",)
