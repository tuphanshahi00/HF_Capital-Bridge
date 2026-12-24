from rest_framework import serializers

from .models import RewardOrder, RewardOrderAddOn, RewardSurveyQuestion
from .services import decrypt_order_shipping, serialize_survey_questions


class RewardOrderAddOnSerializer(serializers.ModelSerializer):
    title = serializers.CharField(source="title_snapshot", read_only=True)

    class Meta:
        model = RewardOrderAddOn
        fields = ("id", "title", "unit_amount", "quantity")
        read_only_fields = fields


class BackerRewardOrderSerializer(serializers.ModelSerializer):
    campaign_id = serializers.UUIDField(read_only=True)
    campaign_title = serializers.CharField(source="campaign.title", read_only=True)
    reward_title = serializers.CharField(source="reward_title_snapshot", read_only=True)
    fulfilment_status = serializers.CharField(source="status", read_only=True)
    survey_questions = serializers.SerializerMethodField()
    survey_submitted_at = serializers.DateTimeField(read_only=True)
    shipping_address_submitted_at = serializers.DateTimeField(source="shipping_submitted_at", read_only=True)
    add_ons = RewardOrderAddOnSerializer(many=True, read_only=True)

    class Meta:
        model = RewardOrder
        fields = (
            "id", "order_reference", "campaign_id", "campaign_title", "reward_title", "amount", "currency",
            "quantity", "status", "fulfilment_status", "shipping_required", "shipping_address_submitted_at",
            "survey_questions", "survey_submitted_at", "carrier", "tracking_number", "add_ons", "created_at", "updated_at",
        )
        read_only_fields = fields

    def get_survey_questions(self, obj):
        return serialize_survey_questions(obj)


class CreatorRewardOrderSerializer(BackerRewardOrderSerializer):
    backer_name = serializers.SerializerMethodField()
    shipping_address = serializers.SerializerMethodField()
    is_anonymous = serializers.BooleanField(source="donation.is_anonymous", read_only=True)

    class Meta(BackerRewardOrderSerializer.Meta):
        fields = BackerRewardOrderSerializer.Meta.fields + ("backer_name", "shipping_address", "is_anonymous")
        read_only_fields = fields

    def get_backer_name(self, obj):
        if obj.donation.is_anonymous:
            return "Anonymous supporter"
        return obj.donation.donor_display_name or obj.supporter.display_name or "Supporter"

    def get_shipping_address(self, obj):
        return decrypt_order_shipping(obj)


class RewardSurveyQuestionSerializer(serializers.ModelSerializer):
    type = serializers.CharField(source="field_type", read_only=True)

    class Meta:
        model = RewardSurveyQuestion
        fields = ("id", "campaign_id", "reward_tier_id", "label", "type", "field_type", "options", "required", "is_active", "sort_order", "created_at")
        read_only_fields = ("id", "campaign_id", "created_by", "created_at")
