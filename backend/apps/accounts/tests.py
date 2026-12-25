import re
from urllib.parse import parse_qs, urlparse

from django.contrib.auth import get_user_model
from django.contrib.sessions.backends.db import SessionStore
from django.contrib.sessions.models import Session
from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient, APITestCase

from .models import EmailVerificationToken, StaffRoleAssignment
from .permissions import user_has_staff_role
from .product_roles import product_role_for_staff_grants
from .session_management import public_session_id
from apps.organizations.models import Organization, OrganizationAuditEvent, OrganizationMembership

User = get_user_model()
PASSWORD = "Bridge-Strong-Test-Password-2026!"


def extract_verification_code(message):
    match = re.search(r"verification code is:\s*(\d{6})", message, re.IGNORECASE)
    if not match:
        raise AssertionError("Expected a six-digit verification code in the email body.")
    return match.group(1)


def extract_link_parameter(message, name):
    match = re.search(r"https?://[^\s]+", message)
    if not match:
        raise AssertionError("Expected an action link in the email body.")
    query = urlparse(match.group(0)).query
    return parse_qs(query)[name][0]


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class UserModelTests(TestCase):
    def test_create_user_normalizes_email_and_hashes_password(self):
        user = User.objects.create_user(email=" Founder@Example.com ", password=PASSWORD)
        self.assertEqual(user.email, "founder@example.com")
        self.assertNotEqual(user.password, PASSWORD)
        self.assertTrue(user.check_password(PASSWORD))
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertIsNone(user.email_verified_at)

    def test_user_without_password_gets_unusable_password(self):
        user = User.objects.create_user(email="invited@example.com")
        self.assertFalse(user.has_usable_password())


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class AuthenticationFlowTests(APITestCase):
    def register_and_verify(self, email="founder@example.com"):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/v1/auth/register/",
                {"email": email, "display_name": "Founder", "password": PASSWORD},
                format="json",
            )
        self.assertEqual(response.status_code, 201)
        user = User.objects.get(email=email)
        self.assertIsNone(user.email_verified_at)
        raw_token = extract_verification_code(mail.outbox[-1].body)
        verify_response = self.client.post(
            "/api/v1/auth/verify-email/", {"email": email, "token": raw_token}, format="json"
        )
        self.assertEqual(verify_response.status_code, 200)
        user.refresh_from_db()
        self.assertIsNotNone(user.email_verified_at)
        return user

    def test_register_requires_email_verification_before_login(self):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                "/api/v1/auth/register/",
                {"email": "founder@example.com", "display_name": "Founder", "password": PASSWORD},
                format="json",
            )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(len(mail.outbox), 1)
        user = User.objects.get(email="founder@example.com")
        self.assertIsNone(user.email_verified_at)
        self.assertEqual(
            EmailVerificationToken.objects.filter(user=user).count(), 1
        )
        login = self.client.post(
            "/api/v1/auth/login/", {"email": user.email, "password": PASSWORD}, format="json"
        )
        self.assertEqual(login.status_code, 403)

    def test_verification_email_contains_six_digit_code_not_a_link(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(
                "/api/v1/auth/register/",
                {"email": "route-check@example.com", "password": PASSWORD},
                format="json",
            )
        code = extract_verification_code(mail.outbox[-1].body)
        self.assertRegex(code, r"^\d{6}$")
        self.assertNotRegex(mail.outbox[-1].body, r"https?://")

    def test_verification_rejects_non_six_digit_codes(self):
        response = self.client.post(
            "/api/v1/auth/verify-email/", {"email": "a@example.com", "token": "not-a-code"}, format="json"
        )
        self.assertEqual(response.status_code, 400)

    def test_verification_token_is_hashed_and_one_time(self):
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(
                "/api/v1/auth/register/",
                {"email": "founder@example.com", "password": PASSWORD},
                format="json",
            )
        user = User.objects.get(email="founder@example.com")
        raw_token = extract_verification_code(mail.outbox[-1].body)
        stored = EmailVerificationToken.objects.get(user=user)
        self.assertNotEqual(stored.token_hash, raw_token)
        self.assertEqual(len(stored.token_hash), 64)
        verified = self.client.post(
            "/api/v1/auth/verify-email/", {"email": "founder@example.com", "token": raw_token}, format="json"
        )
        self.assertEqual(verified.status_code, 200)
        self.assertEqual(verified.data["user"]["email"], user.email)
        self.assertIn("sessionid", self.client.cookies)
        self.assertEqual(self.client.get("/api/v1/auth/me/").data["user"]["email"], user.email)
        self.assertEqual(
            self.client.post("/api/v1/auth/verify-email/", {"email": "founder@example.com", "token": raw_token}, format="json").status_code,
            400,
        )

    def test_login_current_user_profile_and_logout_use_server_session(self):
        user = self.register_and_verify()
        login = self.client.post(
            "/api/v1/auth/login/", {"email": user.email, "password": PASSWORD}, format="json"
        )
        self.assertEqual(login.status_code, 200)
        self.assertIn("sessionid", self.client.cookies)
        me = self.client.get("/api/v1/auth/me/")
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.data["user"]["email"], user.email)
        update = self.client.patch("/api/v1/auth/me/", {"display_name": "Updated"}, format="json")
        self.assertEqual(update.status_code, 200)
        self.assertEqual(update.data["user"]["display_name"], "Updated")
        logout = self.client.post("/api/v1/auth/logout/", {}, format="json")
        self.assertEqual(logout.status_code, 200)
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 403)

    def test_profile_endpoint_does_not_accept_privilege_or_email_changes(self):
        user = self.register_and_verify()
        self.client.force_authenticate(user=user)
        response = self.client.patch(
            "/api/v1/auth/me/", {"email": "attacker@example.com", "is_staff": True}, format="json"
        )
        # Privilege and unknown fields are rejected, not silently ignored.
        self.assertEqual(response.status_code, 400)
        user.refresh_from_db()
        self.assertEqual(user.email, "founder@example.com")
        self.assertFalse(user.is_staff)

    def test_password_reset_is_generic_and_token_becomes_invalid_after_use(self):
        user = self.register_and_verify()
        response = self.client.post(
            "/api/v1/auth/password/reset/request/", {"email": user.email}, format="json"
        )
        self.assertEqual(response.status_code, 202)
        reset_body = mail.outbox[-1].body
        self.assertIn("\n\n", reset_body)
        self.assertNotIn(r"\n", reset_body)
        reset_link = re.search(r"https?://[^\s]+", reset_body).group(0)
        self.assertTrue(urlparse(reset_link).path == "/reset-password" and urlparse(reset_link).query)
        uid = extract_link_parameter(mail.outbox[-1].body, "uid")
        token = extract_link_parameter(mail.outbox[-1].body, "token")
        result = self.client.post(
            "/api/v1/auth/password/reset/confirm/",
            {"uid": uid, "token": token, "new_password": "Another-Long-Password-2026!"},
            format="json",
        )
        self.assertEqual(result.status_code, 200, result.data)
        user.refresh_from_db()
        self.assertTrue(user.check_password("Another-Long-Password-2026!"))
        replay = self.client.post(
            "/api/v1/auth/password/reset/confirm/",
            {"uid": uid, "token": token, "new_password": "Different-Password-2026!"},
            format="json",
        )
        self.assertEqual(replay.status_code, 400)

    def test_deactivation_requires_owner_to_transfer_org_first(self):
        user = self.register_and_verify()
        org = Organization.objects.create(
            name="Founder Org", slug="founder-org", organization_type="community_group", created_by=user
        )
        OrganizationMembership.objects.create(
            organization=org, user=user, role=OrganizationMembership.Role.OWNER
        )
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/v1/auth/deactivate/", {"current_password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, 400)
        user.refresh_from_db()
        self.assertTrue(user.is_active)

    def test_deactivation_removes_non_owner_org_membership_and_audits_it(self):
        user = self.register_and_verify()
        owner = User.objects.create_user(email="owner@example.com", password=PASSWORD)
        org = Organization.objects.create(
            name="Member Org", slug="member-org", organization_type="community_group", created_by=owner
        )
        membership = OrganizationMembership.objects.create(
            organization=org, user=user, role=OrganizationMembership.Role.MEMBER
        )
        self.client.force_authenticate(user=user)
        response = self.client.post(
            "/api/v1/auth/deactivate/", {"current_password": PASSWORD}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        membership.refresh_from_db()
        self.assertFalse(user.is_active)
        self.assertEqual(membership.status, OrganizationMembership.Status.REMOVED)
        self.assertTrue(OrganizationAuditEvent.objects.filter(
            organization=org,
            subject_user=user,
            action=OrganizationAuditEvent.Action.MEMBER_REMOVED,
        ).exists())

    def test_csrf_bootstrap_returns_token_and_login_rejects_missing_csrf(self):
        csrf_client = APIClient(enforce_csrf_checks=True)
        csrf_response = csrf_client.get("/api/v1/auth/csrf/")
        self.assertEqual(csrf_response.status_code, 200)
        self.assertIn("csrfToken", csrf_response.data)
        blocked = csrf_client.post(
            "/api/v1/auth/login/", {"email": "nobody@example.com", "password": PASSWORD}, format="json"
        )
        self.assertEqual(blocked.status_code, 403)
        allowed = csrf_client.post(
            "/api/v1/auth/login/",
            {"email": "nobody@example.com", "password": PASSWORD},
            format="json",
            HTTP_X_CSRFTOKEN=csrf_response.data["csrfToken"],
        )
        # The request reached credential validation (400), rather than failing CSRF (403).
        self.assertEqual(allowed.status_code, 400)


class StaffRoleSerializerTests(APITestCase):
    def test_current_user_response_exposes_only_active_staff_roles(self):
        user = User.objects.create_user(email="staff-api@example.com", password=PASSWORD)
        grantor = User.objects.create_user(email="grantor-api@example.com", password=PASSWORD)
        active = StaffRoleAssignment.objects.create(
            user=user,
            role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER,
            granted_by=grantor,
            reason="Test role exposure",
        )
        revoked = StaffRoleAssignment.objects.create(
            user=user,
            role=StaffRoleAssignment.Role.SUPPORT,
            granted_by=grantor,
            reason="Test revoked role",
            revoked_at=timezone.now(),
            revoked_by=grantor,
        )
        self.client.force_authenticate(user=user)
        response = self.client.get("/api/v1/auth/me/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["user"]["roles"], [StaffRoleAssignment.Role.VERIFICATION_REVIEWER])
        self.assertNotIn(revoked.role, response.data["user"]["roles"])


class StaffRoleAssignmentTests(TestCase):
    def test_staff_capability_is_active_only_and_does_not_require_superuser_flag(self):
        staff_user = User.objects.create_user(email="reviewer@example.com", password=PASSWORD)
        grantor = User.objects.create_superuser(email="root@example.com", password=PASSWORD)
        grant = StaffRoleAssignment.objects.create(
            user=staff_user,
            role=StaffRoleAssignment.Role.VERIFICATION_REVIEWER,
            granted_by=grantor,
            reason="Assigned to review submitted evidence.",
        )
        self.assertTrue(user_has_staff_role(staff_user, StaffRoleAssignment.Role.VERIFICATION_REVIEWER))
        self.assertFalse(staff_user.is_superuser)
        grant.revoked_at = timezone.now()
        grant.revoked_by = grantor
        grant.save(update_fields=("revoked_at", "revoked_by"))
        self.assertFalse(user_has_staff_role(staff_user, StaffRoleAssignment.Role.VERIFICATION_REVIEWER))


class AccountSessionManagementTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="sessions@example.com", password=PASSWORD)
        self.user.email_verified_at = timezone.now()
        self.user.save(update_fields=["email_verified_at"])
        self.other_user = User.objects.create_user(email="other-sessions@example.com", password=PASSWORD)
        self.other_user.email_verified_at = timezone.now()
        self.other_user.save(update_fields=["email_verified_at"])
        self.assertTrue(self.client.login(email=self.user.email, password=PASSWORD))

    @staticmethod
    def create_session_for(user):
        session = SessionStore()
        session["_auth_user_id"] = str(user.pk)
        session["_auth_user_backend"] = "django.contrib.auth.backends.ModelBackend"
        session["_auth_user_hash"] = user.get_session_auth_hash()
        session.set_expiry(3600)
        session.create()
        return session.session_key

    def test_session_list_contains_only_this_user_and_never_raw_session_keys(self):
        own_other_key = self.create_session_for(self.user)
        foreign_key = self.create_session_for(self.other_user)
        response = self.client.get("/api/v1/auth/sessions/")
        self.assertEqual(response.status_code, 200)
        sessions = response.data["sessions"]
        ids = {item["id"] for item in sessions}
        current_key = self.client.cookies["sessionid"].value
        self.assertEqual(len(sessions), 2)
        self.assertIn(public_session_id(current_key), ids)
        self.assertIn(public_session_id(own_other_key), ids)
        self.assertNotIn(public_session_id(foreign_key), ids)
        self.assertTrue(all(len(item["id"]) == 64 for item in sessions))
        self.assertTrue(all("session_key" not in item for item in sessions))
        self.assertTrue(any(item["is_current"] for item in sessions))

    def test_user_can_revoke_another_own_session_without_losing_current_session(self):
        other_key = self.create_session_for(self.user)
        response = self.client.delete(f"/api/v1/auth/sessions/{public_session_id(other_key)}/")
        self.assertEqual(response.status_code, 204)
        self.assertFalse(Session.objects.filter(session_key=other_key).exists())
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 200)

    def test_user_cannot_revoke_another_users_session(self):
        foreign_key = self.create_session_for(self.other_user)
        response = self.client.delete(f"/api/v1/auth/sessions/{public_session_id(foreign_key)}/")
        self.assertEqual(response.status_code, 404)
        self.assertTrue(Session.objects.filter(session_key=foreign_key).exists())

    def test_current_session_must_be_ended_with_logout_not_remote_revoke(self):
        current_key = self.client.cookies["sessionid"].value
        response = self.client.delete(f"/api/v1/auth/sessions/{public_session_id(current_key)}/")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/api/v1/auth/me/").status_code, 200)

    def test_unauthenticated_users_cannot_list_or_revoke_sessions(self):
        client = APIClient()
        self.assertEqual(client.get("/api/v1/auth/sessions/").status_code, 403)
        self.assertEqual(client.delete("/api/v1/auth/sessions/" + ("a" * 64) + "/").status_code, 403)


class ProfileAndAvatarTests(APITestCase):
    PNG = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR" + b"\x00" * 40)

    def setUp(self):
        self.user = User.objects.create_user(email="pic@example.com", password=PASSWORD)
        self.user.email_verified_at = timezone.now()
        self.user.save()
        self.client.force_login(self.user)

    def test_profile_fields_update_and_website_scheme_is_checked(self):
        ok = self.client.patch("/api/v1/auth/me/", {"bio": " Builder ", "location": "Pokhara", "website": "https://example.com"}, format="json")
        self.assertEqual(ok.status_code, 200)
        self.assertEqual(ok.json()["user"]["bio"], "Builder")
        bad = self.client.patch("/api/v1/auth/me/", {"website": "javascript:alert(1)"}, format="json")
        self.assertEqual(bad.status_code, 400)

    def test_avatar_upload_serve_replace_and_remove(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        up = self.client.post("/api/v1/auth/avatar/", {"file": SimpleUploadedFile("a.png", self.PNG, content_type="image/png")}, format="multipart")
        self.assertEqual(up.status_code, 201, up.content)
        url = up.json()["user"]["avatar_url"]
        self.assertTrue(url.startswith(f"/api/v1/auth/avatar/{self.user.pk}/"))
        anon = APIClient().get(url.split("?")[0])
        self.assertEqual(anon.status_code, 200)
        self.assertEqual(anon["Content-Type"], "image/png")
        self.assertEqual(anon["X-Content-Type-Options"], "nosniff")
        gone = self.client.delete("/api/v1/auth/avatar/")
        self.assertIsNone(gone.json()["user"]["avatar_url"])
        self.assertEqual(APIClient().get(url.split("?")[0]).status_code, 404)

    def test_avatar_rejects_non_images_and_oversize(self):
        from django.core.files.uploadedfile import SimpleUploadedFile
        bad = self.client.post("/api/v1/auth/avatar/", {"file": SimpleUploadedFile("a.png", b"<script>alert(1)</script>", content_type="image/png")}, format="multipart")
        self.assertEqual(bad.status_code, 400)
        big = self.client.post("/api/v1/auth/avatar/", {"file": SimpleUploadedFile("a.png", self.PNG + b"0" * (2 * 1024 * 1024), content_type="image/png")}, format="multipart")
        self.assertEqual(big.status_code, 400)

    def test_avatar_requires_login(self):
        self.assertIn(APIClient().post("/api/v1/auth/avatar/").status_code, (401, 403))


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class RegistrationHardeningTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()

    def register(self, **kw):
        data = {"email": "new.person@example.com", "display_name": "New Person", "password": PASSWORD}
        data.update(kw)
        return self.client.post("/api/v1/auth/register/", data, format="json")

    def test_register_reports_real_delivery_and_sends_html_with_code(self):
        r = self.register()
        self.assertEqual(r.status_code, 201)
        self.assertEqual(r.data["delivery"]["status"], "console")  # locmem is not a real SMTP channel
        msg = mail.outbox[-1]
        self.assertEqual(msg.alternatives[0][1], "text/html")
        code = extract_verification_code(msg.body)
        self.assertIn(code, msg.alternatives[0][0])

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend")
    def test_failed_delivery_is_reported_and_account_rolled_back(self):
        import smtplib
        from unittest import mock
        with mock.patch("django.core.mail.EmailMultiAlternatives.send", side_effect=smtplib.SMTPConnectError(421, "down")):
            r = self.register()
        self.assertEqual(r.status_code, 502)
        self.assertEqual(r.data["code"], "email_delivery_failed")
        self.assertFalse(User.objects.filter(email="new.person@example.com").exists())

    def test_duplicate_email_and_name_are_reported(self):
        self.assertEqual(self.register().status_code, 201)
        again = self.register(display_name="Other Person")
        self.assertEqual(again.status_code, 409)
        self.assertEqual(again.data["code"], "email_unverified")
        name = self.register(email="second@example.com")
        self.assertEqual(name.status_code, 400)
        self.assertIn("display_name", name.data)

    def test_disposable_reserved_and_weak_inputs_rejected(self):
        self.assertIn("email", self.register(email="x@mailinator.com").data)
        self.assertIn("display_name", self.register(display_name="Admin").data)
        self.assertIn("password", self.register(password="newperson12345").data)

    def test_availability_endpoint(self):
        self.register()
        r = self.client.get("/api/v1/auth/availability/", {"email": "new.person@example.com", "display_name": "new person"})
        self.assertFalse(r.data["email"]["available"])
        self.assertFalse(r.data["display_name"]["available"])
        ok = self.client.get("/api/v1/auth/availability/", {"email": "free@example.com", "display_name": "Free Name"})
        self.assertTrue(ok.data["email"]["available"] and ok.data["display_name"]["available"])

    def test_wrong_codes_lock_out_then_resend_recovers(self):
        self.register()
        for _ in range(4):
            self.assertEqual(self.client.post("/api/v1/auth/verify-email/", {"email": "new.person@example.com", "token": "000000"}, format="json").status_code, 400)
        locked = self.client.post("/api/v1/auth/verify-email/", {"email": "new.person@example.com", "token": "000000"}, format="json")
        self.assertEqual(locked.status_code, 429)
        from django.core.cache import cache
        cache.delete(f"resend-cooldown:{User.objects.get(email='new.person@example.com').pk}")
        self.assertEqual(self.client.post("/api/v1/auth/resend-verification/", {"email": "new.person@example.com"}, format="json").status_code, 200)
        code = extract_verification_code(mail.outbox[-1].body)
        ok = self.client.post("/api/v1/auth/verify-email/", {"email": "new.person@example.com", "token": code}, format="json")
        self.assertEqual(ok.status_code, 200)

    def test_resend_cooldown_and_unknown_account(self):
        self.register()
        first = self.client.post("/api/v1/auth/resend-verification/", {"email": "new.person@example.com"}, format="json")
        self.assertEqual(first.status_code, 200)
        self.assertEqual(self.client.post("/api/v1/auth/resend-verification/", {"email": "new.person@example.com"}, format="json").status_code, 429)
        self.assertEqual(self.client.post("/api/v1/auth/resend-verification/", {"email": "nobody@example.com"}, format="json").status_code, 404)


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class PasswordResetHonestyTests(APITestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.user = User.objects.create_user(email="reset.me@example.com", password=PASSWORD)
        self.user.email_verified_at = timezone.now()
        self.user.save()

    def test_unknown_account_cooldown_and_delivery_report(self):
        url = "/api/v1/auth/password/reset/request/"
        self.assertEqual(self.client.post(url, {"email": "nobody@example.com"}, format="json").status_code, 404)
        first = self.client.post(url, {"email": "reset.me@example.com"}, format="json")
        self.assertEqual(first.status_code, 202)
        self.assertEqual(first.data["delivery"]["status"], "console")
        self.assertEqual(self.client.post(url, {"email": "reset.me@example.com"}, format="json").status_code, 429)

    @override_settings(EMAIL_BACKEND="django.core.mail.backends.smtp.EmailBackend")
    def test_failed_delivery_is_reported(self):
        import smtplib
        from unittest import mock
        with mock.patch("django.core.mail.EmailMultiAlternatives.send", side_effect=smtplib.SMTPAuthenticationError(535, b"bad")):
            r = self.client.post("/api/v1/auth/password/reset/request/", {"email": "reset.me@example.com"}, format="json")
        self.assertEqual(r.status_code, 502)

    def test_admin_command_creates_working_administrator(self):
        from django.core.management import call_command
        call_command("create_admin", email="boss@example.com", password="Correct-Horse-Battery-2026!")
        boss = User.objects.get(email="boss@example.com")
        self.assertTrue(boss.is_staff and boss.is_superuser and boss.email_verified_at)
        self.assertTrue(boss.staff_role_assignments.filter(role="administrator", revoked_at__isnull=True).exists())


class ProductRoleMappingTests(TestCase):
    def test_product_staff_roles_map_to_existing_audited_capabilities(self):
        self.assertEqual(
            product_role_for_staff_grants({StaffRoleAssignment.Role.VERIFICATION_REVIEWER, StaffRoleAssignment.Role.FINANCE_REVIEWER}),
            ["reviewer", "finance_admin"],
        )

    def test_unrelated_staff_roles_do_not_become_super_admin(self):
        self.assertEqual(product_role_for_staff_grants({StaffRoleAssignment.Role.MODERATOR}), [])


@override_settings(KYC_PROVIDER_ENABLED=True)
class IdentityVerificationSubmissionTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="kyc-user@example.test", password=PASSWORD)
        self.user.email_verified_at = timezone.now()
        self.user.save(update_fields=("email_verified_at",))
        self.client.force_login(self.user)

    def test_submission_requires_declaration_and_opaque_evidence_reference(self):
        response = self.client.post("/api/v1/auth/me/verification-cases/", {
            "applicant_type": "creator", "evidence_reference": "provider-ref-123456",
            "policy_version": "2026-12", "declaration_accepted": False,
        }, format="json")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.client.get("/api/v1/auth/me/verification-cases/").data, [])

    def test_creator_and_investor_cases_are_separate_and_pending(self):
        payload = {"evidence_reference": "provider-ref-123456", "policy_version": "2026-12", "declaration_accepted": True}
        creator = self.client.post("/api/v1/auth/me/verification-cases/", {**payload, "applicant_type": "creator"}, format="json")
        investor = self.client.post("/api/v1/auth/me/verification-cases/", {**payload, "applicant_type": "investor"}, format="json")
        self.assertEqual(creator.status_code, 202)
        self.assertEqual(investor.status_code, 202)
        self.assertEqual({row["applicant_type"] for row in self.client.get("/api/v1/auth/me/verification-cases/").data}, {"creator", "investor"})


class IdentityVerificationFeatureFlagTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email="signed-in-investor@example.test",
            password=PASSWORD,
        )
        self.user.email_verified_at = timezone.now()
        self.user.save(update_fields=("email_verified_at",))

    def test_investor_verification_status_is_scoped_to_the_signed_in_user(self):
        from .models import IdentityVerificationCase
        other = User.objects.create_user(email="other-investor@example.test", password=PASSWORD)
        other.email_verified_at = timezone.now()
        other.save(update_fields=("email_verified_at",))
        IdentityVerificationCase.objects.create(
            user=other, applicant_type="investor", status="pending_review",
            evidence_reference="provider-ref-other-123", policy_version="2026-12",
            submitted_at=timezone.now(),
        )
        self.client.force_login(self.user)
        response = self.client.get("/api/v1/auth/me/verification-cases/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data, [])

    def test_investor_can_see_only_their_own_verification_case(self):
        from .models import IdentityVerificationCase
        own_case = IdentityVerificationCase.objects.create(
            user=self.user,
            applicant_type="investor",
            status="pending_review",
            evidence_reference="provider-ref-own-123456",
            policy_version="2026-12",
            submitted_at=timezone.now(),
        )
        IdentityVerificationCase.objects.create(
            user=User.objects.create_user(email="another-investor@example.test", password=PASSWORD),
            applicant_type="investor",
            status="pending_review",
            evidence_reference="provider-ref-other-654321",
            policy_version="2026-12",
            submitted_at=timezone.now(),
        )
        self.client.force_login(self.user)

        response = self.client.get("/api/v1/auth/me/verification-cases/")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(len(response.data), 1)
        self.assertEqual(str(response.data[0]["id"]), str(own_case.id))

    def test_submission_is_disabled_until_provider_is_configured(self):
        from django.test import override_settings
        user = User.objects.create_user(email="kyc-disabled@example.test", password=PASSWORD)
        user.email_verified_at = timezone.now()
        user.save(update_fields=("email_verified_at",))
        self.client.force_login(user)
        with override_settings(KYC_PROVIDER_ENABLED=False):
            response = self.client.post("/api/v1/auth/me/verification-cases/", {
                "applicant_type": "creator", "evidence_reference": "provider-ref-123456",
                "policy_version": "2026-12", "declaration_accepted": True,
            }, format="json")
        self.assertEqual(response.status_code, 503)
