from datetime import timedelta

from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import connection
from django.test import TestCase
from django.test.utils import CaptureQueriesContext
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import StaffRoleAssignment, User
from apps.organizations.models import Organization
from apps.community.models import Notification
from .models import AdminAuditEvent, PenetrationTestAssessment, SecurityControlEvidence
from .services import (
    build_security_readiness,
    request_staff_role_change,
    review_penetration_test,
    review_security_control,
    review_staff_role_change,
)


def verified(user):
    user.email_verified_at = timezone.now()
    user.save(update_fields=("email_verified_at",))
    return user


class AdminOpsAPITests(APITestCase):
    def setUp(self):
        self.admin = verified(User.objects.create_superuser(
            email="adminops@example.test", password="Very-Strong-Admin-Password-123!"
        ))
        self.security_admin = verified(User.objects.create_user(
            email="security-admin@example.test", password="Very-Strong-Security-Password-123!"
        ))
        StaffRoleAssignment.objects.create(
            user=self.security_admin,
            role=StaffRoleAssignment.Role.SECURITY_ADMIN,
            granted_by=self.admin,
            reason="Security administrator test setup",
        )
        self.supporter = verified(User.objects.create_user(
            email="supporter-adminops@example.test", password="Very-Strong-Supporter-Password-123!"
        ))

    def test_non_staff_cannot_access_admin_dashboard(self):
        self.client.force_login(self.supporter)
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 403)

    def test_unverified_superuser_cannot_access_admin_api(self):
        unverified_admin = User.objects.create_superuser(
            email="unverified-admin@example.test", password="Very-Strong-Admin-Password-123!"
        )
        self.client.force_login(unverified_admin)
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 403)

    def test_moderator_can_review_reports_but_cannot_browse_users_or_support_queue(self):
        moderator = verified(User.objects.create_user(
            email="moderator-scope@example.test", password="Very-Strong-Moderator-Password-123!"
        ))
        StaffRoleAssignment.objects.create(
            user=moderator, role=StaffRoleAssignment.Role.MODERATOR,
            granted_by=self.admin, reason="Moderator permission-scope test",
        )
        self.client.force_login(moderator)
        self.assertEqual(self.client.get("/api/v1/admin/reports/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/campaigns/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/users/").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/support/").status_code, 403)

    def test_staff_user_can_access_admin_dashboard(self):
        self.client.force_login(self.admin)
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 200)
        self.assertIn("metrics", response.data)
        self.assertIn("recent_activity", response.data)

    def test_security_admin_can_read_security_controls_but_not_user_or_financial_analytics(self):
        self.client.force_login(self.security_admin)
        allowed = self.client.get("/api/v1/admin/security/controls/")
        denied_users = self.client.get("/api/v1/admin/users/")
        denied_analytics = self.client.get("/api/v1/admin/analytics/")
        self.assertEqual(allowed.status_code, 200)
        self.assertEqual(denied_users.status_code, 403)
        self.assertEqual(denied_analytics.status_code, 403)

    def test_supporter_can_create_ticket_but_cannot_read_staff_queue(self):
        self.client.force_login(self.supporter)
        created = self.client.post("/api/v1/admin/support/", {
            "subject": "Cannot access my profile",
            "category": "account",
            "message": "I cannot update the profile information on my account.",
        }, format="json")
        queue = self.client.get("/api/v1/admin/support/")
        self.assertEqual(created.status_code, 201)
        self.assertEqual(queue.status_code, 403)

    def test_admin_can_list_users_without_password_fields(self):
        self.client.force_login(self.admin)
        response = self.client.get("/api/v1/admin/users/")
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["results"])
        self.assertNotIn("password", response.data["results"][0])

    def test_finance_dashboard_contains_finance_metrics_without_user_or_support_data(self):
        finance = verified(User.objects.create_user(
            email="finance-dashboard@example.test", password="Very-Strong-Finance-Password-123!"
        ))
        StaffRoleAssignment.objects.create(
            user=finance, role=StaffRoleAssignment.Role.FINANCE_REVIEWER,
            granted_by=self.admin, reason="Finance dashboard scope test",
        )
        Notification.objects.create(
            recipient=finance, kind=Notification.Kind.SYSTEM, title="Finance alert",
            message="Finance notification for this user.", dedupe_key="finance-own-alert",
        )
        Notification.objects.create(
            recipient=self.supporter, kind=Notification.Kind.SYSTEM, title="Private alert",
            message="This notification belongs to another user.", dedupe_key="supporter-private-alert",
        )
        self.client.force_login(finance)
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 200)
        keys = {item["key"] for item in response.data["metrics"]}
        self.assertIn("verified_payments", keys)
        self.assertIn("refunds_pending", keys)
        self.assertIn("payouts_pending", keys)
        self.assertIn("unread_notifications", keys)
        self.assertNotIn("total_users", keys)
        self.assertNotIn("open_support", keys)
        self.assertNotIn("recent_activity", response.data)
        unread = next(item["value"] for item in response.data["metrics"] if item["key"] == "unread_notifications")
        self.assertEqual(unread, 1)

    def test_support_dashboard_does_not_expose_finance_or_audit_metrics(self):
        support = verified(User.objects.create_user(
            email="support-dashboard@example.test", password="Very-Strong-Support-Password-123!"
        ))
        StaffRoleAssignment.objects.create(
            user=support, role=StaffRoleAssignment.Role.SUPPORT,
            granted_by=self.admin, reason="Support dashboard scope test",
        )
        self.client.force_login(support)
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 200)
        keys = {item["key"] for item in response.data["metrics"]}
        self.assertIn("open_support", keys)
        self.assertNotIn("verified_payments", keys)
        self.assertNotIn("payouts_pending", keys)
        self.assertNotIn("recent_activity", response.data)

    def test_admin_cannot_deactivate_self(self):
        self.client.force_login(self.admin)
        response = self.client.post(
            f"/api/v1/admin/users/{self.admin.pk}/status/",
            {"is_active": False, "reason": "Testing self-deactivation block"}, format="json",
        )
        self.assertEqual(response.status_code, 403)
        self.admin.refresh_from_db()
        self.assertTrue(self.admin.is_active)

    def test_unassigned_is_staff_flag_does_not_grant_dashboard_access(self):
        unassigned = verified(User.objects.create_user(
            email="unassigned-staff@example.test", password="Very-Strong-Staff-Password-123!"
        ))
        unassigned.is_staff = True
        unassigned.save(update_fields=("is_staff",))
        self.client.force_login(unassigned)
        response = self.client.get("/api/v1/admin/dashboard/")
        self.assertEqual(response.status_code, 403)

    def test_reviewer_role_matches_only_review_scoped_admin_apis(self):
        reviewer = verified(User.objects.create_user(
            email="reviewer-scope@example.test", password="Very-Strong-Reviewer-Password-123!"
        ))
        StaffRoleAssignment.objects.create(
            user=reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER,
            granted_by=self.admin, reason="Reviewer permission-scope test",
        )
        self.client.force_login(reviewer)
        self.assertEqual(self.client.get("/api/v1/admin/creators/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/organizations/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/campaigns/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/reports/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/users/").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/payments/").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/staff-role-requests/").status_code, 403)

    def test_finance_role_cannot_access_security_or_user_administration(self):
        finance = verified(User.objects.create_user(
            email="finance-scope@example.test", password="Very-Strong-Finance-Password-123!"
        ))
        StaffRoleAssignment.objects.create(
            user=finance, role=StaffRoleAssignment.Role.FINANCE_REVIEWER,
            granted_by=self.admin, reason="Finance permission-scope test",
        )
        self.client.force_login(finance)
        self.assertEqual(self.client.get("/api/v1/admin/payments/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/refunds/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/payouts/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/analytics/").status_code, 200)
        self.assertEqual(self.client.get("/api/v1/admin/security/controls/").status_code, 403)
        self.assertEqual(self.client.get("/api/v1/admin/users/").status_code, 403)

    def test_organization_cannot_be_marked_verified_before_evidence_workflow_exists(self):
        organization = Organization.objects.create(
            name="Evidence Pending Organization",
            slug="evidence-pending-organization",
            organization_type=Organization.Type.COMPANY,
            created_by=self.supporter,
        )
        self.client.force_login(self.admin)
        response = self.client.post(
            f"/api/v1/admin/organizations/{organization.pk}/verification/",
            {"decision": "verified", "reason": "Evidence has not been implemented"},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        organization.refresh_from_db()
        self.assertEqual(organization.verification_status, Organization.VerificationStatus.DRAFT)


class StaffRoleChangeApprovalTests(TestCase):
    def setUp(self):
        self.requester = verified(User.objects.create_superuser(
            email="requester@example.test", password="Very-Strong-Admin-Password-123!"
        ))
        self.reviewer = verified(User.objects.create_superuser(
            email="reviewer@example.test", password="Very-Strong-Admin-Password-123!"
        ))
        self.target = verified(User.objects.create_user(
            email="target@example.test", password="Very-Strong-User-Password-123!"
        ))

    def test_staff_role_grant_requires_second_person_approval(self):
        change = request_staff_role_change(
            target_user=self.target, role=StaffRoleAssignment.Role.SECURITY_ADMIN,
            action="grant", requester=self.requester, reason="Assign security review responsibility",
        )
        with self.assertRaises(Exception):
            review_staff_role_change(request_id=change.pk, reviewer=self.requester, approve=True)
        approved = review_staff_role_change(
            request_id=change.pk, reviewer=self.reviewer, approve=True,
            note="Independent approval completed",
        )
        self.assertEqual(approved.status, "approved")
        self.assertTrue(self.target.staff_role_assignments.filter(
            role=StaffRoleAssignment.Role.SECURITY_ADMIN, revoked_at__isnull=True
        ).exists())

    def test_administrator_cannot_request_role_for_self(self):
        with self.assertRaises(DjangoValidationError):
            request_staff_role_change(
                target_user=self.requester, role=StaffRoleAssignment.Role.FINANCE_REVIEWER,
                action="grant", requester=self.requester, reason="Self grant is prohibited by policy",
            )

    def test_role_request_rejection_requires_reason(self):
        change = request_staff_role_change(
            target_user=self.target, role=StaffRoleAssignment.Role.SUPPORT,
            action="grant", requester=self.requester, reason="Assign customer support duties",
        )
        with self.assertRaises(DjangoValidationError):
            review_staff_role_change(request_id=change.pk, reviewer=self.reviewer, approve=False, note="no")

    def test_unverified_administrator_cannot_request_staff_role_changes(self):
        from django.core.exceptions import PermissionDenied
        self.requester.email_verified_at = None
        self.requester.save(update_fields=("email_verified_at",))
        with self.assertRaises(PermissionDenied):
            request_staff_role_change(
                target_user=self.target, role=StaffRoleAssignment.Role.SUPPORT,
                action="grant", requester=self.requester, reason="Assign customer support duties",
            )

    def test_superuser_cannot_be_target_of_staff_role_request(self):
        target_superuser = verified(User.objects.create_superuser(
            email="target-superuser@example.test", password="Very-Strong-Superuser-Password-123!"
        ))
        with self.assertRaises(DjangoValidationError):
            request_staff_role_change(
                target_user=target_superuser, role=StaffRoleAssignment.Role.SECURITY_ADMIN,
                action="grant", requester=self.requester, reason="This target is already superuser",
            )

    def test_target_must_remain_active_and_verified_before_role_grant(self):
        change = request_staff_role_change(
            target_user=self.target, role=StaffRoleAssignment.Role.SUPPORT,
            action="grant", requester=self.requester, reason="Assign customer support duties",
        )
        self.target.is_active = False
        self.target.save(update_fields=("is_active",))
        with self.assertRaises(DjangoValidationError):
            review_staff_role_change(
                request_id=change.pk, reviewer=self.reviewer, approve=True,
                note="Target account was deactivated",
            )


class SecurityEvidenceTests(TestCase):
    def setUp(self):
        self.submitter = verified(User.objects.create_superuser(
            email="security-submitter@example.test", password="Very-Strong-Admin-Password-123!"
        ))
        self.reviewer = verified(User.objects.create_superuser(
            email="security-reviewer@example.test", password="Very-Strong-Admin-Password-123!"
        ))

    def test_security_evidence_cannot_be_self_verified(self):
        evidence = SecurityControlEvidence.objects.create(
            document_key="securityRules", check_key="server_validation",
            evidence_reference="SEC-TEST-001", submitted_by=self.submitter,
        )
        with self.assertRaises(Exception):
            review_security_control(evidence_id=evidence.pk, reviewer=self.submitter, approve=True)

    def test_security_evidence_requires_independent_review(self):
        evidence = SecurityControlEvidence.objects.create(
            document_key="securityRules", check_key="server_validation",
            evidence_reference="SEC-TEST-002", submitted_by=self.submitter,
        )
        reviewed = review_security_control(
            evidence_id=evidence.pk, reviewer=self.reviewer, approve=True,
            note="Evidence independently inspected",
        )
        self.assertEqual(reviewed.status, SecurityControlEvidence.Status.VERIFIED)

    def test_penetration_test_cannot_pass_with_open_findings(self):
        assessment = PenetrationTestAssessment.objects.create(
            assessor="Independent tester", scope="Authenticated and unauthenticated application entry points",
            report_reference="PENTEST-2026-001", test_completed_at=timezone.now() - timedelta(days=1),
            open_findings=1, submitted_by=self.submitter,
        )
        with self.assertRaises(DjangoValidationError):
            review_penetration_test(assessment_id=assessment.pk, reviewer=self.reviewer, approve=True)
        assessment.refresh_from_db()
        self.assertEqual(assessment.status, PenetrationTestAssessment.Status.PENDING_REVIEW)

    def test_penetration_test_requires_zero_open_findings_and_independent_review(self):
        assessment = PenetrationTestAssessment.objects.create(
            assessor="Independent tester", scope="Application and API security assessment",
            report_reference="PENTEST-2026-002", test_completed_at=timezone.now() - timedelta(days=1),
            open_findings=0, submitted_by=self.submitter,
        )
        reviewed = review_penetration_test(
            assessment_id=assessment.pk, reviewer=self.reviewer, approve=True,
            note="Report reviewed and no open findings remain",
        )
        self.assertEqual(reviewed.status, PenetrationTestAssessment.Status.PASSED)

    def test_launch_readiness_starts_blocked_without_verified_evidence(self):
        readiness = build_security_readiness()
        self.assertFalse(readiness["launch_readiness"]["ready"])
        self.assertFalse(readiness["launch_readiness"]["all_controls_verified"])

    def test_audit_events_are_append_only_at_application_layer(self):
        event = AdminAuditEvent.objects.create(
            actor=self.submitter, action="security_test.created", target_type="test",
            target_id="test-1", reason="Audit immutability test",
        )
        with self.assertRaises(DjangoValidationError):
            AdminAuditEvent.objects.filter(pk=event.pk).update(reason="mutated")
        with self.assertRaises(DjangoValidationError):
            event.delete()

    def test_newer_failed_penetration_test_overrides_an_older_passed_report(self):
        passed = PenetrationTestAssessment.objects.create(
            assessor="Independent tester", scope="Earlier complete security assessment",
            report_reference="PENTEST-OLDER-PASS", test_completed_at=timezone.now() - timedelta(days=2),
            open_findings=0, submitted_by=self.submitter,
        )
        review_penetration_test(
            assessment_id=passed.pk, reviewer=self.reviewer, approve=True,
            note="Older report independently passed",
        )
        failed = PenetrationTestAssessment.objects.create(
            assessor="Independent tester", scope="More recent follow-up assessment",
            report_reference="PENTEST-NEWER-FAIL", test_completed_at=timezone.now() - timedelta(days=1),
            open_findings=2, submitted_by=self.submitter,
        )
        review_penetration_test(
            assessment_id=failed.pk, reviewer=self.reviewer, approve=False,
            note="Two findings remain open in the latest report",
        )
        readiness = build_security_readiness()
        self.assertFalse(readiness["launch_readiness"]["ready"])
        self.assertEqual(readiness["threat_map"]["penetration_test"]["status"], "failed")
        self.assertEqual(readiness["threat_map"]["open_findings"], 2)
        self.assertEqual(readiness["threat_map"]["penetration_test"]["report_reference"], "PENTEST-NEWER-FAIL")

    def test_unverified_security_admin_cannot_review_security_evidence(self):
        from django.core.exceptions import PermissionDenied
        unverified_reviewer = User.objects.create_user(
            email="unverified-security@example.test", password="Very-Strong-Security-Password-123!"
        )
        StaffRoleAssignment.objects.create(
            user=unverified_reviewer, role=StaffRoleAssignment.Role.SECURITY_ADMIN,
            granted_by=self.submitter, reason="Unverified reviewer test",
        )
        evidence = SecurityControlEvidence.objects.create(
            document_key="securityRules", check_key="secrets_management",
            evidence_reference="SEC-UNVERIFIED-001", submitted_by=self.submitter,
        )
        with self.assertRaises(PermissionDenied):
            review_security_control(
                evidence_id=evidence.pk, reviewer=unverified_reviewer, approve=True,
                note="Reviewer email has not been verified",
            )


class IdentityVerificationReviewTests(APITestCase):
    def setUp(self):
        from apps.accounts.models import IdentityVerificationCase
        self.admin = verified(User.objects.create_superuser(email="kyc-final-admin@example.test", password="Strong-Admin-Password-123!"))
        self.reviewer = verified(User.objects.create_user(email="kyc-reviewer@example.test", password="Strong-Reviewer-Password-123!"))
        StaffRoleAssignment.objects.create(user=self.reviewer, role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER, granted_by=self.admin, reason="KYC reviewer test setup")
        self.applicant = verified(User.objects.create_user(email="kyc-applicant@example.test", password="Strong-Applicant-Password-123!"))
        self.case = IdentityVerificationCase.objects.create(user=self.applicant, applicant_type="creator", status="pending_review", evidence_reference="provider-ref-123456", policy_version="2026-12", submitted_at=timezone.now())

    def test_review_requires_independent_admin_finalization(self):
        self.client.force_login(self.reviewer)
        first = self.client.post(f"/api/v1/admin/identity-verification-cases/{self.case.pk}/review/", {"decision": "verified", "reason": "Evidence reference checked"}, format="json")
        self.assertEqual(first.status_code, 200)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "pending_finalization")
        self.client.force_login(self.admin)
        final = self.client.post(f"/api/v1/admin/identity-verification-cases/{self.case.pk}/review/", {"decision": "verified", "reason": "Independent final review complete"}, format="json")
        self.assertEqual(final.status_code, 200)
        self.case.refresh_from_db()
        self.assertEqual(self.case.status, "verified")

    def test_reviewer_cannot_finally_verify_own_case(self):
        self.client.force_login(self.reviewer)
        self.client.post(f"/api/v1/admin/identity-verification-cases/{self.case.pk}/review/", {"decision": "verified", "reason": "Evidence reference checked"}, format="json")
        final = self.client.post(f"/api/v1/admin/identity-verification-cases/{self.case.pk}/review/", {"decision": "verified", "reason": "Attempt self finalization"}, format="json")
        self.assertEqual(final.status_code, 403)


class AdminListPagingTests(APITestCase):
    def setUp(self):
        self.admin = verified(User.objects.create_superuser(
            email="paging-admin@example.test", password="Very-Strong-Admin-Password-123!"
        ))
        for n in range(30):
            User.objects.create_user(email=f"paged{n}@example.test", password="Very-Strong-User-Password-123!")
        self.client.force_login(self.admin)

    def test_users_are_paged_and_counted(self):
        data = self.client.get("/api/v1/admin/users/?page=2&page_size=25").json()
        self.assertEqual((data["count"], data["page"], data["pages"], len(data["results"])), (31, 2, 2, 6))

    def test_search_and_bad_paging_values(self):
        data = self.client.get("/api/v1/admin/users/?search=paged7@&page=abc&page_size=-4").json()
        self.assertEqual((data["count"], data["page"]), (1, 1))

    def test_user_list_query_count_does_not_grow_per_row(self):
        with CaptureQueriesContext(connection) as small:
            self.client.get("/api/v1/admin/users/?page_size=2")
        with CaptureQueriesContext(connection) as large:
            self.client.get("/api/v1/admin/users/?page_size=25")
        self.assertEqual(len(small), len(large))

    def test_every_list_endpoint_responds(self):
        for name in ("users", "creators", "campaigns", "organizations", "payments", "refunds",
                     "payouts", "reports", "audit-logs", "support", "feedback"):
            response = self.client.get(f"/api/v1/admin/{name}/?search=x&page=3&status=")
            self.assertEqual(response.status_code, 200, name)
