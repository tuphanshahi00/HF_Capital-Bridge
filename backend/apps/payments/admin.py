from django.contrib import admin

from .models import PaymentAttempt, PaymentQuote, ProviderEvent


class ReadOnlyPaymentsAdmin(admin.ModelAdmin):
    def has_add_permission(self, request): return False
    def has_change_permission(self, request, obj=None): return bool(request.user.is_active and request.user.is_staff)
    def has_delete_permission(self, request, obj=None): return False


@admin.register(PaymentQuote)
class PaymentQuoteAdmin(ReadOnlyPaymentsAdmin):
    list_display = ("id", "campaign", "supporter", "total", "currency", "status", "expires_at", "created_at")
    list_filter = ("status", "currency")
    search_fields = ("id", "supporter__email", "campaign__title")
    readonly_fields = tuple(field.name for field in PaymentQuote._meta.fields)


@admin.register(PaymentAttempt)
class PaymentAttemptAdmin(ReadOnlyPaymentsAdmin):
    list_display = ("id", "donation", "provider", "status", "amount", "currency", "merchant_reference", "created_at")
    list_filter = ("provider", "status", "currency")
    search_fields = ("id", "merchant_reference", "provider_reference", "donation__id")
    readonly_fields = tuple(field.name for field in PaymentAttempt._meta.fields)


@admin.register(ProviderEvent)
class ProviderEventAdmin(ReadOnlyPaymentsAdmin):
    list_display = ("id", "provider", "event_id", "signature_valid", "processing_status", "received_at")
    list_filter = ("provider", "signature_valid", "processing_status")
    search_fields = ("event_id", "payload_sha256", "attempt__merchant_reference")
    readonly_fields = tuple(field.name for field in ProviderEvent._meta.fields)
