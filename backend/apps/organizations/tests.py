import re
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.core import mail
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase, APIClient

from .models import Organization, OrganizationAuditEvent, OrganizationMembership

User = get_user_model()
PASSWORD = "Bridge-Strong-Test-Password-2026!"


def extract_link_parameter(message, name):
    match = re.search(r"https?://[^\s]+", message)
    if not match:
        raise AssertionError("Expected an invitation link in the email body.")
    query = urlparse(match.group(0)).query
    return parse_qs(query)[name][0]


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class OrganizationAccessTests(APITestCase):
    def make_verified_user(self, email):
        user = User.objects.create_user(email=email, password=PASSWORD)
        user.email_verified_at = timezone.now()
        user.save(update_fields=["email_verified_at"])
        return user

    def test_unverified_user_cannot_create_organization(self):
        user = User.objects.create_user(email="unverified@example.com", password=PASSWORD)
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/v1/organizations/",
            {"name": "Community Group", "organization_type": "community_group"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(Organization.objects.count(), 0)

    def test_client_cannot_set_organization_verification_or_slug_fields(self):
        user = self.make_verified_user("founder@example.com")
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/v1/organizations/",
            {
                "name": "Community Group",
                "organization_type": "community_group",
                "verification_status": "verified",
                "slug": "trusted-organization",
            },
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(Organization.objects.count(), 0)

    def test_creator_becomes_owner_and_audit_event_is_written(self):
        user = self.make_verified_user("founder@example.com")
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/v1/organizations/",
            {"name": "Kathmandu Learning Circle", "organization_type": "community_group"},
            format="json",
        )
        self.assertEqual(response.status_code, 201)
        org = Organization.objects.get()
        membership = OrganizationMembership.objects.get(organization=org, user=user)
        self.assertEqual(membership.role, OrganizationMembership.Role.OWNER)
        self.assertEqual(response.data["verification_status"], Organization.VerificationStatus.DRAFT)
        self.assertEqual(response.data["my_role"], OrganizationMembership.Role.OWNER)
        self.assertEqual(OrganizationAuditEvent.objects.filter(action="created").count(), 1)

    def test_member_invitation_requires_matching_verified_email_and_is_one_time(self):
        owner = self.make_verified_user("owner@example.com")
        org = Organization.objects.create(
            name="Community",
            slug="community",
            organization_type=Organization.Type.COMMUNITY,
            created_by=owner,
        )
        OrganizationMembership.objects.create(
            organization=org, user=owner, role=OrganizationMembership.Role.OWNER
        )
        self.client.force_authenticate(user=owner)
        with self.captureOnCommitCallbacks(execute=True):
            sent = self.client.post(
                f"/api/v1/organizations/{org.id}/invitations/",
                {"email": "editor@example.com", "role": "editor"},
                format="json",
            )
        self.assertEqual(sent.status_code, 201)
        invitation_link = re.search(r"https?://[^\s]+", mail.outbox[-1].body).group(0)
        self.assertIn("/invitations/accept?", invitation_link)
        token = extract_link_parameter(mail.outbox[-1].body, "token")

        editor = self.make_verified_user("editor@example.com")
        editor_client = APIClient()
        editor_client.force_authenticate(user=editor)
        accepted = editor_client.post(
            "/api/v1/organizations/invitations/accept/", {"token": token}, format="json"
        )
        self.assertEqual(accepted.status_code, 200)
        member = OrganizationMembership.objects.get(organization=org, user=editor)
        self.assertEqual(member.role, OrganizationMembership.Role.EDITOR)
        replay = editor_client.post(
            "/api/v1/organizations/invitations/accept/", {"token": token}, format="json"
        )
        self.assertEqual(replay.status_code, 400)

    def test_invitation_cannot_be_accepted_by_a_different_email(self):
        owner = self.make_verified_user("owner@example.com")
        org = Organization.objects.create(
            name="Community", slug="community", organization_type="community_group", created_by=owner
        )
        OrganizationMembership.objects.create(organization=org, user=owner, role="owner")
        self.client.force_authenticate(user=owner)
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(
                f"/api/v1/organizations/{org.id}/invitations/",
                {"email": "invitee@example.com", "role": "member"},
                format="json",
            )
        token = extract_link_parameter(mail.outbox[-1].body, "token")
        attacker = self.make_verified_user("other@example.com")
        attacker_client = APIClient()
        attacker_client.force_authenticate(user=attacker)
        response = attacker_client.post(
            "/api/v1/organizations/invitations/accept/", {"token": token}, format="json"
        )
        self.assertEqual(response.status_code, 403)
        self.assertFalse(OrganizationMembership.objects.filter(organization=org, user=attacker).exists())

    def test_non_member_cannot_view_organization_or_members(self):
        owner = self.make_verified_user("owner@example.com")
        outsider = self.make_verified_user("outsider@example.com")
        org = Organization.objects.create(
            name="Private", slug="private-org", organization_type="community_group", created_by=owner
        )
        OrganizationMembership.objects.create(organization=org, user=owner, role="owner")
        self.client.force_authenticate(user=outsider)
        self.assertEqual(self.client.get(f"/api/v1/organizations/{org.id}/").status_code, 404)
        self.assertEqual(self.client.get(f"/api/v1/organizations/{org.id}/members/").status_code, 404)

    def test_admin_cannot_promote_member_to_admin(self):
        owner = self.make_verified_user("owner@example.com")
        admin = self.make_verified_user("admin@example.com")
        member = self.make_verified_user("member@example.com")
        org = Organization.objects.create(
            name="Private", slug="private-org", organization_type="community_group", created_by=owner
        )
        OrganizationMembership.objects.create(organization=org, user=owner, role="owner")
        admin_membership = OrganizationMembership.objects.create(organization=org, user=admin, role="admin")
        target = OrganizationMembership.objects.create(organization=org, user=member, role="member")
        self.client.force_authenticate(user=admin)
        response = self.client.patch(
            f"/api/v1/organizations/{org.id}/members/{target.id}/",
            {"role": "admin"},
            format="json",
        )
        self.assertEqual(response.status_code, 403)
        target.refresh_from_db()
        self.assertEqual(target.role, "member")


    def test_owner_cannot_transfer_ownership_to_inactive_or_unverified_account(self):
        owner = self.make_verified_user("owner-active@example.com")
        org = Organization.objects.create(
            name="Private", slug="private-org-transfer", organization_type="community_group", created_by=owner
        )
        OrganizationMembership.objects.create(organization=org, user=owner, role="owner")
        inactive = self.make_verified_user("inactive-member@example.com")
        inactive.is_active = False
        inactive.save(update_fields=("is_active",))
        inactive_membership = OrganizationMembership.objects.create(organization=org, user=inactive, role="member")
        unverified = User.objects.create_user(email="unverified-member@example.com", password=PASSWORD)
        unverified_membership = OrganizationMembership.objects.create(organization=org, user=unverified, role="member")
        self.client.force_authenticate(user=owner)
        for membership in (inactive_membership, unverified_membership):
            response = self.client.post(
                f"/api/v1/organizations/{org.id}/transfer-ownership/",
                {"membership_id": str(membership.id)}, format="json",
            )
            self.assertEqual(response.status_code, 404)
        self.assertEqual(OrganizationMembership.objects.get(organization=org, user=owner).role, "owner")

    def test_suspended_membership_cannot_be_invited_back_into_the_organization(self):
        owner = self.make_verified_user("owner-suspend@example.com")
        invited = self.make_verified_user("suspended-member@example.com")
        org = Organization.objects.create(
            name="Suspended Org", slug="suspended-org", organization_type="community_group", created_by=owner
        )
        OrganizationMembership.objects.create(organization=org, user=owner, role="owner")
        membership = OrganizationMembership.objects.create(
            organization=org, user=invited, role="member", status=OrganizationMembership.Status.SUSPENDED
        )
        self.client.force_authenticate(user=owner)
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                f"/api/v1/organizations/{org.id}/invitations/",
                {"email": invited.email, "role": "member"}, format="json",
            )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(len(mail.outbox), 0)
        membership.refresh_from_db()
        self.assertEqual(membership.status, OrganizationMembership.Status.SUSPENDED)

    def test_verified_organization_identity_fields_are_locked_but_description_can_change(self):
        owner = self.make_verified_user("verified-owner@example.com")
        org = Organization.objects.create(
            name="Verified Org", slug="verified-org-locked", organization_type="community_group",
            created_by=owner, verification_status=Organization.VerificationStatus.VERIFIED,
        )
        OrganizationMembership.objects.create(organization=org, user=owner, role="owner")
        self.client.force_authenticate(user=owner)
        blocked = self.client.patch(
            f"/api/v1/organizations/{org.id}/", {"name": "Different Legal Name"}, format="json"
        )
        self.assertEqual(blocked.status_code, 400)
        org.refresh_from_db()
        self.assertEqual(org.name, "Verified Org")
        allowed = self.client.patch(
            f"/api/v1/organizations/{org.id}/", {"description": "Updated public description"}, format="json"
        )
        self.assertEqual(allowed.status_code, 200)
        org.refresh_from_db()
        self.assertEqual(org.description, "Updated public description")


    def test_saving_an_unchanged_member_role_does_not_create_audit_event(self):
        owner = self.make_verified_user("owner-noop@example.com")
        member = self.make_verified_user("member-noop@example.com")
        org = Organization.objects.create(
            name="No-op Org", slug="no-op-org", organization_type="community_group", created_by=owner
        )
        OrganizationMembership.objects.create(organization=org, user=owner, role="owner")
        target = OrganizationMembership.objects.create(organization=org, user=member, role="member")
        self.client.force_authenticate(user=owner)
        response = self.client.patch(
            f"/api/v1/organizations/{org.id}/members/{target.id}/",
            {"role": "member"}, format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(OrganizationAuditEvent.objects.count(), 0)

    def test_owner_can_transfer_ownership_and_is_demoted_to_admin(self):
        owner = self.make_verified_user("owner@example.com")
        member = self.make_verified_user("member@example.com")
        org = Organization.objects.create(
            name="Private", slug="private-org", organization_type="community_group", created_by=owner
        )
        owner_membership = OrganizationMembership.objects.create(organization=org, user=owner, role="owner")
        target = OrganizationMembership.objects.create(organization=org, user=member, role="member")
        self.client.force_authenticate(user=owner)
        response = self.client.post(
            f"/api/v1/organizations/{org.id}/transfer-ownership/",
            {"membership_id": str(target.id), "reason": "Founder handover"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        owner_membership.refresh_from_db()
        target.refresh_from_db()
        self.assertEqual(owner_membership.role, "admin")
        self.assertEqual(target.role, "owner")
        self.assertEqual(
            OrganizationAuditEvent.objects.filter(action="ownership_transferred").count(), 1
        )


class OrganizationVerificationEvidenceTests(APITestCase):
    def setUp(self):
        from apps.accounts.models import StaffRoleAssignment
        owner = User.objects.create_user(email="evidence-owner@example.com", password=PASSWORD)
        owner.email_verified_at = timezone.now()
        owner.save(update_fields=["email_verified_at"])
        self.owner = owner
        self.organization = Organization.objects.create(
            name="Evidence Community", slug="evidence-community",
            organization_type=Organization.Type.COMMUNITY, created_by=owner,
        )
        OrganizationMembership.objects.create(
            organization=self.organization, user=owner, role=OrganizationMembership.Role.OWNER,
        )
        self.reviewer = User.objects.create_user(email="evidence-reviewer@example.com", password=PASSWORD)
        self.reviewer.email_verified_at = timezone.now()
        self.reviewer.save(update_fields=["email_verified_at"])
        self.final_admin = User.objects.create_superuser(email="evidence-final-admin@example.com", password=PASSWORD)
        self.final_admin.email_verified_at = timezone.now()
        self.final_admin.save(update_fields=["email_verified_at"])
        StaffRoleAssignment.objects.create(
            user=self.reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER,
            granted_by=self.final_admin, reason="Organization evidence review test role",
        )

    def _upload(self, evidence_type):
        from django.core.files.uploadedfile import SimpleUploadedFile
        return self.client.post(
            f"/api/v1/organizations/{self.organization.pk}/evidence/",
            {
                "evidence_type": evidence_type,
                "file": SimpleUploadedFile(f"{evidence_type}.pdf", b"%PDF-1.4\nEvidence test file\n%%EOF", content_type="application/pdf"),
            },
            format="multipart",
        )

    def test_organization_verification_requires_documents_and_independent_review(self):
        self.client.force_authenticate(user=self.owner)
        identity = self._upload("identity_document")
        authority = self._upload("authority_document")
        self.assertEqual(identity.status_code, 201)
        self.assertEqual(authority.status_code, 201)

        submitted = self.client.post(f"/api/v1/organizations/{self.organization.pk}/evidence/submit/", {}, format="json")
        self.assertEqual(submitted.status_code, 200)
        self.assertEqual(submitted.data["verification_status"], Organization.VerificationStatus.PENDING_REVIEW)

        self.client.force_authenticate(user=self.reviewer)
        evidence_list = self.client.get(f"/api/v1/admin/organizations/{self.organization.pk}/evidence/")
        self.assertEqual(evidence_list.status_code, 200)
        self.assertEqual(evidence_list.data["count"], 2)
        for evidence in evidence_list.data["results"]:
            response = self.client.post(
                f"/api/v1/admin/organizations/{self.organization.pk}/evidence/{evidence['id']}/review/",
                {"decision": "verified", "note": "Document reviewed and matched."}, format="json",
            )
            self.assertEqual(response.status_code, 200)

        self.client.force_authenticate(user=self.final_admin)
        finalized = self.client.post(
            f"/api/v1/admin/organizations/{self.organization.pk}/verification/",
            {"decision": "verified", "reason": "Required documents independently verified."}, format="json",
        )
        self.assertEqual(finalized.status_code, 200)
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.verification_status, Organization.VerificationStatus.VERIFIED)

    def test_verification_submission_requires_required_evidence(self):
        self.client.force_authenticate(user=self.owner)
        response = self.client.post(f"/api/v1/organizations/{self.organization.pk}/evidence/submit/", {}, format="json")
        self.assertEqual(response.status_code, 400)
        self.organization.refresh_from_db()
        self.assertEqual(self.organization.verification_status, Organization.VerificationStatus.DRAFT)

    def test_private_evidence_is_not_accessible_to_unrelated_user(self):
        self.client.force_authenticate(user=self.owner)
        uploaded = self._upload("identity_document")
        self.assertEqual(uploaded.status_code, 201)
        stranger = User.objects.create_user(email="evidence-stranger@example.com", password=PASSWORD)
        stranger.email_verified_at = timezone.now()
        stranger.save(update_fields=["email_verified_at"])
        self.client.force_authenticate(user=stranger)
        response = self.client.get(
            f"/api/v1/organizations/{self.organization.pk}/evidence/{uploaded.data['id']}/file/"
        )
        self.assertEqual(response.status_code, 403)
