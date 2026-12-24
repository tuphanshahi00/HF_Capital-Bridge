import uuid
from decimal import Decimal
from contextlib import contextmanager
from contextvars import ContextVar
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class DonationIntent(models.Model):
    """A donor's intention only; never evidence that funds were received."""
    class Status(models.TextChoices):
        CREATED = "created", "Created"
        PENDING = "pending", "Pending provider confirmation"
        SUCCEEDED = "succeeded", "Succeeded"
        FAILED = "failed", "Failed"
        CANCELLED = "cancelled", "Cancelled"
        REFUNDED = "refunded", "Refunded"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey("campaigns.Campaign", on_delete=models.PROTECT, related_name="donation_intents")
    supporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="donation_intents")
    reward_tier = models.ForeignKey(
        "campaigns.CampaignRewardTier", on_delete=models.PROTECT, null=True, blank=True,
        related_name="donation_intents",
    )
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="NPR")
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.CREATED)
    idempotency_key = models.CharField(max_length=128, unique=True)
    provider = models.CharField(max_length=40, blank=True)
    provider_reference = models.CharField(max_length=180, blank=True)
    donor_display_name = models.CharField(max_length=120, blank=True)
    message_to_creator = models.CharField(max_length=500, blank=True)
    is_anonymous = models.BooleanField(default=False)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "finance_donation_intent"
        indexes = [models.Index(fields=("campaign", "status"), name="fin_donation_camp_status_idx")]
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="fin_donation_amount_positive"),
            models.CheckConstraint(condition=Q(currency="NPR"), name="fin_donation_npr_only"),
        ]

    def clean(self):
        if self.currency != "NPR":
            raise ValidationError({"currency": "Only NPR is enabled in this Nepal-first financial foundation."})
        if self.campaign_id:
            campaign = self.campaign
            if campaign.payment_eligibility != "enabled" or campaign.status != "active":
                raise ValidationError({"campaign": "This campaign is not enabled to receive payments."})
            if campaign.campaign_model not in {"donation", "reward"}:
                raise ValidationError({"campaign": "This campaign model is not enabled for contributions."})
            if campaign.currency != self.currency:
                raise ValidationError({"currency": "Donation currency must match the campaign currency."})
            if self.reward_tier_id and (
                self.reward_tier.campaign_id != campaign.pk or not self.reward_tier.is_active
                or campaign.campaign_model != "reward"
            ):
                raise ValidationError({"reward_tier": "The selected reward is not available for this campaign."})


class DonationIntentAddOn(models.Model):
    """Immutable price snapshot for an add-on selected for a reward contribution."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donation = models.ForeignKey(DonationIntent, on_delete=models.PROTECT, related_name="selected_add_ons")
    reward_add_on = models.ForeignKey(
        "campaigns.CampaignRewardAddOn", on_delete=models.PROTECT, related_name="donation_selections"
    )
    title_snapshot = models.CharField(max_length=180)
    unit_amount = models.DecimalField(max_digits=14, decimal_places=2)
    quantity = models.PositiveSmallIntegerField(default=1)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "finance_donation_add_on"
        constraints = [
            models.UniqueConstraint(fields=("donation", "reward_add_on"), name="uniq_donation_reward_addon"),
            models.CheckConstraint(condition=Q(unit_amount__gt=0), name="fin_addon_unit_positive"),
            models.CheckConstraint(condition=Q(quantity__gt=0), name="fin_addon_quantity_positive"),
        ]


class LedgerAccount(models.Model):
    class Kind(models.TextChoices):
        CASH_CLEARING = "cash_clearing", "Cash clearing"
        CAMPAIGN_PAYABLE = "campaign_payable", "Campaign payable"
        PLATFORM_REVENUE = "platform_revenue", "Platform revenue"
        REFUND_PAYABLE = "refund_payable", "Approved refunds payable"
        PAYOUT_PAYABLE = "payout_payable", "Approved payouts payable"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=48, unique=True)
    name = models.CharField(max_length=120)
    kind = models.CharField(max_length=24, choices=Kind.choices)
    currency = models.CharField(max_length=3, default="NPR")
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "finance_ledger_account"
        constraints = [models.CheckConstraint(condition=Q(currency="NPR"), name="fin_account_npr_only")]


_ledger_posting_allowed = ContextVar("capital_bridge_ledger_posting_allowed", default=False)


@contextmanager
def ledger_posting_context():
    """Allow the financial posting service to create a journal and its entries."""
    token = _ledger_posting_allowed.set(True)
    try:
        yield
    finally:
        _ledger_posting_allowed.reset(token)


class LedgerTransactionQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Ledger transactions are immutable. Post a reversal instead of editing a transaction.")

    def delete(self):
        raise ValidationError("Ledger transactions are immutable and cannot be deleted.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Ledger transactions are immutable and cannot be bulk-updated.")

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Ledger transactions must be created through the posting service.")


class LedgerTransaction(models.Model):
    class Status(models.TextChoices):
        POSTED = "posted", "Posted"
        REVERSED = "reversed", "Reversed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    idempotency_key = models.CharField(max_length=128, unique=True)
    reference_type = models.CharField(max_length=40)
    reference_id = models.CharField(max_length=80)
    description = models.CharField(max_length=240)
    currency = models.CharField(max_length=3, default="NPR")
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.POSTED)
    reversal_of = models.OneToOneField("self", on_delete=models.PROTECT, null=True, blank=True, related_name="reversal")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    objects = LedgerTransactionQuerySet.as_manager()

    class Meta:
        db_table = "finance_ledger_transaction"
        ordering = ("created_at",)
        constraints = [models.CheckConstraint(condition=Q(currency="NPR"), name="fin_transaction_npr_only")]

    def save(self, *args, **kwargs):
        if self._state.adding and not _ledger_posting_allowed.get():
            raise ValidationError("Ledger transactions must be created through the balanced posting service.")
        if self.pk and not self._state.adding:
            previous = LedgerTransaction.objects.filter(pk=self.pk).values(
                "idempotency_key", "reference_type", "reference_id", "description", "currency", "status", "reversal_of_id"
            ).first()
            if previous:
                update_fields = kwargs.get("update_fields")
                field_aliases = {"reversal_of": "reversal_of_id"}
                selected = set(update_fields) if update_fields is not None else {
                    "idempotency_key", "reference_type", "reference_id", "description", "currency", "status", "reversal_of_id"
                }
                selected = {field_aliases.get(field, field) for field in selected}
                current = {
                    "idempotency_key": self.idempotency_key,
                    "reference_type": self.reference_type,
                    "reference_id": self.reference_id,
                    "description": self.description,
                    "currency": self.currency,
                    "status": self.status,
                    "reversal_of_id": self.reversal_of_id,
                }
                changed = {field for field in selected if field in current and previous[field] != current[field]}
                allowed_reversal_link = (
                    _ledger_posting_allowed.get()
                    and changed == {"reversal_of_id"}
                    and previous["reversal_of_id"] is None
                    and self.reversal_of_id is not None
                    and self.reference_type == "reversal"
                    and self.reference_id == str(self.reversal_of_id)
                )
                allowed_reverse_status = (
                    _ledger_posting_allowed.get()
                    and changed == {"status"}
                    and previous["status"] == self.Status.POSTED
                    and self.status == self.Status.REVERSED
                    and LedgerTransaction.objects.filter(reversal_of_id=self.pk).exists()
                )
                if changed and not (allowed_reversal_link or allowed_reverse_status):
                    raise ValidationError("Posted ledger transactions are immutable. Use the reversal service for corrections.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Ledger transactions are immutable and cannot be deleted.")


class LedgerEntryQuerySet(models.QuerySet):
    def update(self, **kwargs):
        raise ValidationError("Ledger entries are immutable. Post a reversal instead of updating entries.")

    def delete(self):
        raise ValidationError("Ledger entries are immutable and cannot be deleted.")

    def bulk_update(self, objs, fields, batch_size=None):
        raise ValidationError("Ledger entries are immutable and cannot be bulk-updated.")

    def bulk_create(self, objs, **kwargs):
        raise ValidationError("Ledger entries must be created through the ledger posting service.")


class LedgerEntry(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    transaction = models.ForeignKey(LedgerTransaction, on_delete=models.PROTECT, related_name="entries")
    account = models.ForeignKey(LedgerAccount, on_delete=models.PROTECT, related_name="entries")
    campaign = models.ForeignKey(
        "campaigns.Campaign", on_delete=models.PROTECT, null=True, blank=True, related_name="ledger_entries"
    )
    debit = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    credit = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    objects = LedgerEntryQuerySet.as_manager()

    class Meta:
        db_table = "finance_ledger_entry"
        constraints = [
            models.CheckConstraint(condition=Q(debit__gte=0) & Q(credit__gte=0), name="fin_entry_nonnegative"),
            models.CheckConstraint(condition=(Q(debit__gt=0, credit=0) | Q(credit__gt=0, debit=0)), name="fin_entry_one_sided"),
        ]

    def save(self, *args, **kwargs):
        if self._state.adding and not _ledger_posting_allowed.get():
            raise ValidationError("Ledger entries must be created through the balanced posting service.")
        if not self._state.adding and LedgerEntry.objects.filter(pk=self.pk).exists():
            raise ValidationError("Ledger entries are immutable. Post a reversal instead of editing an entry.")
        super().save(*args, **kwargs)

    def delete(self, *args, **kwargs):
        raise ValidationError("Ledger entries are immutable and cannot be deleted.")


class RefundRecord(models.Model):
    """Internal refund workflow record. It does not call a payment provider."""
    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        PROCESSED = "processed", "Processed externally"
        FAILED = "failed", "External processing failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    donation = models.ForeignKey(DonationIntent, on_delete=models.PROTECT, related_name="refunds")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    reason = models.CharField(max_length=500)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.REQUESTED)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="refunds_requested")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="refunds_reviewed")
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="refunds_processed")
    external_reference = models.CharField(max_length=180, blank=True)
    review_note = models.CharField(max_length=500, blank=True)
    failure_reason = models.CharField(max_length=500, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    idempotency_key = models.CharField(max_length=128, unique=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "finance_refund_record"
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="fin_refund_amount_positive"),
            models.UniqueConstraint(
                fields=("external_reference",), condition=~Q(external_reference=""),
                name="fin_refund_ext_ref_uniq",
            ),
        ]


class PayoutRequest(models.Model):
    """Controlled request only; no bank transfer or provider payout is performed."""
    class Status(models.TextChoices):
        REQUESTED = "requested", "Requested"
        APPROVED = "approved", "Approved"
        REJECTED = "rejected", "Rejected"
        PAID_EXTERNALLY = "paid_externally", "Paid externally"
        FAILED = "failed", "External payment failed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey("campaigns.Campaign", on_delete=models.PROTECT, related_name="payout_requests")
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3, default="NPR")
    beneficiary_name = models.CharField(max_length=180)
    beneficiary_reference_last4 = models.CharField(max_length=4, blank=True)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.REQUESTED)
    requested_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="payouts_requested")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payouts_reviewed")
    processed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="payouts_processed")
    external_reference = models.CharField(max_length=180, blank=True)
    review_note = models.CharField(max_length=500, blank=True)
    failure_reason = models.CharField(max_length=500, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    processed_at = models.DateTimeField(null=True, blank=True)
    idempotency_key = models.CharField(max_length=128, unique=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "finance_payout_request"
        constraints = [
            models.CheckConstraint(condition=Q(amount__gt=0), name="fin_payout_amount_positive"),
            models.CheckConstraint(condition=Q(currency="NPR"), name="fin_payout_npr_only"),
            models.UniqueConstraint(
                fields=("external_reference",), condition=~Q(external_reference=""),
                name="fin_payout_ext_ref_uniq",
            ),
        ]


class SettlementReconciliation(models.Model):
    """A provider settlement file review. Importing a report never confirms a payment."""
    class Status(models.TextChoices):
        NEEDS_REVIEW = "needs_review", "Needs review"
        READY = "ready", "Ready for independent review"
        RECONCILED = "reconciled", "Reconciled"
        REJECTED = "rejected", "Rejected"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    provider = models.CharField(max_length=16, choices=(
        ("esewa", "eSewa"), ("khalti", "Khalti"), ("fonepay", "Fonepay"),
        ("connectips", "connectIPS"),
    ))
    source_file_name = models.CharField(max_length=180)
    source_sha256 = models.CharField(max_length=64)
    status = models.CharField(max_length=16, choices=Status.choices, default=Status.NEEDS_REVIEW)
    row_count = models.PositiveIntegerField(default=0)
    matched_count = models.PositiveIntegerField(default=0)
    exception_count = models.PositiveIntegerField(default=0)
    provider_total = models.DecimalField(max_digits=14, decimal_places=2, default=Decimal("0.00"))
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="settlement_imports_created")
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="settlement_imports_reviewed")
    review_note = models.CharField(max_length=500, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "finance_settlement_reconciliation"
        ordering = ("-created_at",)
        constraints = [
            models.UniqueConstraint(fields=("provider", "source_sha256"), name="uniq_settlement_report_hash"),
            models.CheckConstraint(condition=Q(provider_total__gte=0), name="fin_settlement_total_nonnegative"),
        ]


class SettlementReconciliationLine(models.Model):
    class MatchStatus(models.TextChoices):
        MATCHED = "matched", "Matched"
        UNKNOWN_ATTEMPT = "unknown_attempt", "No matching payment attempt"
        AMOUNT_MISMATCH = "amount_mismatch", "Amount mismatch"
        CURRENCY_MISMATCH = "currency_mismatch", "Currency mismatch"
        PROVIDER_REFERENCE_MISMATCH = "provider_reference_mismatch", "Provider reference mismatch"
        PAYMENT_NOT_CONFIRMED = "payment_not_confirmed", "Payment not confirmed in Capital Bridge"
        LEDGER_MISSING = "ledger_missing", "Confirmed payment has no ledger posting"
        DUPLICATE_REFERENCE = "duplicate_reference", "Duplicate merchant reference in report"
        UNSUPPORTED_STATUS = "unsupported_status", "Unsupported provider status"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reconciliation = models.ForeignKey(SettlementReconciliation, on_delete=models.CASCADE, related_name="lines")
    row_number = models.PositiveIntegerField()
    merchant_reference = models.CharField(max_length=80)
    provider_reference = models.CharField(max_length=180, blank=True)
    amount = models.DecimalField(max_digits=14, decimal_places=2)
    currency = models.CharField(max_length=3)
    provider_status = models.CharField(max_length=40)
    match_status = models.CharField(max_length=32, choices=MatchStatus.choices)
    payment_attempt_id = models.UUIDField(null=True, blank=True)
    note = models.CharField(max_length=240, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "finance_settlement_reconciliation_line"
        ordering = ("row_number",)
        constraints = [
            models.UniqueConstraint(fields=("reconciliation", "row_number"), name="uniq_settlement_row_number"),
            models.CheckConstraint(condition=Q(amount__gte=0), name="fin_settlement_line_amount_nonnegative"),
        ]
