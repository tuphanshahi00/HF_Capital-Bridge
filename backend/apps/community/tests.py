from datetime import timedelta
from decimal import Decimal

from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import StaffRoleAssignment, User
from apps.campaigns.models import Campaign
from .models import CampaignComment, CampaignCommentReport, CampaignFollow, CampaignPollVote, Notification


PASSWORD = "Bridge-Community-Test-Password-2026!"


def verified_user(email, display_name="Community user"):
    user = User.objects.create_user(email=email, password=PASSWORD, display_name=display_name)
    user.email_verified_at = timezone.now()
    user.save(update_fields=["email_verified_at"])
    return user


class CommunityWorkflowTests(APITestCase):
    def setUp(self):
        self.creator = verified_user("community-creator@example.test", "Campaign creator")
        self.supporter = verified_user("community-supporter@example.test", "Supporter")
        self.other_supporter = verified_user("community-other@example.test", "Other supporter")
        self.campaign = Campaign.objects.create(
            creator=self.creator,
            title="Community learning library",
            slug="community-learning-library",
            short_description="A library for a local community.",
            story="A detailed story about the community learning library.",
            category="education",
            beneficiary_name="Community learners",
            goal_amount=Decimal("250000.00"),
            currency="NPR",
            status=Campaign.Status.PUBLISHED,
        )

    def test_follow_can_resolve_slug_and_delete_by_slug(self):
        self.client.force_authenticate(user=self.supporter)
        response = self.client.post(
            "/api/v1/community/follows/",
            {"campaign_id": self.campaign.slug},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertTrue(CampaignFollow.objects.filter(campaign=self.campaign, user=self.supporter).exists())
        delete_response = self.client.delete(
            "/api/v1/community/follows/",
            {"campaign_id": self.campaign.slug},
            format="json",
        )
        self.assertEqual(delete_response.status_code, 204)
        self.assertFalse(CampaignFollow.objects.filter(campaign=self.campaign, user=self.supporter).exists())

    def test_creator_cannot_follow_own_campaign(self):
        self.client.force_authenticate(user=self.creator)
        response = self.client.post(
            "/api/v1/community/follows/",
            {"campaign_id": str(self.campaign.pk)},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(CampaignFollow.objects.count(), 0)

    def test_comment_and_single_level_reply_create_notifications(self):
        self.client.force_authenticate(user=self.supporter)
        created = self.client.post(
            f"/api/v1/community/campaigns/{self.campaign.slug}/comments/",
            {"body": "How will the books be selected?"},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        parent_id = created.data["id"]
        self.assertTrue(Notification.objects.filter(recipient=self.creator, kind=Notification.Kind.COMMENT).exists())

        self.client.force_authenticate(user=self.other_supporter)
        reply = self.client.post(
            f"/api/v1/community/campaigns/{self.campaign.slug}/comments/",
            {"body": "That is a useful question.", "parent_id": parent_id},
            format="json",
        )
        self.assertEqual(reply.status_code, 201)
        self.assertTrue(CampaignComment.objects.filter(parent_id=parent_id).exists())
        self.assertTrue(Notification.objects.filter(recipient=self.supporter, kind=Notification.Kind.REPLY).exists())

    def test_replies_cannot_be_nested_beyond_one_level(self):
        parent = CampaignComment.objects.create(campaign=self.campaign, author=self.supporter, body="First comment")
        reply = CampaignComment.objects.create(campaign=self.campaign, author=self.other_supporter, parent=parent, body="First reply")
        self.client.force_authenticate(user=self.creator)
        response = self.client.post(
            f"/api/v1/community/campaigns/{self.campaign.slug}/comments/",
            {"body": "Nested reply is not allowed.", "parent_id": str(reply.pk)},
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_comment_reports_are_unique_and_moderator_can_review(self):
        comment = CampaignComment.objects.create(campaign=self.campaign, author=self.supporter, body="Please review this statement.")
        self.client.force_authenticate(user=self.other_supporter)
        route = f"/api/v1/community/campaigns/{self.campaign.slug}/comments/{comment.pk}/report/"
        report_response = self.client.post(route, {"reason": "misleading information"}, format="json")
        self.assertEqual(report_response.status_code, 201)
        duplicate_response = self.client.post(route, {"reason": "duplicate report"}, format="json")
        self.assertEqual(duplicate_response.status_code, 200)
        self.assertEqual(CampaignCommentReport.objects.count(), 1)

        moderator = verified_user("community-moderator@example.test", "Moderator")
        StaffRoleAssignment.objects.create(
            user=moderator,
            role=StaffRoleAssignment.Role.MODERATOR,
            granted_by=moderator,
            reason="Community moderation test",
        )
        self.client.force_authenticate(user=moderator)
        queue = self.client.get("/api/v1/community/moderation/comment-reports/")
        self.assertEqual(queue.status_code, 200)
        review = self.client.patch(
            f"/api/v1/community/moderation/comment-reports/{report_response.data['id']}/",
            {"action": "hide", "review_note": "Hidden after review."},
            format="json",
        )
        self.assertEqual(review.status_code, 200)
        comment.refresh_from_db()
        self.assertEqual(comment.status, CampaignComment.Status.HIDDEN)

    def test_non_moderator_cannot_access_comment_report_queue(self):
        self.client.force_authenticate(user=self.supporter)
        response = self.client.get("/api/v1/community/moderation/comment-reports/")
        self.assertEqual(response.status_code, 403)

    def test_poll_create_vote_duplicate_and_campaign_binding(self):
        self.client.force_authenticate(user=self.creator)
        closes_at = (timezone.now() + timedelta(days=2)).isoformat()
        created = self.client.post(
            "/api/v1/community/polls/",
            {
                "campaign_slug": self.campaign.slug,
                "question": "Which learning resource is most useful?",
                "options": [{"label": "Books"}, {"label": "Computers"}],
                "closes_at": closes_at,
            },
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        poll_id = created.data["id"]
        option_id = created.data["options"][0]["id"]
        self.assertEqual([option["votes"] for option in created.data["options"]], [0, 0])

        self.client.force_authenticate(user=self.supporter)
        mismatch = self.client.post(
            "/api/v1/community/polls/vote/",
            {"poll_id": poll_id, "option_id": option_id, "campaign_id": "different-campaign"},
            format="json",
        )
        self.assertEqual(mismatch.status_code, 400)
        vote = self.client.post(
            "/api/v1/community/polls/vote/",
            {"poll_id": poll_id, "option_id": option_id, "campaign_slug": self.campaign.slug},
            format="json",
        )
        self.assertEqual(vote.status_code, 201)
        poll_detail = self.client.get(f"/api/v1/community/polls/?campaign_slug={self.campaign.slug}")
        self.assertEqual(poll_detail.status_code, 200)
        returned_poll = next(item for item in poll_detail.data["results"] if item["id"] == poll_id)
        self.assertEqual(returned_poll["total_votes"], 1)
        self.assertEqual(returned_poll["options"][0]["votes"], 1)
        duplicate = self.client.post(
            "/api/v1/community/polls/vote/",
            {"poll_id": poll_id, "option_id": option_id, "campaign_slug": self.campaign.slug},
            format="json",
        )
        self.assertEqual(duplicate.status_code, 400)
        self.assertEqual(CampaignPollVote.objects.filter(poll_id=poll_id, voter=self.supporter).count(), 1)

    def test_notification_access_is_scoped_to_recipient(self):
        notification = Notification.objects.create(
            recipient=self.supporter,
            kind=Notification.Kind.SYSTEM,
            title="Private notification",
            message="Only the recipient may read this.",
            dedupe_key="private-notification-test",
        )
        self.client.force_authenticate(user=self.other_supporter)
        response = self.client.patch(
            f"/api/v1/community/notifications/{notification.pk}/",
            {"read": True},
            format="json",
        )
        self.assertEqual(response.status_code, 404)
        notification.refresh_from_db()
        self.assertIsNone(notification.read_at)

    def test_follow_rejects_non_boolean_notification_preference_before_create(self):
        self.client.force_authenticate(user=self.supporter)
        response = self.client.post(
            "/api/v1/community/follows/",
            {"campaign_id": self.campaign.slug, "notifications_enabled": "false"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(CampaignFollow.objects.filter(campaign=self.campaign, user=self.supporter).exists())

    def test_follow_can_disable_notifications_when_created(self):
        self.client.force_authenticate(user=self.supporter)
        response = self.client.post(
            "/api/v1/community/follows/",
            {"campaign_id": self.campaign.slug, "notifications_enabled": False},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertFalse(CampaignFollow.objects.get(campaign=self.campaign, user=self.supporter).notifications_enabled)

    def test_expired_open_polls_are_not_returned_as_open(self):
        from .models import CampaignPoll
        poll = CampaignPoll.objects.create(
            campaign=self.campaign,
            question="Which resource should come first?",
            created_by=self.creator,
            closes_at=timezone.now() - timedelta(minutes=1),
        )
        self.client.force_authenticate(user=self.supporter)
        response = self.client.get(f"/api/v1/community/polls/?campaign_slug={self.campaign.slug}")
        self.assertEqual(response.status_code, 200)
        self.assertNotIn(str(poll.pk), [item["id"] for item in response.data["results"]])

    def test_poll_option_missing_label_is_rejected(self):
        self.client.force_authenticate(user=self.creator)
        response = self.client.post(
            "/api/v1/community/polls/",
            {
                "campaign_slug": self.campaign.slug,
                "question": "Which learning resource is most useful?",
                "options": [{"description": "No label"}, {"label": "Books"}],
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)

    def test_repeated_follow_without_preference_preserves_existing_notification_setting(self):
        self.client.force_authenticate(user=self.supporter)
        first = self.client.post(
            "/api/v1/community/follows/",
            {"campaign_id": self.campaign.slug, "notifications_enabled": False},
            format="json",
        )
        self.assertEqual(first.status_code, 201)
        second = self.client.post(
            "/api/v1/community/follows/",
            {"campaign_id": self.campaign.slug},
            format="json",
        )
        self.assertEqual(second.status_code, 200)
        self.assertFalse(CampaignFollow.objects.get(campaign=self.campaign, user=self.supporter).notifications_enabled)

    def test_notification_service_rejects_external_and_protocol_relative_targets(self):
        from .services import notify_user
        for target in ("https://example.com", "//evil.example", "\\evil.example"):
            with self.subTest(target=target):
                with self.assertRaises(ValueError):
                    notify_user(
                        recipient=self.supporter,
                        kind=Notification.Kind.SYSTEM,
                        title="Unsafe target",
                        message="This must not be stored.",
                        target_path=target,
                        dedupe_key=f"unsafe-target:{target}",
                    )



class DeviceTokenPushTests(APITestCase):
    def setUp(self):
        from django.utils import timezone
        self.user = User.objects.create_user(email="push@example.com", password="Str0ng-Pass-98765!", display_name="Pusher", email_verified_at=timezone.now())
        self.client.force_authenticate(self.user)

    def test_register_validates_and_upserts(self):
        url = "/api/v1/community/devices/"
        self.assertEqual(self.client.post(url, {"token": "bogus"}, format="json").status_code, 400)
        ok = {"token": "ExponentPushToken[abc123]", "platform": "android"}
        self.assertEqual(self.client.post(url, ok, format="json").status_code, 201)
        self.assertEqual(self.client.post(url, ok, format="json").status_code, 201)
        from apps.community.models import DeviceToken
        self.assertEqual(DeviceToken.objects.filter(user=self.user).count(), 1)
        self.assertEqual(self.client.delete(url + "?token=ExponentPushToken[abc123]").status_code, 204)
        self.assertEqual(DeviceToken.objects.count(), 0)

    def test_new_notification_triggers_push_and_never_raises(self):
        from unittest import mock
        from apps.community.models import DeviceToken, Notification
        from apps.community.services import notify_user
        DeviceToken.objects.create(user=self.user, token="ExponentPushToken[xyz]")
        with mock.patch("apps.community.push.send_push_async") as sp, self.captureOnCommitCallbacks(execute=True):
            _, created = notify_user(recipient=self.user, kind=Notification.Kind.NEW_FOLLOWER, title="T", message="M", dedupe_key="k1")
            notify_user(recipient=self.user, kind=Notification.Kind.NEW_FOLLOWER, title="T", message="M", dedupe_key="k1")
        self.assertTrue(created)
        self.assertEqual(sp.call_count, 1)
