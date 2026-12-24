from django.contrib import admin

from .models import RewardFulfilmentEvent, RewardOrder, RewardOrderAddOn, RewardSurveyQuestion


class ReadOnlyFulfilmentAdmin(admin.ModelAdmin):
    """Fulfilment changes must use scoped APIs; encrypted private fields stay hidden."""
    def has_add_permission(self, request):
        return False

    def has_change_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_staff)

    def has_delete_permission(self, request, obj=None):
        return False


class RewardOrderAddOnInline(admin.TabularInline):
    model = RewardOrderAddOn
    extra = 0
    can_delete = False
    readonly_fields = tuple(field.name for field in RewardOrderAddOn._meta.fields)

    def has_add_permission(self, request, obj=None):
        return False

    def has_change_permission(self, request, obj=None):
        return bool(request.user.is_active and request.user.is_staff)

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(RewardOrder)
class RewardOrderAdmin(ReadOnlyFulfilmentAdmin):
    list_display = ("order_reference", "campaign", "supporter", "reward_title_snapshot", "amount", "currency", "status", "created_at")
    list_filter = ("status", "shipping_required", "currency")
    search_fields = ("order_reference", "campaign__title", "supporter__email", "reward_title_snapshot")
    # Ciphertext payloads are deliberately omitted from admin forms and list displays.
    fields = (
        "id", "order_reference", "donation", "campaign", "supporter", "reward_tier",
        "reward_title_snapshot", "quantity", "amount", "currency", "status",
        "shipping_required", "shipping_submitted_at", "survey_submitted_at",
        "carrier", "tracking_number", "created_at", "updated_at",
    )
    readonly_fields = fields
    inlines = (RewardOrderAddOnInline,)


@admin.register(RewardSurveyQuestion)
class RewardSurveyQuestionAdmin(ReadOnlyFulfilmentAdmin):
    list_display = ("campaign", "reward_tier", "label", "field_type", "required", "is_active", "created_at")
    list_filter = ("field_type", "required", "is_active")
    search_fields = ("campaign__title", "label")
    readonly_fields = tuple(field.name for field in RewardSurveyQuestion._meta.fields)


@admin.register(RewardFulfilmentEvent)
class RewardFulfilmentEventAdmin(ReadOnlyFulfilmentAdmin):
    list_display = ("order", "actor", "from_status", "to_status", "carrier_snapshot", "created_at")
    list_filter = ("from_status", "to_status")
    search_fields = ("order__order_reference", "actor__email", "tracking_snapshot")
    readonly_fields = tuple(field.name for field in RewardFulfilmentEvent._meta.fields)
