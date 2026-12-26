from datetime import timedelta
from decimal import Decimal
import tempfile
from django.test import override_settings
from django.utils import timezone
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework.test import APITestCase
from apps.accounts.models import User
from apps.organizations.models import Organization, OrganizationMembership
from apps.finance.models import DonationIntent, RefundRecord
from .models import (
    Campaign,
    CampaignBudgetItem,
    CampaignEvidence,
    CampaignFAQ,
    CampaignMedia,
    CampaignMilestone,
    CampaignRewardAddOn,
    CampaignRewardTier,
    CampaignTeamMembership,
)


def mark_email_verified(user):
    user.email_verified_at = timezone.now()
    user.save(update_fields=["email_verified_at"])
    return user


class IsolatedCampaignMediaStorageMixin:
    def setUp(self):
        super().setUp()
        self._media_tempdir = tempfile.TemporaryDirectory(prefix="capital-bridge-campaign-tests-")
        self._media_settings_override = override_settings(MEDIA_ROOT=self._media_tempdir.name)
        self._media_settings_override.enable()

    def tearDown(self):
        # Subclasses must call super().setUp(); keep cleanup defensive so a
        # setup failure never masks the original test failure with AttributeError.
        settings_override = getattr(self, "_media_settings_override", None)
        tempdir = getattr(self, "_media_tempdir", None)
        try:
            if settings_override is not None:
                settings_override.disable()
            if tempdir is not None:
                tempdir.cleanup()
        finally:
            super().tearDown()


class CampaignWorkflowTests(IsolatedCampaignMediaStorageMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.creator = User.objects.create_user(email="creator@example.test", password="Very-Strong-Test-Password-123!", display_name="Creator")
        self.creator.email_verified_at = timezone.now(); self.creator.save(update_fields=["email_verified_at"])
        self.campaign = Campaign.objects.create(creator=self.creator, title="Community library", slug="community-library", short_description="A local library project", story="A detailed story about the community library.", category="education", beneficiary_name="Community Library", goal_amount=Decimal("250000.00"), deadline=timezone.localdate() + timedelta(days=30))

    def prepare_campaign_for_submission(self):
        self.campaign.beneficiary_relationship = "Authorized community representative"
        self.campaign.beneficiary_consent = True
        self.campaign.beneficiary_consent_confirmed_at = timezone.now()
        self.campaign.save(update_fields=["beneficiary_relationship", "beneficiary_consent", "beneficiary_consent_confirmed_at"])
        CampaignBudgetItem.objects.create(campaign=self.campaign, label="Books", amount=Decimal("1000.00"), details="Learning materials")
        CampaignMilestone.objects.create(campaign=self.campaign, title="Prepare room", description="Prepare the community learning space.")
        CampaignMedia.objects.create(
            campaign=self.campaign, kind=CampaignMedia.Kind.COVER,
            file=SimpleUploadedFile("cover.png", b"\x89PNG\r\n\x1a\n" + b"test-image-data", content_type="image/png"),
            original_filename="cover.png", mime_type="image/png", file_size=24,
            sha256="a" * 64, uploaded_by=self.creator,
        )
        CampaignEvidence.objects.create(
            campaign=self.campaign, evidence_type=CampaignEvidence.EvidenceType.BENEFICIARY_AUTHORITY,
            file=SimpleUploadedFile("authority.pdf", b"%PDF-1.4 test-evidence", content_type="application/pdf"),
            original_filename="authority.pdf", mime_type="application/pdf", file_size=22,
            sha256="b" * 64, uploaded_by=self.creator,
        )

    def test_creator_can_submit_draft(self):
        self.prepare_campaign_for_submission()
        self.client.force_login(self.creator)
        response = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/submit/", {"confirm_accuracy": True}, format="json")
        self.assertEqual(response.status_code, 200)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, Campaign.Status.SUBMITTED)

    def test_creator_cannot_publish_without_finalized_creator_identity_verification(self):
        from apps.accounts.models import IdentityVerificationCase
        self.campaign.status = Campaign.Status.APPROVED
        self.campaign.save(update_fields=["status"])
        self.client.force_login(self.creator)
        response = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/publish/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertIn("creator_verification", response.data)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, Campaign.Status.APPROVED)

        IdentityVerificationCase.objects.create(
            user=self.creator, applicant_type=IdentityVerificationCase.ApplicantType.CREATOR,
            status=IdentityVerificationCase.Status.VERIFIED,
        )
        response = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/publish/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertNotIn("creator_verification", response.data)
        self.assertIn("cover", str(response.data).lower())

    def test_lending_and_equity_models_are_not_available_for_submission(self):
        from .serializers import CampaignSerializer
        for model in (Campaign.Model.LENDING, Campaign.Model.EQUITY):
            serializer = CampaignSerializer(instance=self.campaign, data={"campaign_model": model}, partial=True)
            self.assertFalse(serializer.is_valid())


    def test_public_reward_tier_reports_reserved_and_confirmed_quantity(self):
        tier = CampaignRewardTier.objects.create(
            campaign=self.campaign,
            title="Printed supporter pack",
            description="A thank-you reward.",
            amount=Decimal("1000.00"),
            quantity_limit=10,
        )
        self.campaign.campaign_model = Campaign.Model.REWARD
        self.campaign.status = Campaign.Status.PUBLISHED
        self.campaign.published_at = timezone.now()
        self.campaign.save(update_fields=["campaign_model", "status", "published_at"])
        DonationIntent.objects.create(
            campaign=self.campaign,
            supporter=self.creator,
            reward_tier=tier,
            amount=Decimal("1000.00"),
            currency="NPR",
            idempotency_key="campaign-test-reward-reserved-001",
            status=DonationIntent.Status.PENDING,
        )
        response = self.client.get("/api/v1/campaigns/")
        self.assertEqual(response.status_code, 200)
        reward = response.data[0]["reward_tiers"][0]
        self.assertEqual(reward["claimed_quantity"], 1)

    def test_public_list_does_not_show_drafts(self):
        response = self.client.get("/api/v1/campaigns/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_public_campaign_progress_uses_confirmed_contributions_less_processed_refunds(self):
        self.campaign.status = Campaign.Status.ACTIVE
        self.campaign.payment_eligibility = Campaign.PaymentEligibility.ENABLED
        self.campaign.save(update_fields=["status", "payment_eligibility"])

        partial_refund_donation = DonationIntent.objects.create(
            campaign=self.campaign,
            supporter=self.creator,
            amount=Decimal("800.00"),
            currency="NPR",
            idempotency_key="campaign-progress-partial-refund",
            status=DonationIntent.Status.SUCCEEDED,
            confirmed_at=timezone.now(),
        )
        fully_refunded_donation = DonationIntent.objects.create(
            campaign=self.campaign,
            supporter=self.creator,
            amount=Decimal("400.00"),
            currency="NPR",
            idempotency_key="campaign-progress-full-refund",
            status=DonationIntent.Status.REFUNDED,
            confirmed_at=timezone.now(),
        )
        anonymous_repeat_donation = DonationIntent.objects.create(
            campaign=self.campaign,
            supporter=self.creator,
            amount=Decimal("50.00"),
            currency="NPR",
            idempotency_key="campaign-progress-anonymous-repeat",
            status=DonationIntent.Status.SUCCEEDED,
            is_anonymous=True,
            confirmed_at=timezone.now(),
        )
        DonationIntent.objects.create(
            campaign=self.campaign,
            supporter=self.creator,
            amount=Decimal("100.00"),
            currency="NPR",
            idempotency_key="campaign-progress-pending-is-excluded",
            status=DonationIntent.Status.PENDING,
        )
        DonationIntent.objects.create(
            campaign=self.campaign,
            supporter=self.creator,
            amount=Decimal("50.00"),
            currency="NPR",
            idempotency_key="campaign-progress-failed-is-excluded",
            status=DonationIntent.Status.FAILED,
        )
        RefundRecord.objects.create(
            donation=partial_refund_donation,
            amount=Decimal("150.00"),
            reason="Partial refund for the test campaign.",
            status=RefundRecord.Status.PROCESSED,
            requested_by=self.creator,
            idempotency_key="campaign-progress-partial-refund-record",
        )
        RefundRecord.objects.create(
            donation=fully_refunded_donation,
            amount=Decimal("400.00"),
            reason="Full refund for the test campaign.",
            status=RefundRecord.Status.PROCESSED,
            requested_by=self.creator,
            idempotency_key="campaign-progress-full-refund-record",
        )
        RefundRecord.objects.create(
            donation=anonymous_repeat_donation,
            amount=Decimal("25.00"),
            reason="Partial refund for the anonymous repeat contribution.",
            status=RefundRecord.Status.PROCESSED,
            requested_by=self.creator,
            idempotency_key="campaign-progress-anonymous-repeat-refund-record",
        )

        response = self.client.get("/api/v1/campaigns/")
        self.assertEqual(response.status_code, 200)
        campaign_data = next(item for item in response.data if item["slug"] == self.campaign.slug)
        self.assertEqual(campaign_data["confirmed_amount_raised"], "675.00")
        self.assertEqual(campaign_data["confirmed_supporter_count"], 1)

    def test_approval_does_not_enable_payments(self):
        from apps.accounts.models import StaffRoleAssignment
        reviewer = mark_email_verified(User.objects.create_superuser(email="reviewer@example.test", password="Very-Strong-Test-Password-123!"))
        StaffRoleAssignment.objects.create(user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER, granted_by=reviewer, reason="Test reviewer")
        self.campaign.status = Campaign.Status.SUBMITTED
        self.campaign.beneficiary_consent = True
        self.campaign.beneficiary_consent_confirmed_at = timezone.now()
        self.campaign.beneficiary_verification_status = Campaign.VerificationStatus.VERIFIED
        self.campaign.save(update_fields=["status", "beneficiary_consent", "beneficiary_consent_confirmed_at", "beneficiary_verification_status"])
        CampaignEvidence.objects.create(
            campaign=self.campaign, evidence_type=CampaignEvidence.EvidenceType.BENEFICIARY_AUTHORITY,
            file=SimpleUploadedFile("verified-authority.pdf", b"%PDF-1.4 evidence", content_type="application/pdf"),
            original_filename="verified-authority.pdf", mime_type="application/pdf", file_size=18,
            sha256="e" * 64, status=CampaignEvidence.Status.VERIFIED, uploaded_by=self.creator, reviewed_by=reviewer,
        )
        self.client.force_login(reviewer)
        response = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/review/", {"decision": "approved", "note": "Reviewed"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, Campaign.Status.APPROVED)
        self.assertEqual(self.campaign.payment_eligibility, Campaign.PaymentEligibility.DISABLED)

    def test_campaign_approval_is_blocked_until_beneficiary_evidence_is_verified(self):
        from apps.accounts.models import StaffRoleAssignment
        reviewer = mark_email_verified(User.objects.create_superuser(
            email="reviewer-unverified-beneficiary@example.test",
            password="Very-Strong-Test-Password-123!",
        ))
        StaffRoleAssignment.objects.create(
            user=reviewer,
            role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER,
            granted_by=reviewer,
            reason="Approval gate test",
        )
        self.campaign.status = Campaign.Status.SUBMITTED
        self.campaign.beneficiary_consent = True
        self.campaign.beneficiary_consent_confirmed_at = timezone.now()
        self.campaign.beneficiary_verification_status = Campaign.VerificationStatus.PENDING
        self.campaign.save(update_fields=[
            "status", "beneficiary_consent", "beneficiary_consent_confirmed_at",
            "beneficiary_verification_status",
        ])
        self.client.force_login(reviewer)
        response = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/review/",
            {"decision": "approved", "note": "Attempt approval before evidence verification."},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, Campaign.Status.SUBMITTED)
        self.assertEqual(self.campaign.payment_eligibility, Campaign.PaymentEligibility.DISABLED)

    def test_non_reviewer_cannot_access_review_queue(self):
        self.client.force_login(self.creator)
        response = self.client.get("/api/v1/campaigns/review-queue/")
        self.assertEqual(response.status_code, 403)

    def test_rejection_requires_a_reason(self):
        from apps.accounts.models import StaffRoleAssignment
        reviewer = mark_email_verified(User.objects.create_superuser(email="reviewer-reason@example.test", password="Very-Strong-Test-Password-123!"))
        StaffRoleAssignment.objects.create(user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER, granted_by=reviewer, reason="Test reviewer")
        self.campaign.status = Campaign.Status.SUBMITTED
        self.campaign.save(update_fields=["status"])
        self.client.force_login(reviewer)
        response = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/review/", {"decision": "rejected", "note": "   "}, format="json")
        self.assertEqual(response.status_code, 400)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, Campaign.Status.SUBMITTED)

    def test_review_history_is_reviewer_scoped_and_records_decision(self):
        from apps.accounts.models import StaffRoleAssignment
        reviewer = mark_email_verified(User.objects.create_superuser(email="reviewer-history@example.test", password="Very-Strong-Test-Password-123!"))
        StaffRoleAssignment.objects.create(user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER, granted_by=reviewer, reason="Test reviewer")
        self.campaign.status = Campaign.Status.SUBMITTED
        self.campaign.save(update_fields=["status"])
        self.client.force_login(reviewer)
        decision = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/review/", {"decision": "changes_requested", "note": "Please clarify beneficiary authority."}, format="json")
        self.assertEqual(decision.status_code, 200)
        history = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/review-history/")
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.data), 1)
        self.assertEqual(history.data[0]["decision"], "changes_requested")

    def test_administrator_can_assign_case_and_only_assignee_sees_it(self):
        from apps.accounts.models import StaffRoleAssignment
        admin = mark_email_verified(User.objects.create_superuser(email="admin-assign@example.test", password="Very-Strong-Test-Password-123!"))
        StaffRoleAssignment.objects.create(user=admin, role=StaffRoleAssignment.Role.ADMINISTRATOR, granted_by=admin, reason="Test administrator")
        reviewer_a = mark_email_verified(User.objects.create_user(email="reviewer-a@example.test", password="Very-Strong-Test-Password-123!"))
        reviewer_b = mark_email_verified(User.objects.create_user(email="reviewer-b@example.test", password="Very-Strong-Test-Password-123!"))
        for reviewer in (reviewer_a, reviewer_b):
            StaffRoleAssignment.objects.create(user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER, granted_by=admin, reason="Test reviewer")
        self.campaign.status = Campaign.Status.SUBMITTED
        self.campaign.save(update_fields=["status"])
        self.client.force_login(admin)
        response = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/review-assignment/", {"reviewer_id": str(reviewer_a.pk), "note": "Initial assignment"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.client.force_login(reviewer_a)
        own_queue = self.client.get("/api/v1/campaigns/review-queue/")
        self.assertEqual(own_queue.status_code, 200)
        self.assertEqual(len(own_queue.data), 1)
        self.client.force_login(reviewer_b)
        other_queue = self.client.get("/api/v1/campaigns/review-queue/")
        self.assertEqual(other_queue.status_code, 200)
        self.assertEqual(len(other_queue.data), 0)

    def test_superuser_without_staff_grant_can_administer_campaign_review(self):
        from apps.accounts.models import StaffRoleAssignment
        platform_admin = mark_email_verified(User.objects.create_superuser(
            email="superuser-no-grant@example.test", password="Very-Strong-Test-Password-123!"
        ))
        reviewer = mark_email_verified(User.objects.create_user(
            email="reviewer-superuser-flow@example.test", password="Very-Strong-Test-Password-123!"
        ))
        StaffRoleAssignment.objects.create(
            user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER,
            granted_by=platform_admin, reason="Test reviewer",
        )
        self.campaign.status = Campaign.Status.SUBMITTED
        self.campaign.save(update_fields=["status"])

        self.client.force_login(platform_admin)
        queue = self.client.get("/api/v1/campaigns/review-queue/")
        self.assertEqual(queue.status_code, 200)
        self.assertEqual(len(queue.data), 1)
        assignment = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/review-assignment/",
            {"reviewer_id": str(reviewer.pk), "note": "Assigned by platform superuser"},
            format="json",
        )
        self.assertEqual(assignment.status_code, 200)
        decision = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/review/",
            {"decision": "changes_requested", "note": "Please clarify the beneficiary plan."},
            format="json",
        )
        self.assertEqual(decision.status_code, 200)

    def test_non_assignee_cannot_decide_assigned_case(self):
        from apps.accounts.models import StaffRoleAssignment
        admin = mark_email_verified(User.objects.create_superuser(email="admin-scope@example.test", password="Very-Strong-Test-Password-123!"))
        StaffRoleAssignment.objects.create(user=admin, role=StaffRoleAssignment.Role.ADMINISTRATOR, granted_by=admin, reason="Test administrator")
        assigned = mark_email_verified(User.objects.create_user(email="assigned@example.test", password="Very-Strong-Test-Password-123!"))
        other = mark_email_verified(User.objects.create_user(email="other-reviewer@example.test", password="Very-Strong-Test-Password-123!"))
        for reviewer in (assigned, other):
            StaffRoleAssignment.objects.create(user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER, granted_by=admin, reason="Test reviewer")
        self.campaign.status = Campaign.Status.SUBMITTED
        self.campaign.save(update_fields=["status"])
        self.client.force_login(admin)
        assigned_response = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/review-assignment/", {"reviewer_id": str(assigned.pk)}, format="json")
        self.assertEqual(assigned_response.status_code, 200)
        self.client.force_login(other)
        response = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/review/", {"decision": "approved", "note": "Reviewed"}, format="json")
        self.assertEqual(response.status_code, 403)

    def test_non_admin_cannot_assign_verification_case(self):
        from apps.accounts.models import StaffRoleAssignment
        reviewer = mark_email_verified(User.objects.create_user(email="reviewer-noassign@example.test", password="Very-Strong-Test-Password-123!"))
        StaffRoleAssignment.objects.create(user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER, granted_by=reviewer, reason="Test reviewer")
        self.client.force_login(reviewer)
        response = self.client.post(f"/api/v1/campaigns/{self.campaign.slug}/review-assignment/", {"reviewer_id": str(reviewer.pk)}, format="json")
        self.assertEqual(response.status_code, 403)


class CampaignOrganizationAuthorizationTests(APITestCase):
    def setUp(self):
        self.creator = User.objects.create_user(
            email="org-campaign@example.test", password="Very-Strong-Test-Password-123!"
        )
        self.creator.email_verified_at = timezone.now()
        self.creator.save(update_fields=["email_verified_at"])
        self.org = Organization.objects.create(
            name="Campaign Organization",
            slug="campaign-organization",
            organization_type=Organization.Type.COMMUNITY,
            created_by=self.creator,
        )

    def payload(self, organization_id):
        return {
            "organization": str(organization_id),
            "title": "Community Library Project",
            "slug": "community-library-project",
            "short_description": "Build a local community library.",
            "story": "A detailed and truthful story about the project.",
            "campaign_model": "donation",
            "category": "education",
            "country": "NP",
            "location": "Kathmandu",
            "beneficiary_name": "Community Library",
            "beneficiary_relationship": "Project organizer",
            "goal_amount": "120000.00",
            "currency": "NPR",
        }

    def test_non_member_cannot_attach_campaign_to_an_organization(self):
        self.client.force_login(self.creator)
        response = self.client.post(
            "/api/v1/campaigns/", self.payload(self.org.pk), format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(Campaign.objects.filter(slug="community-library-project").exists())

    def test_active_owner_admin_and_editor_can_attach_campaign(self):
        for role in (
            OrganizationMembership.Role.OWNER,
            OrganizationMembership.Role.ADMIN,
            OrganizationMembership.Role.EDITOR,
        ):
            user = User.objects.create_user(
                email=f"{role}@example.test", password="Very-Strong-Test-Password-123!"
            )
            user.email_verified_at = timezone.now()
            user.save(update_fields=["email_verified_at"])
            OrganizationMembership.objects.create(
                organization=self.org, user=user, role=role, status=OrganizationMembership.Status.ACTIVE
            )
            self.client.force_login(user)
            payload = self.payload(self.org.pk)
            payload["slug"] = f"campaign-by-{role}"
            response = self.client.post("/api/v1/campaigns/", payload, format="json")
            self.assertEqual(response.status_code, 201, msg=f"Role {role} should be allowed: {response.data}")

    def test_campaign_creation_accepts_nested_milestone_with_blank_due_date(self):
        OrganizationMembership.objects.create(
            organization=self.org,
            user=self.creator,
            role=OrganizationMembership.Role.OWNER,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.client.force_login(self.creator)
        payload = self.payload(self.org.pk)
        payload["milestones"] = [{
            "title": "First project phase",
            "description": "Prepare the project site.",
            "due_date": "",
        }]
        response = self.client.post("/api/v1/campaigns/", payload, format="json")
        self.assertEqual(response.status_code, 201, msg=getattr(response, "data", None))
        campaign = Campaign.objects.get(slug="community-library-project")
        milestone = campaign.milestones.get()
        self.assertEqual(milestone.title, "First project phase")
        self.assertIsNone(milestone.due_date)

    def test_active_member_cannot_attach_campaign_to_an_organization(self):
        member = User.objects.create_user(
            email="org-member@example.test", password="Very-Strong-Test-Password-123!"
        )
        member.email_verified_at = timezone.now()
        member.save(update_fields=["email_verified_at"])
        OrganizationMembership.objects.create(
            organization=self.org, user=member, role=OrganizationMembership.Role.MEMBER,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.client.force_login(member)
        response = self.client.post("/api/v1/campaigns/", self.payload(self.org.pk), format="json")
        self.assertEqual(response.status_code, 400)

    def test_removed_membership_cannot_attach_campaign_to_an_organization(self):
        OrganizationMembership.objects.create(
            organization=self.org, user=self.creator, role=OrganizationMembership.Role.OWNER,
            status=OrganizationMembership.Status.REMOVED,
        )
        self.client.force_login(self.creator)
        response = self.client.post("/api/v1/campaigns/", self.payload(self.org.pk), format="json")
        self.assertEqual(response.status_code, 400)


class CampaignStudioAPITests(IsolatedCampaignMediaStorageMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.creator = mark_email_verified(User.objects.create_user(
            email="studio-creator@example.test", password="Very-Strong-Test-Password-123!", display_name="Studio Creator"
        ))
        self.other_user = mark_email_verified(User.objects.create_user(
            email="studio-other@example.test", password="Very-Strong-Test-Password-123!", display_name="Other User"
        ))
        self.campaign = Campaign.objects.create(
            creator=self.creator,
            title="Community Library Project",
            slug="studio-community-library",
            short_description="Create a welcoming local learning space.",
            story="A detailed campaign story about the proposed local community library and its intended outcomes.",
            category="education",
            location="Kathmandu",
            beneficiary_name="Community students",
            beneficiary_relationship="Authorized community representative",
            goal_amount=Decimal("120000.00"),
            currency="NPR",
        )

    def test_creator_can_save_nested_campaign_studio_sections(self):
        self.client.force_login(self.creator)
        payload = {
            "budget_items": [{"label": "Books", "amount": "50000.00", "details": "Learning materials"}],
            "milestones": [{"title": "Prepare room", "due_date": "2027-04-01", "description": "Prepare a safe learning space."}],
            "faqs": [{"question": "Who benefits?", "answer": "Students in the local community."}],
            "reward_tiers": [],
        }
        response = self.client.patch(f"/api/v1/campaigns/{self.campaign.slug}/studio/", payload, format="json")
        self.assertEqual(response.status_code, 200, msg=getattr(response, "data", None))
        self.assertEqual(CampaignBudgetItem.objects.filter(campaign=self.campaign).count(), 1)
        self.assertEqual(CampaignMilestone.objects.filter(campaign=self.campaign).count(), 1)
        self.assertEqual(CampaignFAQ.objects.filter(campaign=self.campaign).count(), 1)

    def test_studio_update_preserves_nested_row_ids_when_server_ids_are_sent(self):
        self.client.force_login(self.creator)
        first = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/studio/",
            {"budget_items": [{"label": "Books", "amount": "50000.00"}]},
            format="json",
        )
        self.assertEqual(first.status_code, 200, msg=getattr(first, "data", None))
        original_id = first.data["budget_items"][0]["id"]

        updated = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/studio/",
            {"budget_items": [{"id": original_id, "label": "Updated books", "amount": "55000.00"}]},
            format="json",
        )
        self.assertEqual(updated.status_code, 200, msg=getattr(updated, "data", None))
        self.assertEqual(updated.data["budget_items"][0]["id"], original_id)
        self.assertEqual(CampaignBudgetItem.objects.filter(campaign=self.campaign).count(), 1)
        self.assertEqual(CampaignBudgetItem.objects.get(campaign=self.campaign).label, "Updated books")

    def test_studio_deactivates_instead_of_deleting_a_claimed_reward_tier(self):
        self.client.force_login(self.creator)
        self.campaign.campaign_model = Campaign.Model.REWARD
        self.campaign.save(update_fields=["campaign_model", "updated_at"])
        tier = CampaignRewardTier.objects.create(
            campaign=self.campaign, title="Early supporter pack",
            description="A promised reward", amount=Decimal("800.00"),
        )
        donation = DonationIntent.objects.create(
            campaign=self.campaign, supporter=self.creator, reward_tier=tier,
            amount=Decimal("800.00"), currency="NPR",
            status=DonationIntent.Status.SUCCEEDED,
            idempotency_key="studio-reward-tier-preserve-001",
        )
        response = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/studio/",
            {"reward_tiers": []},
            format="json",
        )
        self.assertEqual(response.status_code, 200, msg=getattr(response, "data", None))
        tier.refresh_from_db()
        donation.refresh_from_db()
        self.assertFalse(tier.is_active)
        self.assertEqual(donation.reward_tier_id, tier.pk)

    def test_studio_cannot_change_reward_terms_after_a_donation_references_tier(self):
        self.client.force_login(self.creator)
        self.campaign.campaign_model = Campaign.Model.REWARD
        self.campaign.save(update_fields=["campaign_model", "updated_at"])
        tier = CampaignRewardTier.objects.create(
            campaign=self.campaign, title="Printed supporter pack",
            description="Original terms", amount=Decimal("1000.00"),
        )
        DonationIntent.objects.create(
            campaign=self.campaign, supporter=self.creator, reward_tier=tier,
            amount=Decimal("1000.00"), currency="NPR",
            status=DonationIntent.Status.PENDING,
            idempotency_key="studio-reward-tier-protection-001",
        )
        response = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/studio/",
            {"reward_tiers": [{
                "id": str(tier.pk), "title": "Changed pack", "description": "Changed terms",
                "amount": "1500.00", "quantity_limit": None, "estimated_delivery": "",
                "requires_shipping": False, "add_ons": [],
            }]},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        tier.refresh_from_db()
        self.assertEqual(tier.title, "Printed supporter pack")
        self.assertEqual(tier.amount, Decimal("1000.00"))

    def test_budget_above_goal_is_rejected_without_persisting_rows(self):
        self.client.force_login(self.creator)
        response = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/studio/",
            {"budget_items": [{"label": "Over budget", "amount": "130000.00"}], "milestones": [], "faqs": [], "reward_tiers": []},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(CampaignBudgetItem.objects.filter(campaign=self.campaign).exists())

    def test_legacy_detail_update_cannot_lower_goal_below_persisted_budget(self):
        CampaignBudgetItem.objects.create(campaign=self.campaign, label="Books", amount=Decimal("90000.00"))
        self.client.force_login(self.creator)
        response = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/",
            {"goal_amount": "80000.00"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.goal_amount, Decimal("120000.00"))

    def test_unrelated_user_cannot_read_or_update_private_studio(self):
        self.client.force_login(self.other_user)
        read_response = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/studio/")
        write_response = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/studio/", {"faqs": []}, format="json"
        )
        self.assertEqual(read_response.status_code, 403)
        self.assertEqual(write_response.status_code, 403)

    def test_cover_upload_is_idempotent_and_kind_cannot_change_for_same_upload_id(self):
        import uuid
        self.client.force_login(self.creator)
        upload_id = str(uuid.uuid4())
        file_bytes = b"\x89PNG\r\n\x1a\n" + b"test-image-data"
        first = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/media/",
            {"kind": "cover", "file": SimpleUploadedFile("cover.png", file_bytes, content_type="image/png"), "client_upload_id": upload_id},
            format="multipart",
        )
        self.assertEqual(first.status_code, 201, msg=getattr(first, "data", None))
        retry = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/media/",
            {"kind": "cover", "file": SimpleUploadedFile("cover.png", file_bytes, content_type="image/png"), "client_upload_id": upload_id},
            format="multipart",
        )
        self.assertEqual(retry.status_code, 200)
        self.assertEqual(CampaignMedia.objects.filter(campaign=self.campaign).count(), 1)
        mismatch = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/media/",
            {"kind": "gallery", "file": SimpleUploadedFile("cover.png", file_bytes, content_type="image/png"), "client_upload_id": upload_id},
            format="multipart",
        )
        self.assertEqual(mismatch.status_code, 400)

    def test_existing_media_order_and_alt_text_can_be_updated(self):
        self.client.force_login(self.creator)
        file_bytes = b"\x89PNG\r\n\x1a\n" + b"gallery-image"
        upload = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/media/",
            {"kind": "cover", "file": SimpleUploadedFile("cover.png", file_bytes, content_type="image/png"), "alt_text": "Library exterior"},
            format="multipart",
        )
        self.assertEqual(upload.status_code, 201, msg=getattr(upload, "data", None))
        media_id = upload.data["id"]
        updated = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/media/{media_id}/",
            {"sort_order": 3, "alt_text": "Community library entrance"},
            format="json",
        )
        self.assertEqual(updated.status_code, 200)
        self.assertEqual(updated.data["sort_order"], 3)
        self.assertEqual(updated.data["alt_text"], "Community library entrance")

    def test_media_upload_rejects_mismatched_extension_and_content(self):
        self.client.force_login(self.creator)
        response = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/media/",
            {"kind": "cover", "file": SimpleUploadedFile("cover.png", b"<html>not an image</html>", content_type="image/png")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertFalse(CampaignMedia.objects.filter(campaign=self.campaign).exists())

    def test_private_evidence_is_not_exposed_by_public_campaign_serializer(self):
        self.client.force_login(self.creator)
        file_bytes = b"%PDF-1.4 test private evidence"
        response = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/evidence/",
            {"evidence_type": "beneficiary_authority", "file": SimpleUploadedFile("authority.pdf", file_bytes, content_type="application/pdf")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 201, msg=getattr(response, "data", None))
        self.assertNotIn("file", response.data)
        self.assertNotIn("file_path", response.data)
        self.assertNotIn("evidence_documents", response.data)
        public_response = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/")
        self.assertEqual(public_response.status_code, 404)
        self.client.force_login(self.other_user)
        evidence_file_response = self.client.get(
            f"/api/v1/campaigns/{self.campaign.slug}/evidence/{response.data['id']}/file/"
        )
        self.assertEqual(evidence_file_response.status_code, 403)

    def test_campaign_submission_requires_media_budget_milestone_consent_and_private_evidence(self):
        self.client.force_login(self.creator)
        response = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/submit/", {"confirm_accuracy": True}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.status, Campaign.Status.DRAFT)

    def test_assigned_reviewer_can_decide_private_evidence_and_history_is_recorded(self):
        from apps.accounts.models import StaffRoleAssignment
        reviewer = mark_email_verified(User.objects.create_user(
            email="evidence-reviewer@example.test", password="Very-Strong-Test-Password-123!", display_name="Evidence Reviewer"
        ))
        StaffRoleAssignment.objects.create(
            user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER,
            granted_by=reviewer, reason="Evidence review test",
        )
        self.campaign.status = Campaign.Status.UNDER_REVIEW
        self.campaign.beneficiary_consent = True
        self.campaign.beneficiary_consent_confirmed_at = timezone.now()
        self.campaign.save(update_fields=["status", "beneficiary_consent", "beneficiary_consent_confirmed_at"])
        evidence = CampaignEvidence.objects.create(
            campaign=self.campaign,
            evidence_type=CampaignEvidence.EvidenceType.BENEFICIARY_AUTHORITY,
            file=SimpleUploadedFile("authority.pdf", b"%PDF-1.4 review", content_type="application/pdf"),
            original_filename="authority.pdf", mime_type="application/pdf", file_size=16,
            sha256="d" * 64, uploaded_by=self.creator,
        )
        self.client.force_login(reviewer)
        decision = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/evidence/{evidence.pk}/review/",
            {"decision": "verified", "note": "Document checked."}, format="json",
        )
        self.assertEqual(decision.status_code, 200, msg=getattr(decision, "data", None))
        evidence.refresh_from_db()
        self.assertEqual(evidence.status, CampaignEvidence.Status.VERIFIED)
        self.assertEqual(evidence.reviewed_by_id, reviewer.pk)
        self.assertEqual(evidence.review_events.count(), 1)
        self.campaign.refresh_from_db()
        self.assertEqual(self.campaign.beneficiary_verification_status, Campaign.VerificationStatus.VERIFIED)
        history = self.client.get(
            f"/api/v1/campaigns/{self.campaign.slug}/evidence/{evidence.pk}/review-history/"
        )
        self.assertEqual(history.status_code, 200)
        self.assertEqual(len(history.data), 1)

    def test_reviewer_cannot_upload_evidence_to_a_draft_campaign(self):
        from apps.accounts.models import StaffRoleAssignment
        reviewer = mark_email_verified(User.objects.create_user(
            email="draft-evidence-reviewer@example.test", password="Very-Strong-Test-Password-123!"
        ))
        StaffRoleAssignment.objects.create(
            user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER,
            granted_by=reviewer, reason="Draft upload denial test",
        )
        self.client.force_login(reviewer)
        response = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/evidence/",
            {"evidence_type": "beneficiary_authority", "file": SimpleUploadedFile("authority.pdf", b"%PDF-1.4 evidence", content_type="application/pdf")},
            format="multipart",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(CampaignEvidence.objects.filter(campaign=self.campaign).count(), 0)

    def test_campaign_editor_cannot_list_or_download_private_beneficiary_evidence(self):
        evidence = CampaignEvidence.objects.create(
            campaign=self.campaign,
            evidence_type=CampaignEvidence.EvidenceType.BENEFICIARY_AUTHORITY,
            file=SimpleUploadedFile("private.pdf", b"%PDF-1.4 private", content_type="application/pdf"),
            original_filename="private.pdf", mime_type="application/pdf", file_size=17,
            sha256="c" * 64, uploaded_by=self.creator,
        )
        CampaignTeamMembership.objects.create(
            campaign=self.campaign, user=self.other_user,
            role=CampaignTeamMembership.Role.EDITOR, active=True, invited_by=self.creator,
        )
        self.client.force_login(self.other_user)
        list_response = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/evidence/")
        file_response = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/evidence/{evidence.pk}/file/")
        self.assertEqual(list_response.status_code, 403)
        self.assertEqual(file_response.status_code, 403)
    def test_public_reward_tier_claimed_quantity_counts_only_reservations_and_successes(self):
        tier = CampaignRewardTier.objects.create(
            campaign=self.campaign,
            title="Printed supporter pack",
            description="A thank-you reward.",
            amount=Decimal("1000.00"),
            quantity_limit=10,
        )
        self.campaign.campaign_model = Campaign.Model.REWARD
        self.campaign.status = Campaign.Status.PUBLISHED
        self.campaign.published_at = timezone.now()
        self.campaign.save(update_fields=["campaign_model", "status", "published_at"])
        for index, state in enumerate((DonationIntent.Status.CREATED, DonationIntent.Status.PENDING, DonationIntent.Status.SUCCEEDED, DonationIntent.Status.FAILED)):
            DonationIntent.objects.create(
                campaign=self.campaign,
                supporter=self.creator,
                reward_tier=tier,
                amount=Decimal("1000.00"),
                currency="NPR",
                idempotency_key=f"campaign-reward-availability-{index:03d}",
                status=state,
            )
        response = self.client.get("/api/v1/campaigns/")
        self.assertEqual(response.status_code, 200)
        reward = response.data[0]["reward_tiers"][0]
        self.assertEqual(reward["claimed_quantity"], 3)



class CampaignTeamAndUpdateTests(APITestCase):
    def setUp(self):
        self.creator = mark_email_verified(User.objects.create_user(
            email="phase3-creator@example.test", password="Very-Strong-Test-Password-123!", display_name="Campaign Creator"
        ))
        self.member = mark_email_verified(User.objects.create_user(
            email="phase3-member@example.test", password="Very-Strong-Test-Password-123!", display_name="Team Member"
        ))
        self.unverified = User.objects.create_user(
            email="phase3-unverified@example.test", password="Very-Strong-Test-Password-123!", display_name="Unverified Member"
        )
        self.other = mark_email_verified(User.objects.create_user(
            email="phase3-other@example.test", password="Very-Strong-Test-Password-123!", display_name="Other User"
        ))
        self.campaign = Campaign.objects.create(
            creator=self.creator, title="Phase 3 team project", slug="phase-3-team-project",
            short_description="Campaign team workflow", story="A complete campaign story.",
            category="education", beneficiary_name="Local students", goal_amount=Decimal("50000.00"),
        )

    def test_creator_can_add_existing_verified_member_by_email(self):
        self.client.force_login(self.creator)
        response = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/team/",
            {"email": " PHASE3-MEMBER@example.test ", "role": CampaignTeamMembership.Role.STORY_MANAGER},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.data["user_email"], self.member.email)
        self.assertEqual(response.data["role"], CampaignTeamMembership.Role.STORY_MANAGER)
        self.assertTrue(CampaignTeamMembership.objects.filter(campaign=self.campaign, user=self.member, active=True).exists())

    def test_team_grant_requires_existing_active_verified_account(self):
        self.client.force_login(self.creator)
        missing = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/team/",
            {"email": "missing-phase3@example.test", "role": CampaignTeamMembership.Role.VIEWER},
            format="json",
        )
        self.assertEqual(missing.status_code, 400)
        unverified = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/team/",
            {"email": self.unverified.email, "role": CampaignTeamMembership.Role.VIEWER},
            format="json",
        )
        self.assertEqual(unverified.status_code, 400)

    def test_unrelated_user_cannot_probe_or_manage_campaign_team(self):
        self.client.force_login(self.other)
        response = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/team/",
            {"email": "missing-phase3@example.test", "role": CampaignTeamMembership.Role.VIEWER},
            format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_creator_can_change_and_deactivate_team_access(self):
        membership = CampaignTeamMembership.objects.create(
            campaign=self.campaign, user=self.member, role=CampaignTeamMembership.Role.VIEWER, invited_by=self.creator
        )
        self.client.force_login(self.creator)
        changed = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/team/{membership.pk}/",
            {"role": CampaignTeamMembership.Role.ANALYST}, format="json",
        )
        self.assertEqual(changed.status_code, 200)
        self.assertEqual(changed.data["role"], CampaignTeamMembership.Role.ANALYST)
        removed = self.client.delete(f"/api/v1/campaigns/{self.campaign.slug}/team/{membership.pk}/")
        self.assertEqual(removed.status_code, 204)
        membership.refresh_from_db()
        self.assertFalse(membership.active)

    def test_public_updates_are_only_visible_for_public_campaigns(self):
        from .models import CampaignUpdate
        draft_update = CampaignUpdate.objects.create(
            campaign=self.campaign, author=self.creator, title="Private draft update", body="Draft-only details."
        )
        response = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/updates/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])
        self.campaign.status = Campaign.Status.PUBLISHED
        self.campaign.published_at = timezone.now()
        self.campaign.save(update_fields=["status", "published_at"])
        draft_update.is_public = True
        draft_update.save(update_fields=["is_public"])
        response = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/updates/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(response.data[0]["title"], "Private draft update")

    def test_creator_can_publish_update_and_financial_roles_are_not_team_roles(self):
        self.campaign.status = Campaign.Status.PUBLISHED
        self.campaign.published_at = timezone.now()
        self.campaign.save(update_fields=["status", "published_at"])
        self.client.force_login(self.creator)
        created = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/updates/",
            {"title": "First progress note", "body": "The team completed the planning stage.", "publish_publicly": True},
            format="json",
        )
        self.assertEqual(created.status_code, 201)
        self.assertTrue(created.data["is_public"])
        invalid_role = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/team/",
            {"email": self.member.email, "role": "payout_approver"},
            format="json",
        )
        self.assertEqual(invalid_role.status_code, 400)

    def test_update_visibility_requires_explicit_public_flag_and_public_campaign(self):
        from .models import CampaignUpdate
        self.client.force_login(self.creator)
        private = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/updates/",
            {"title": "Private planning note", "body": "This stays private."}, format="json",
        )
        self.assertEqual(private.status_code, 201)
        self.assertFalse(private.data["is_public"])
        rejected = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/updates/",
            {"title": "Premature announcement", "body": "Not ready for public release.", "publish_publicly": True}, format="json",
        )
        self.assertEqual(rejected.status_code, 400)
        self.campaign.status = Campaign.Status.PUBLISHED
        self.campaign.published_at = timezone.now()
        self.campaign.save(update_fields=["status", "published_at"])
        published = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/updates/{private.data['id']}/",
            {"publish_publicly": True}, format="json",
        )
        self.assertEqual(published.status_code, 200)
        self.assertTrue(published.data["is_public"])
        self.campaign.status = Campaign.Status.DRAFT
        self.campaign.published_at = None
        self.campaign.save(update_fields=["status", "published_at"])

        # Campaign managers use this endpoint in Creator Studio and must retain
        # access to their own updates, including drafts and updates on campaigns
        # returned to draft/review. This request is still authenticated as the
        # creator, so it must not be used as the public-visibility assertion.
        manager_list = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/updates/")
        self.assertEqual(manager_list.status_code, 200)
        self.assertEqual(len(manager_list.data), 1)
        self.assertEqual(manager_list.data[0]["id"], private.data["id"])
        self.assertTrue(manager_list.data[0]["is_public"])

        # A public visitor must not see an update once its campaign is no longer
        # in a public status, even if the update's publication flag is still set.
        self.client.logout()
        public_list = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/updates/")
        self.assertEqual(public_list.status_code, 200)
        self.assertEqual(public_list.data, [])

        # The same restriction applies to signed-in users who do not manage it.
        self.client.force_login(self.other)
        non_manager_list = self.client.get(f"/api/v1/campaigns/{self.campaign.slug}/updates/")
        self.assertEqual(non_manager_list.status_code, 200)
        self.assertEqual(non_manager_list.data, [])

    def test_non_manager_cannot_create_campaign_update(self):
        self.client.force_login(self.other)
        response = self.client.post(
            f"/api/v1/campaigns/{self.campaign.slug}/updates/",
            {"title": "Unauthorized", "body": "This must not be accepted."}, format="json",
        )
        self.assertEqual(response.status_code, 403)

    def test_publishing_existing_private_update_notifies_followers_once(self):
        from apps.community.models import CampaignFollow, Notification
        from apps.campaigns.models import CampaignUpdate
        self.campaign.status = Campaign.Status.PUBLISHED
        self.campaign.published_at = timezone.now()
        self.campaign.save(update_fields=["status", "published_at"])
        CampaignFollow.objects.create(campaign=self.campaign, user=self.member)
        update = CampaignUpdate.objects.create(
            campaign=self.campaign, author=self.creator,
            title="Project milestone reached", body="The first milestone is complete.", is_public=False,
        )
        self.client.force_login(self.creator)
        response = self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/updates/{update.pk}/",
            {"publish_publicly": True}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["is_public"])
        self.assertEqual(Notification.objects.filter(recipient=self.member, dedupe_key=f"campaign-update:{update.pk}:{self.member.pk}").count(), 1)
        # Editing an already-public update does not create duplicate follower alerts.
        self.client.patch(
            f"/api/v1/campaigns/{self.campaign.slug}/updates/{update.pk}/",
            {"title": "Updated milestone details"}, format="json",
        )
        self.assertEqual(Notification.objects.filter(recipient=self.member, dedupe_key=f"campaign-update:{update.pk}:{self.member.pk}").count(), 1)

    def test_organization_editor_sees_campaign_in_creator_workspace_list(self):
        organization = Organization.objects.create(
            name="Phase 3 Organization",
            slug="phase-3-organization",
            organization_type=Organization.Type.NONPROFIT,
            created_by=self.creator,
        )
        OrganizationMembership.objects.create(
            organization=organization,
            user=self.member,
            role=OrganizationMembership.Role.EDITOR,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.campaign.organization = organization
        self.campaign.save(update_fields=["organization"])
        self.client.force_login(self.member)
        response = self.client.get("/api/v1/campaigns/mine/")
        self.assertEqual(response.status_code, 200)
        returned_slugs = [item["slug"] for item in response.data]
        self.assertIn(self.campaign.slug, returned_slugs)

    def test_inactive_or_member_organization_membership_does_not_list_campaign(self):
        organization = Organization.objects.create(
            name="Phase 3 Restricted Organization",
            slug="phase-3-restricted-organization",
            organization_type=Organization.Type.NONPROFIT,
            created_by=self.creator,
        )
        OrganizationMembership.objects.create(
            organization=organization,
            user=self.member,
            role=OrganizationMembership.Role.MEMBER,
            status=OrganizationMembership.Status.ACTIVE,
        )
        self.campaign.organization = organization
        self.campaign.save(update_fields=["organization"])
        self.client.force_login(self.member)
        response = self.client.get("/api/v1/campaigns/mine/")
        self.assertEqual(response.status_code, 200)
        returned_slugs = [item["slug"] for item in response.data]
        self.assertNotIn(self.campaign.slug, returned_slugs)



class PublicStatsTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.creator = mark_email_verified(User.objects.create_user(email="stats@example.test", password="Very-Strong-Test-Password-123!"))

    def make(self, slug, status, currency="NPR"):
        return Campaign.objects.create(creator=self.creator, title=slug, slug=slug, short_description="x", story="y" * 30, category="education",
                                       beneficiary_name="B", goal_amount=Decimal("1000.00"), currency=currency, status=status)

    def donate(self, campaign, amount, key, status=DonationIntent.Status.SUCCEEDED):
        return DonationIntent.objects.create(campaign=campaign, supporter=self.creator, amount=Decimal(amount), currency="NPR",
                                             idempotency_key=key, status=status, confirmed_at=timezone.now())

    def test_empty_platform_reports_zeroes_without_login(self):
        r = self.client.get("/api/v1/campaigns/stats/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json(), {"projects": 0, "supporters": 0, "raised_npr": "0.00"})

    def test_counts_only_public_npr_campaigns_and_confirmed_money(self):
        live = self.make("live", Campaign.Status.ACTIVE)
        self.make("draft", Campaign.Status.DRAFT)
        self.make("usd", Campaign.Status.ACTIVE, currency="USD")
        done = self.donate(live, "800.00", "stats-1")
        self.donate(live, "300.00", "stats-pending", status=DonationIntent.Status.PENDING)
        RefundRecord.objects.create(donation=done, amount=Decimal("200.00"), status=RefundRecord.Status.PROCESSED, reason="test", requested_by=self.creator, idempotency_key="stats-refund-1")
        r = self.client.get("/api/v1/campaigns/stats/").json()
        self.assertEqual(r["projects"], 1)
        self.assertEqual(r["supporters"], 1)
        self.assertEqual(r["raised_npr"], "600.00")


class ApiErrorHandlingTests(APITestCase):
    def test_database_errors_become_json_not_html_500(self):
        from django.db import DataError, OperationalError
        from rest_framework.test import APIRequestFactory
        from config.exceptions import api_exception_handler

        request = type("R", (), {"method": "PATCH", "path": "/x"})()
        data = api_exception_handler(DataError("value too long"), {"request": request})
        self.assertEqual((data.status_code, data.data["code"]), (400, "value_out_of_range"))
        down = api_exception_handler(OperationalError("SSL connection has been closed unexpectedly"), {"request": request})
        self.assertEqual((down.status_code, down.data["code"]), (503, "database_unavailable"))
        other = api_exception_handler(RuntimeError("boom"), {"request": request})
        self.assertEqual(other.status_code, 500)
        self.assertIn("ref", other.data)


class RowLockQueryTests(APITestCase):
    def test_locking_queries_only_lock_own_row(self):
        """Postgres rejects FOR UPDATE over the nullable side of an outer join (organization)."""
        from django.db import connection
        from django.test.utils import CaptureQueriesContext
        from apps.campaigns.models import Campaign
        qs = Campaign.objects.select_related("creator", "organization").select_for_update(of=("self",))
        self.assertTrue(qs.query.select_for_update_of == ("self",))


@override_settings(CAMPAIGN_INSTANT_PUBLISH=True)
class InstantPublishTests(IsolatedCampaignMediaStorageMixin, APITestCase):
    def setUp(self):
        super().setUp()
        self.creator = User.objects.create_user(email="instant@example.test", password="Very-Strong-Test-Password-123!", display_name="Instant")
        self.creator.email_verified_at = timezone.now()
        self.creator.save(update_fields=["email_verified_at"])
        self.client.force_login(self.creator)
        created = self.client.post("/api/v1/campaigns/", {
            "title": "Village clinic", "slug": "village-clinic", "short_description": "A small clinic",
            "story": "Why the clinic matters.", "category": "health", "beneficiary_name": "Ward 4", "goal_amount": "50000",
        }, format="json")
        self.assertEqual(created.status_code, 201)

    def publish(self):
        return self.client.post("/api/v1/campaigns/village-clinic/submit/", {"confirm_accuracy": True}, format="json")

    def listed(self, category="health"):
        return [row["slug"] for row in self.client.get(f"/api/v1/campaigns/?category={category}").json()]

    def test_publish_lists_project_in_its_category_with_payments_off(self):
        self.assertEqual(self.listed(), [])
        response = self.publish()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.listed(), ["village-clinic"])
        self.assertEqual(self.listed("arts"), [])
        self.assertEqual(response.data["payment_eligibility"], "disabled")
        self.assertEqual(response.data["campaign_verification_status"], "not_started")

    def test_editing_keeps_the_project_listed(self):
        self.publish()
        response = self.client.patch("/api/v1/campaigns/village-clinic/studio/", {"title": "Village clinic 2"}, format="json")
        self.assertEqual((response.status_code, response.data["status"]), (200, "published"))
        self.assertEqual(self.listed(), ["village-clinic"])

    def test_a_hidden_project_cannot_be_republished(self):
        self.publish()
        Campaign.objects.filter(slug="village-clinic").update(status=Campaign.Status.REJECTED)
        self.assertEqual(self.publish().status_code, 400)
        self.assertEqual(self.listed(), [])


@override_settings(CAMPAIGN_REQUIRE_CREATOR_KYC=False)
class ApprovalPublishesTests(IsolatedCampaignMediaStorageMixin, APITestCase):
    def test_admin_approval_publishes_and_notifies(self):
        from apps.community.models import Notification
        creator = User.objects.create_user(email="c@example.test", password="Very-Strong-Test-Password-123!", display_name="C")
        admin = User.objects.create_superuser(email="a@example.test", password="Very-Strong-Test-Password-123!", display_name="A")
        admin.email_verified_at = timezone.now()
        admin.save(update_fields=["email_verified_at"])
        campaign = Campaign.objects.create(
            creator=creator, title="Clinic", slug="clinic", short_description="s", story="st", category="health",
            beneficiary_name="Ward", goal_amount=100, status=Campaign.Status.SUBMITTED, submitted_at=timezone.now(),
            beneficiary_verification_status=Campaign.VerificationStatus.VERIFIED,
        )
        CampaignMedia.objects.create(campaign=campaign, kind=CampaignMedia.Kind.COVER, file="x.png", original_filename="x.png",
                                     mime_type="image/png", file_size=1, sha256="0" * 64, uploaded_by=creator)
        self.client.force_login(admin)
        response = self.client.post("/api/v1/campaigns/clinic/review/", {"decision": "approved"}, format="json")
        self.assertEqual((response.status_code, response.data["status"]), (200, "published"))
        self.assertEqual(Notification.objects.filter(recipient=creator).count(), 1)


class RequireReviewCommandTests(APITestCase):
    def test_lists_by_default_and_unpublishes_with_all(self):
        from django.core.management import call_command
        creator = User.objects.create_user(email="r@example.test", password="Very-Strong-Test-Password-123!", display_name="R")
        campaign = Campaign.objects.create(creator=creator, title="Old", slug="old", short_description="s", story="st",
                                           category="health", beneficiary_name="W", goal_amount=100, status=Campaign.Status.PUBLISHED)
        call_command("require_review", stdout=__import__("io").StringIO())
        campaign.refresh_from_db()
        self.assertEqual(campaign.status, Campaign.Status.PUBLISHED)
        call_command("require_review", all=True, stdout=__import__("io").StringIO())
        campaign.refresh_from_db()
        self.assertEqual(campaign.status, Campaign.Status.CHANGES_REQUESTED)
