from rest_framework import serializers

from .models import CampaignComment, CampaignFollow, CampaignPoll, CampaignPollOption, Notification


class CampaignFollowSerializer(serializers.ModelSerializer):
    campaign_id = serializers.UUIDField(read_only=True)
    campaign_slug = serializers.CharField(source="campaign.slug", read_only=True)
    campaign_title = serializers.CharField(source="campaign.title", read_only=True)
    category = serializers.CharField(source="campaign.category", read_only=True)
    status = serializers.CharField(source="campaign.status", read_only=True)

    class Meta:
        model = CampaignFollow
        fields = ("id", "campaign_id", "campaign_slug", "campaign_title", "category", "status", "notifications_enabled", "created_at")
        read_only_fields = fields


class CampaignCommentSerializer(serializers.ModelSerializer):
    campaign_slug = serializers.CharField(source="campaign.slug", read_only=True)
    author_name = serializers.SerializerMethodField()
    parent_id = serializers.UUIDField(read_only=True, allow_null=True)
    can_report = serializers.SerializerMethodField()

    class Meta:
        model = CampaignComment
        fields = ("id", "campaign_slug", "author_name", "parent_id", "body", "status", "created_at", "updated_at", "edited_at", "can_report")
        read_only_fields = fields

    def get_author_name(self, obj):
        return obj.author.display_name or "Capital Bridge supporter"

    def get_can_report(self, obj):
        request = self.context.get("request")
        user = getattr(request, "user", None)
        return bool(
            user and user.is_authenticated
            and user.pk != obj.author_id
            and obj.status == CampaignComment.Status.PUBLISHED
        )


class CampaignPollOptionSerializer(serializers.ModelSerializer):
    votes = serializers.IntegerField(source="vote_count", read_only=True)

    class Meta:
        model = CampaignPollOption
        fields = ("id", "label", "sort_order", "votes")
        read_only_fields = fields


class CampaignPollSerializer(serializers.ModelSerializer):
    options = serializers.SerializerMethodField()
    total_votes = serializers.SerializerMethodField()
    user_vote_option_id = serializers.SerializerMethodField()

    class Meta:
        model = CampaignPoll
        fields = ("id", "campaign_id", "question", "description", "status", "closes_at", "created_at", "options", "total_votes", "user_vote_option_id")
        read_only_fields = fields

    def get_options(self, obj):
        cached = getattr(obj, "_prefetched_objects_cache", {}).get("options")
        if cached is None:
            from django.db.models import Count
            cached = obj.options.annotate(vote_count=Count("votes")).all()
        return CampaignPollOptionSerializer(cached, many=True).data

    def get_total_votes(self, obj):
        return obj.votes.count()

    def get_user_vote_option_id(self, obj):
        user = self.context.get("request").user if self.context.get("request") else None
        if not user or not user.is_authenticated:
            return None
        vote = obj.votes.filter(voter=user).only("option_id").first()
        return str(vote.option_id) if vote else None


class NotificationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Notification
        fields = ("id", "kind", "title", "message", "target_path", "read_at", "created_at")
        read_only_fields = fields
