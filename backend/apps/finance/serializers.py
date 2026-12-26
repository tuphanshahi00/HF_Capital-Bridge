from rest_framework import serializers

from .models import DonationIntent, LedgerEntry, LedgerTransaction, PayoutRequest, RefundRecord, SettlementReconciliation, SettlementReconciliationLine


class DonationIntentSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source="campaign.title", read_only=True)
    campaign_id = serializers.UUIDField(read_only=True)
    amount_npr = serializers.DecimalField(source="amount", max_digits=14, decimal_places=2, read_only=True)
    verified = serializers.SerializerMethodField()
    refund_eligible = serializers.SerializerMethodField()
    refund_status = serializers.SerializerMethodField()
    transaction_reference = serializers.CharField(source="provider_reference", read_only=True)
    receipt_url = serializers.SerializerMethodField()

    class Meta:
        model = DonationIntent
        fields = (
            "id", "campaign_id", "campaign_title", "amount_npr", "amount", "currency", "status",
            "verified", "provider", "provider_reference", "transaction_reference", "is_anonymous",
            "created_at", "confirmed_at", "refund_eligible", "refund_status", "receipt_url",
        )
        read_only_fields = fields

    def get_verified(self, obj):
        return obj.status == DonationIntent.Status.SUCCEEDED and obj.confirmed_at is not None

    def get_refund_eligible(self, obj):
        return self.get_verified(obj) and bool(obj.supporter_id)

    def get_refund_status(self, obj):
        latest = max(obj.refunds.all(), key=lambda r: r.created_at, default=None)  # uses prefetch
        return latest.status if latest else ""

    def get_receipt_url(self, obj):
        if not self.get_verified(obj):
            return None
        from django.urls import reverse
        path = reverse("finance-contribution-receipt", kwargs={"donation_id": obj.pk})
        request = self.context.get("request")
        return request.build_absolute_uri(path) if request else path


class RefundRecordSerializer(serializers.ModelSerializer):
    contribution_id = serializers.UUIDField(source="donation_id", read_only=True)
    campaign_title = serializers.CharField(source="donation.campaign.title", read_only=True)
    requested_by_id = serializers.UUIDField(read_only=True)
    reviewed_by_id = serializers.UUIDField(read_only=True, allow_null=True)
    processed_by_id = serializers.UUIDField(read_only=True, allow_null=True)

    class Meta:
        model = RefundRecord
        fields = (
            "id", "contribution_id", "campaign_title", "amount", "reason", "status", "requested_by_id",
            "reviewed_by_id", "processed_by_id", "external_reference", "review_note", "failure_reason",
            "reviewed_at", "processed_at", "created_at",
        )
        read_only_fields = fields


class PayoutRequestSerializer(serializers.ModelSerializer):
    campaign_title = serializers.CharField(source="campaign.title", read_only=True)
    campaign_id = serializers.UUIDField(read_only=True)
    requested_by_id = serializers.UUIDField(read_only=True)
    reviewed_by_id = serializers.UUIDField(read_only=True, allow_null=True)
    processed_by_id = serializers.UUIDField(read_only=True, allow_null=True)

    class Meta:
        model = PayoutRequest
        fields = (
            "id", "campaign_id", "campaign_title", "amount", "currency", "beneficiary_name",
            "beneficiary_reference_last4", "status", "requested_by_id", "reviewed_by_id", "processed_by_id",
            "external_reference", "review_note", "failure_reason", "reviewed_at", "processed_at", "created_at",
        )
        read_only_fields = fields


class LedgerEntrySerializer(serializers.ModelSerializer):
    account_code = serializers.CharField(source="account.code", read_only=True)
    campaign_id = serializers.UUIDField(read_only=True, allow_null=True)
    campaign_title = serializers.CharField(source="campaign.title", read_only=True, allow_null=True)

    class Meta:
        model = LedgerEntry
        fields = ("id", "account_code", "campaign_id", "campaign_title", "debit", "credit", "created_at")
        read_only_fields = fields


class LedgerTransactionSerializer(serializers.ModelSerializer):
    entries = LedgerEntrySerializer(many=True, read_only=True)

    class Meta:
        model = LedgerTransaction
        fields = ("id", "reference_type", "reference_id", "description", "currency", "status", "created_at", "entries")
        read_only_fields = fields


class SettlementReconciliationLineSerializer(serializers.ModelSerializer):
    class Meta:
        model = SettlementReconciliationLine
        fields = (
            "id", "row_number", "merchant_reference", "provider_reference", "amount", "currency",
            "provider_status", "match_status", "payment_attempt_id", "note",
        )
        read_only_fields = fields


class SettlementReconciliationSerializer(serializers.ModelSerializer):
    lines = SettlementReconciliationLineSerializer(many=True, read_only=True)
    created_by_id = serializers.UUIDField(read_only=True)
    reviewed_by_id = serializers.UUIDField(read_only=True, allow_null=True)

    class Meta:
        model = SettlementReconciliation
        fields = (
            "id", "provider", "source_file_name", "status", "row_count", "matched_count", "exception_count",
            "provider_total", "created_by_id", "reviewed_by_id", "review_note", "reviewed_at", "created_at", "lines",
        )
        read_only_fields = fields
