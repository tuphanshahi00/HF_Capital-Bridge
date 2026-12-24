from django.contrib import admin

from .models import (
    DonationIntent, DonationIntentAddOn, LedgerAccount, LedgerEntry, LedgerTransaction,
    PayoutRequest, RefundRecord, SettlementReconciliation, SettlementReconciliationLine,
)


class FinanceReadOnlyAdmin(admin.ModelAdmin):
    """Admin is for audit inspection; financial state changes go through scoped services."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_staff)

    def has_delete_permission(self, request, obj=None):
        return False


class DonationIntentAddOnInline(admin.TabularInline):
    model = DonationIntentAddOn
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in DonationIntentAddOn._meta.fields)
    def has_add_permission(self, request, obj=None):
        return False
    def has_change_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_staff)
    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(DonationIntent)
class DonationIntentAdmin(FinanceReadOnlyAdmin):
    list_display = ("id", "campaign", "amount", "currency", "status", "provider", "created_at")
    list_filter = ("status", "currency", "provider", "is_anonymous")
    search_fields = ("id", "provider_reference", "idempotency_key", "campaign__title")
    readonly_fields = tuple(field.name for field in DonationIntent._meta.fields)
    inlines = (DonationIntentAddOnInline,)


@admin.register(LedgerAccount)
class LedgerAccountAdmin(admin.ModelAdmin):
    list_display = ("code", "name", "kind", "currency", "is_active")
    search_fields = ("code", "name")
    readonly_fields = tuple(field.name for field in LedgerAccount._meta.fields)
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return bool(request.user.is_active and request.user.is_staff)
    def has_delete_permission(self, request, obj=None): return False


class LedgerEntryInline(admin.TabularInline):
    model = LedgerEntry
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in LedgerEntry._meta.fields)
    def has_add_permission(self, request, obj=None): return False
    def has_change_permission(self, request, obj=None): return bool(request.user.is_active and request.user.is_staff)
    def has_delete_permission(self, request, obj=None): return False


@admin.register(LedgerTransaction)
class LedgerTransactionAdmin(FinanceReadOnlyAdmin):
    list_display = ("id", "reference_type", "reference_id", "currency", "status", "created_at")
    search_fields = ("id", "reference_id", "idempotency_key")
    readonly_fields = tuple(field.name for field in LedgerTransaction._meta.fields)
    inlines = (LedgerEntryInline,)


@admin.register(RefundRecord)
class RefundRecordAdmin(FinanceReadOnlyAdmin):
    list_display = ("id", "donation", "amount", "status", "requested_by", "reviewed_by", "processed_by", "created_at")
    list_filter = ("status",)
    search_fields = ("id", "donation__id", "external_reference")
    readonly_fields = tuple(field.name for field in RefundRecord._meta.fields)


@admin.register(PayoutRequest)
class PayoutRequestAdmin(FinanceReadOnlyAdmin):
    list_display = ("id", "campaign", "amount", "currency", "status", "requested_by", "reviewed_by", "processed_by", "created_at")
    list_filter = ("status", "currency")
    search_fields = ("id", "campaign__title", "external_reference")
    readonly_fields = tuple(field.name for field in PayoutRequest._meta.fields)


class ReconciliationLineInline(admin.TabularInline):
    model = SettlementReconciliationLine
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in SettlementReconciliationLine._meta.fields)
    def has_add_permission(self, request, obj=None): return False
    def has_change_permission(self, request, obj=None): return bool(request.user.is_active and request.user.is_staff)
    def has_delete_permission(self, request, obj=None): return False


@admin.register(SettlementReconciliation)
class SettlementReconciliationAdmin(FinanceReadOnlyAdmin):
    list_display = ("id", "provider", "status", "row_count", "matched_count", "exception_count", "created_by", "reviewed_by", "created_at")
    list_filter = ("provider", "status")
    search_fields = ("id", "source_file_name", "source_sha256")
    readonly_fields = tuple(field.name for field in SettlementReconciliation._meta.fields)
    inlines = (ReconciliationLineInline,)
