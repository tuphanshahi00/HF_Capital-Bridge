from __future__ import annotations

import time
import logging

from django.conf import settings
from django.core.cache import cache
from django.contrib.auth import authenticate, get_user_model, logout as django_logout
from django.contrib.auth.password_validation import validate_password
from django.db import IntegrityError, transaction
from django.http import FileResponse
from django.middleware.csrf import get_token
from django.utils import timezone
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect, ensure_csrf_cookie
from rest_framework import serializers, status
from rest_framework.exceptions import NotFound, ValidationError
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

logger = logging.getLogger(__name__)

from apps.campaigns.uploads import inspect_campaign_upload

from .models import EmailVerificationToken
from .permissions import IsEmailVerified
from .serializers import (
    DeactivateAccountSerializer,
    LoginSerializer,
    PasswordChangeSerializer,
    PasswordResetConfirmSerializer,
    PasswordResetRequestSerializer,
    ProfileUpdateSerializer,
    PublicUserSerializer,
    RegistrationSerializer,
    TokenSerializer,
)
from .serializers import check_display_name, check_email_address
from .tokens import (
    RESEND_COOLDOWN_SECONDS,
    EmailDeliveryError,
    consume_email_verification,
    issue_email_verification,
    issue_password_reset,
    reset_verify_attempts,
)
from .session_management import SessionManagementUnavailable, list_active_user_sessions, revoke_user_session

User = get_user_model()


@method_decorator(ensure_csrf_cookie, name="dispatch")
class CsrfBootstrapView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        return Response({"csrfToken": get_token(request._request)})


def _delivery_payload(report: dict) -> dict:
    """Describe delivery truthfully: console mode prints the code in the backend log and sends nothing."""
    if report["channel"] == "smtp":
        return {"status": "accepted", "to": report["to"], "message": f"The mail server accepted the message for {report['to']}. Check your inbox and spam folder."}
    return {
        "status": "console",
        "to": report["to"],
        "message": "This server is not configured to send real email, so nothing was delivered to your inbox. The code was printed in the backend console.",
    }


def _delivery_failed(exc: EmailDeliveryError) -> Response:
    body = {"code": "email_delivery_failed", "detail": exc.reason}
    if settings.DEBUG and exc.technical:
        body["debug"] = exc.technical
    return Response(body, status=status.HTTP_502_BAD_GATEWAY)


@method_decorator(csrf_protect, name="dispatch")
class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "register"

    def post(self, request):
        serializer = RegistrationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        email = data["email"]
        existing = User.objects.filter(email=email).first()
        if existing is not None:
            if existing.email_verified_at is None and existing.is_active:
                return Response(
                    {"code": "email_unverified", "email": ["This email is registered but not verified yet."],
                     "detail": "This email is registered but not verified yet. Request a new code to finish."},
                    status=status.HTTP_409_CONFLICT,
                )
            return Response(
                {"code": "email_exists", "email": ["An account with this email already exists. Sign in instead."],
                 "detail": "An account with this email already exists."},
                status=status.HTTP_409_CONFLICT,
            )
        try:
            with transaction.atomic():
                user = User.objects.create_user(email=email, password=data["password"], display_name=data.get("display_name", ""))
                report = issue_email_verification(user)
        except EmailDeliveryError as exc:
            return _delivery_failed(exc)  # the account was rolled back, so the person can simply try again
        except IntegrityError:
            return Response(
                {"code": "email_exists", "email": ["An account with this email already exists. Sign in instead."], "detail": "An account with this email already exists."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response({"detail": "Verification code sent.", "delivery": _delivery_payload(report)}, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class VerifyEmailView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "email_verification_attempt"

    def post(self, request):
        serializer = TokenSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user, outcome = consume_email_verification(serializer.validated_data["email"], serializer.validated_data["token"])
        if outcome == "locked":
            return Response(
                {"code": "too_many_attempts", "detail": "Too many wrong codes. Request a new code to continue."},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )
        if user is None:
            return Response(
                {"code": "invalid_code", "detail": "That code is wrong or has expired. Check it and try again, or request a new one."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        from django.contrib.auth import login as django_login

        django_login(request._request, user)
        return Response({"detail": "Email verified successfully.", "user": PublicUserSerializer(user).data})


@method_decorator(csrf_protect, name="dispatch")
class ResendVerificationView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "email_verification"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"]
        user = User.objects.filter(email=email, is_active=True).first()
        if user is None:
            return Response({"code": "no_account", "detail": "No account uses this email. Create one first."}, status=status.HTTP_404_NOT_FOUND)
        if user.email_verified_at is not None:
            return Response({"code": "already_verified", "detail": "This email is already verified. Sign in instead."}, status=status.HTTP_409_CONFLICT)
        key = f"resend-cooldown:{user.pk}"
        wait = cache.get(key)
        if wait:
            left = max(1, int(wait - time.time()))
            return Response({"code": "cooldown", "detail": f"Please wait {left}s before requesting another code.", "retry_after": left}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        try:
            report = issue_email_verification(user)
        except EmailDeliveryError as exc:
            return _delivery_failed(exc)
        cache.set(key, time.time() + RESEND_COOLDOWN_SECONDS, timeout=RESEND_COOLDOWN_SECONDS)
        reset_verify_attempts(user)
        return Response({"detail": "A new code was sent.", "delivery": _delivery_payload(report), "retry_after": RESEND_COOLDOWN_SECONDS}, status=status.HTTP_200_OK)


class AvailabilityView(APIView):
    """Live "is this email / name free?" check used by the sign-up form. Deliberately reveals availability."""

    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "availability"

    def get(self, request):
        out = {}
        email = (request.query_params.get("email") or "").strip().lower()
        name = request.query_params.get("display_name")
        if email:
            try:
                serializers.EmailField(max_length=254).run_validation(email)
                check_email_address(email)
                existing = User.objects.filter(email=email).only("email_verified_at").first()
                if existing is None:
                    out["email"] = {"available": True}
                elif existing.email_verified_at is None:
                    out["email"] = {"available": False, "code": "email_unverified", "message": "Registered but not verified. You can request a new code."}
                else:
                    out["email"] = {"available": False, "code": "email_exists", "message": "An account with this email already exists."}
            except serializers.ValidationError as exc:
                out["email"] = {"available": False, "code": "invalid", "message": " ".join(str(m) for m in exc.detail)}
        if name:
            try:
                check_display_name(name)
                out["display_name"] = {"available": True}
            except serializers.ValidationError as exc:
                out["display_name"] = {"available": False, "code": "invalid", "message": " ".join(str(m) for m in exc.detail)}
        return Response(out)


@method_decorator(csrf_protect, name="dispatch")
class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = authenticate(
            request=request._request,
            email=serializer.validated_data["email"],
            password=serializer.validated_data["password"],
        )
        if user is None or not user.is_active:
            return Response({"detail": "Email or password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
        if user.email_verified_at is None:
            return Response(
                {"detail": "Verify your email address before signing in."},
                status=status.HTTP_403_FORBIDDEN,
            )
        from django.contrib.auth import login as django_login

        django_login(request._request, user)
        return Response({"user": PublicUserSerializer(user).data})


@method_decorator(csrf_protect, name="dispatch")
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        django_logout(request._request)
        return Response({"detail": "You have been signed out."})


class CurrentUserView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response({"user": PublicUserSerializer(request.user).data})

    def patch(self, request):
        serializer = ProfileUpdateSerializer(request.user, data=request.data, partial=True)
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return Response({"user": PublicUserSerializer(request.user).data})


class ActiveSessionsView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        try:
            sessions = list_active_user_sessions(request.user, request.session.session_key)
        except SessionManagementUnavailable as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_501_NOT_IMPLEMENTED)
        return Response({"sessions": sessions})


@method_decorator(csrf_protect, name="dispatch")
class RevokeSessionView(APIView):
    permission_classes = [IsAuthenticated]

    def delete(self, request, session_id):
        try:
            result = revoke_user_session(request.user, session_id, request.session.session_key)
        except SessionManagementUnavailable as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_501_NOT_IMPLEMENTED)
        if result == "current":
            return Response(
                {"detail": "Use sign out to end the session on this device."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if result != "revoked":
            return Response({"detail": "Session not found."}, status=status.HTTP_404_NOT_FOUND)
        return Response(status=status.HTTP_204_NO_CONTENT)


@method_decorator(csrf_protect, name="dispatch")
class PasswordChangeView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]

    def post(self, request):
        serializer = PasswordChangeSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
        request.user.set_password(serializer.validated_data["new_password"])
        request.user.save(update_fields=["password"])
        # Revoke this session too; all other sessions are invalidated by Django's auth hash.
        django_logout(request._request)
        return Response({"detail": "Password changed. Please sign in again."})


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetRequestView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = PasswordResetRequestSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = User.objects.filter(email=serializer.validated_data["email"], is_active=True).first()
        if user is None:
            return Response({"code": "no_account", "detail": "No account uses this email address."}, status=status.HTTP_404_NOT_FOUND)
        key = f"reset-cooldown:{user.pk}"
        until = cache.get(key)
        if until:
            left = max(1, int(until - time.time()))
            return Response({"code": "cooldown", "detail": f"A reset link was just sent. You can request another in {left}s.", "retry_after": left}, status=status.HTTP_429_TOO_MANY_REQUESTS)
        try:
            report = issue_password_reset(user)
        except EmailDeliveryError as exc:
            return _delivery_failed(exc)
        cache.set(key, time.time() + RESEND_COOLDOWN_SECONDS, timeout=RESEND_COOLDOWN_SECONDS)
        delivery = _delivery_payload(report)
        if report["channel"] == "console":
            delivery["message"] = "This server is not configured to send real email, so no reset link reached your inbox. The link was printed in the backend console."
        return Response({"detail": "Reset link sent.", "delivery": delivery, "retry_after": RESEND_COOLDOWN_SECONDS}, status=status.HTTP_202_ACCEPTED)


@method_decorator(csrf_protect, name="dispatch")
class PasswordResetConfirmView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "password_reset"

    def post(self, request):
        serializer = PasswordResetConfirmSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data["user"]
        user.set_password(serializer.validated_data["new_password"])
        user.save(update_fields=["password"])
        EmailVerificationToken.objects.filter(user=user).delete()
        return Response({"detail": "Password reset complete. Please sign in with your new password."})


@method_decorator(csrf_protect, name="dispatch")
class DeactivateAccountView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        serializer = DeactivateAccountSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        if not request.user.check_password(serializer.validated_data["current_password"]):
            return Response({"detail": "Current password is incorrect."}, status=status.HTTP_400_BAD_REQUEST)
        from apps.organizations.models import (
            OrganizationAuditEvent,
            OrganizationMembership,
        )

        with transaction.atomic():
            memberships = list(
                OrganizationMembership.objects.select_for_update(of=("self",))
                .select_related("organization")
                .filter(user=request.user, status=OrganizationMembership.Status.ACTIVE)
            )
            if any(item.role == OrganizationMembership.Role.OWNER for item in memberships):
                return Response(
                    {"detail": "Transfer organization ownership before deactivating this account."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
            for membership in memberships:
                previous_role = membership.role
                membership.status = OrganizationMembership.Status.REMOVED
                membership.save(update_fields=("status", "updated_at"))
                OrganizationAuditEvent.objects.create(
                    organization=membership.organization,
                    actor=request.user,
                    subject_user=request.user,
                    action=OrganizationAuditEvent.Action.MEMBER_REMOVED,
                    previous_role=previous_role,
                    reason="Membership closed because the account was deactivated.",
                )
            request.user.is_active = False
            request.user.save(update_fields=["is_active"])
        django_logout(request._request)
        return Response({"detail": "Account deactivated. Organization access was closed; financial and audit records are retained."})


AVATAR_MAX_BYTES = 2 * 1024 * 1024


class AvatarView(APIView):
    """Upload or remove the signed-in user's profile picture."""

    permission_classes = [IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_throttles(self):
        self.throttle_scope = "avatar_upload"
        return [ScopedRateThrottle()]

    def post(self, request):
        upload = request.FILES.get("file")
        if upload is not None and upload.size > AVATAR_MAX_BYTES:
            raise ValidationError({"file": ["Profile pictures can be up to 2 MB."]})
        info = inspect_campaign_upload(upload, purpose="image")
        user = request.user
        previous = user.avatar.name if user.avatar else ""
        user.avatar = upload
        user.avatar_mime_type = info["mime_type"]
        user.avatar_updated_at = timezone.now()
        user.save(update_fields=["avatar", "avatar_mime_type", "avatar_updated_at"])
        if previous and previous != user.avatar.name:
            try:
                user.avatar.storage.delete(previous)
            except OSError:
                # The database now points at the new avatar. A stale old file is
                # preferable to failing the successful profile update on Windows
                # when an antivirus/indexer temporarily holds the file open.
                logger.warning("Could not remove replaced avatar file %s; deferred cleanup is required", previous)
        return Response({"user": PublicUserSerializer(user).data}, status=status.HTTP_201_CREATED)

    def delete(self, request):
        user = request.user
        if user.avatar:
            name = user.avatar.name
            user.avatar = ""
            user.avatar_mime_type = ""
            user.avatar_updated_at = None
            user.save(update_fields=["avatar", "avatar_mime_type", "avatar_updated_at"])
            try:
                user.avatar.storage.delete(name)
            except OSError:
                # Profile state is already cleared. Leave cleanup to a later
                # storage sweep rather than returning a 500 after success.
                logger.warning("Could not remove deleted avatar file %s; deferred cleanup is required", name)
        return Response({"user": PublicUserSerializer(user).data})


class AvatarFileView(APIView):
    """Profile pictures are public to signed-in and anonymous viewers alike; only the image bytes are exposed."""

    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request, user_id):
        user = User.objects.filter(pk=user_id, is_active=True).exclude(avatar="").first()
        if user is None:
            raise NotFound()
        try:
            handle = user.avatar.open("rb")
        except FileNotFoundError:
            raise NotFound()
        response = FileResponse(handle, content_type=user.avatar_mime_type or "application/octet-stream")
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "public, max-age=86400"
        response["Content-Security-Policy"] = "default-src 'none'; img-src 'self'; sandbox"
        return response


class MyIdentityVerificationCasesView(APIView):
    """Submit or inspect a KYC workflow case without uploading identity documents here."""
    permission_classes = [IsEmailVerified]

    def get(self, request):
        from .models import IdentityVerificationCase
        rows = IdentityVerificationCase.objects.filter(user=request.user).order_by("applicant_type")
        return Response([{
            "id": str(row.pk), "applicant_type": row.applicant_type, "status": row.status,
            "submitted_at": row.submitted_at, "reviewed_at": row.reviewed_at,
            "review_reason": row.review_reason,
        } for row in rows])

    def post(self, request):
        from .models import IdentityVerificationCase
        if not getattr(settings, "KYC_PROVIDER_ENABLED", False):
            return Response({"code": "kyc_provider_unavailable", "detail": "Identity verification submissions are not enabled until an approved secure provider is configured."}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        applicant_type = str(request.data.get("applicant_type") or "").strip().lower()
        evidence_reference = str(request.data.get("evidence_reference") or "").strip()
        policy_version = str(request.data.get("policy_version") or "").strip()
        accepted = request.data.get("declaration_accepted") is True
        if applicant_type not in IdentityVerificationCase.ApplicantType.values:
            raise ValidationError({"applicant_type": "Choose creator or investor."})
        if not accepted:
            raise ValidationError({"declaration_accepted": "You must accept the verification declaration."})
        if not (8 <= len(evidence_reference) <= 160) or any(ch.isspace() for ch in evidence_reference):
            raise ValidationError({"evidence_reference": "Provide an opaque reference from an approved secure verification provider. Do not submit document numbers, URLs or identity documents here."})
        if not policy_version or len(policy_version) > 32:
            raise ValidationError({"policy_version": "A valid verification policy version is required."})
        case, _ = IdentityVerificationCase.objects.get_or_create(
            user=request.user, applicant_type=applicant_type
        )
        if case.status == IdentityVerificationCase.Status.PENDING_REVIEW:
            raise ValidationError({"status": "This verification case is already awaiting review."})
        if case.status == IdentityVerificationCase.Status.PENDING_FINALIZATION:
            raise ValidationError({"status": "This verification case is awaiting independent administrator finalization."})
        if case.status == IdentityVerificationCase.Status.VERIFIED:
            raise ValidationError({"status": "This verification case is already verified."})
        case.status = IdentityVerificationCase.Status.PENDING_REVIEW
        case.evidence_reference = evidence_reference
        case.policy_version = policy_version
        case.declaration_accepted_at = timezone.now()
        case.submitted_at = timezone.now()
        case.reviewed_by = None
        case.reviewed_at = None
        case.review_reason = ""
        case.save()
        return Response({"id": str(case.pk), "applicant_type": case.applicant_type, "status": case.status}, status=status.HTTP_202_ACCEPTED)
