import uuid

from django.conf import settings
from django.db import models
from django.utils import timezone


class CampaignFollow(models.Model):
    """Account-level follow relation; unlike bookmarks it syncs across devices."""
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey("campaigns.Campaign", on_delete=models.CASCADE, related_name="follows")
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="campaign_follows")
    notifications_enabled = models.BooleanField(default=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "community_campaign_follow"
        ordering = ("-created_at",)
        constraints = [models.UniqueConstraint(fields=("campaign", "user"), name="uniq_campaign_follow_user")]
        indexes = [models.Index(fields=("user", "created_at"), name="comm_follow_user_date_idx")]


class CampaignComment(models.Model):
    class Status(models.TextChoices):
        PUBLISHED = "published", "Published"
        HIDDEN = "hidden", "Hidden"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey("campaigns.Campaign", on_delete=models.CASCADE, related_name="comments")
    author = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_comments")
    parent = models.ForeignKey("self", on_delete=models.CASCADE, null=True, blank=True, related_name="replies")
    body = models.TextField(max_length=3000)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PUBLISHED)
    edited_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = "community_campaign_comment"
        ordering = ("created_at",)
        indexes = [
            models.Index(fields=("campaign", "status", "created_at"), name="comm_comment_campaign_idx"),
            models.Index(fields=("parent", "created_at"), name="comm_comment_parent_idx"),
        ]


class CampaignCommentReport(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        REVIEWED = "reviewed", "Reviewed"
        DISMISSED = "dismissed", "Dismissed"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    comment = models.ForeignKey(CampaignComment, on_delete=models.PROTECT, related_name="reports")
    reporter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_comment_reports")
    reason = models.CharField(max_length=80)
    details = models.CharField(max_length=1000, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    reviewed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, null=True, blank=True, related_name="campaign_comment_reports_reviewed")
    review_note = models.CharField(max_length=500, blank=True)
    reviewed_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "community_comment_report"
        ordering = ("-created_at",)
        constraints = [models.UniqueConstraint(fields=("comment", "reporter"), name="uniq_comment_reporter")]


class CampaignPoll(models.Model):
    class Status(models.TextChoices):
        OPEN = "open", "Open"
        CLOSED = "closed", "Closed"
        ARCHIVED = "archived", "Archived"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    campaign = models.ForeignKey("campaigns.Campaign", on_delete=models.CASCADE, related_name="polls")
    question = models.CharField(max_length=240)
    description = models.CharField(max_length=1000, blank=True)
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.OPEN)
    closes_at = models.DateTimeField(null=True, blank=True)
    created_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_polls_created")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "community_campaign_poll"
        ordering = ("-created_at",)
        indexes = [models.Index(fields=("campaign", "status", "created_at"), name="comm_poll_campaign_idx")]


class CampaignPollOption(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    poll = models.ForeignKey(CampaignPoll, on_delete=models.CASCADE, related_name="options")
    label = models.CharField(max_length=160)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "community_campaign_poll_option"
        ordering = ("sort_order", "created_at")
        constraints = [models.UniqueConstraint(fields=("poll", "label"), name="uniq_poll_option_label")]


class CampaignPollVote(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    poll = models.ForeignKey(CampaignPoll, on_delete=models.CASCADE, related_name="votes")
    option = models.ForeignKey(CampaignPollOption, on_delete=models.CASCADE, related_name="votes")
    voter = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="campaign_poll_votes")
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "community_campaign_poll_vote"
        constraints = [models.UniqueConstraint(fields=("poll", "voter"), name="uniq_poll_vote_voter")]
        indexes = [models.Index(fields=("poll", "option"), name="comm_poll_vote_count_idx")]


class Notification(models.Model):
    class Kind(models.TextChoices):
        CAMPAIGN_UPDATE = "campaign_update", "Campaign update"
        COMMENT = "comment", "Comment"
        REPLY = "reply", "Reply"
        NEW_FOLLOWER = "new_follower", "New follower"
        CONTRIBUTION = "contribution", "Contribution"
        REWARD_ORDER = "reward_order", "Reward order"
        FULFILMENT = "fulfilment", "Fulfilment update"
        SYSTEM = "system", "System"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    recipient = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="notifications")
    kind = models.CharField(max_length=24, choices=Kind.choices)
    title = models.CharField(max_length=180)
    message = models.CharField(max_length=500)
    target_path = models.CharField(max_length=500, blank=True)
    dedupe_key = models.CharField(max_length=180)
    read_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(default=timezone.now, editable=False)

    class Meta:
        db_table = "community_notification"
        ordering = ("-created_at",)
        constraints = [models.UniqueConstraint(fields=("recipient", "dedupe_key"), name="uniq_notification_recipient_dedupe")]
        indexes = [models.Index(fields=("recipient", "read_at", "created_at"), name="comm_notification_inbox_idx")]


class DeviceToken(models.Model):
    """An Expo push token registered by the mobile app for one signed-in user."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="device_tokens")
    token = models.CharField(max_length=200, unique=True)
    platform = models.CharField(max_length=16, default="android")
    created_at = models.DateTimeField(default=timezone.now)
    last_seen_at = models.DateTimeField(default=timezone.now)

    class Meta:
        ordering = ("-last_seen_at",)
