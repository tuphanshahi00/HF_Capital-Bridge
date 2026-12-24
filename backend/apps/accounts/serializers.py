import binascii
import re

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from rest_framework import serializers
from django.contrib.auth.tokens import default_token_generator

User = get_user_model()


class StrictInputMixin:
    """Reject unknown and read-only request fields rather than silently ignoring them."""

    def to_internal_value(self, data):
        if hasattr(data, "keys"):
            allowed = {name for name, field in self.fields.items() if not field.read_only}
            unexpected = set(data.keys()) - allowed
            if unexpected:
                raise serializers.ValidationError({
                    name: ["This field is not accepted."] for name in sorted(unexpected)
                })
        return super().to_internal_value(data)


class PublicUserSerializer(serializers.ModelSerializer):
    email_verified = serializers.SerializerMethodField()
    roles = serializers.SerializerMethodField()
    avatar_url = serializers.SerializerMethodField()

    class Meta:
        model = User
        fields = ("id", "email", "display_name", "bio", "location", "website", "avatar_url", "email_verified", "date_joined", "is_staff", "is_superuser", "roles")
        read_only_fields = fields

    def get_avatar_url(self, obj):
        if not obj.avatar:
            return None
        stamp = int(obj.avatar_updated_at.timestamp()) if obj.avatar_updated_at else 0
        return f"/api/v1/auth/avatar/{obj.pk}/?v={stamp}"

    def get_email_verified(self, obj):
        return obj.email_verified_at is not None

    def get_roles(self, obj):
        return list(
            obj.staff_role_assignments.filter(revoked_at__isnull=True)
            .order_by("role")
            .values_list("role", flat=True)
        )


DISPOSABLE_DOMAINS = frozenset({
    "mailinator.com", "guerrillamail.com", "10minutemail.com", "tempmail.com", "temp-mail.org", "yopmail.com",
    "trashmail.com", "sharklasers.com", "getnada.com", "dispostable.com", "throwawaymail.com", "maildrop.cc",
    "fakeinbox.com", "mailnesia.com", "mohmal.com", "emailondeck.com", "mintemail.com", "spamgourmet.com",
})
RESERVED_NAMES = frozenset({"admin", "administrator", "root", "support", "staff", "moderator", "capitalbridge", "capital bridge", "system", "official", "security", "help", "null", "undefined"})
NAME_PATTERN = re.compile(r"^[^\W_](?:[\w .'\-]{1,38})[^\W_.]$", re.UNICODE)


def normalise_display_name(value: str) -> str:
    return " ".join(value.split())


def check_display_name(value: str, *, exclude_pk=None) -> str:
    """Shared rules for public names: length, characters, reserved words and case-insensitive uniqueness."""
    value = normalise_display_name(value)
    if not value:
        return value
    if len(value) < 3 or len(value) > 40 or not NAME_PATTERN.match(value):
        raise serializers.ValidationError("Use 3 to 40 letters, numbers, spaces or . ' - characters.")
    if value.lower() in RESERVED_NAMES:
        raise serializers.ValidationError("That name is reserved. Choose another.")
    taken = User.objects.filter(display_name__iexact=value)
    if exclude_pk is not None:
        taken = taken.exclude(pk=exclude_pk)
    if taken.exists():
        raise serializers.ValidationError("That name is already taken. Choose another.")
    return value


def check_email_address(value: str) -> str:
    value = value.strip().lower()
    domain = value.rsplit("@", 1)[-1]
    if domain in DISPOSABLE_DOMAINS:
        raise serializers.ValidationError("Disposable email addresses are not accepted. Use a permanent address.")
    return value


class RegistrationSerializer(StrictInputMixin, serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    display_name = serializers.CharField(max_length=150, allow_blank=True, required=False)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    def validate_email(self, value):
        return check_email_address(value)

    def validate_display_name(self, value):
        return check_display_name(value)

    def validate(self, attrs):
        # Run the password rules against the real identity so "my name + 123" style passwords are caught.
        candidate = User(email=attrs["email"], display_name=attrs.get("display_name", ""))
        try:
            validate_password(attrs["password"], user=candidate)
        except DjangoValidationError as exc:
            raise serializers.ValidationError({"password": list(exc.messages)})
        squash = lambda v: re.sub(r"[^a-z0-9]", "", v.lower())  # noqa: E731
        local = squash(attrs["email"].split("@")[0])
        if len(local) >= 4 and local in squash(attrs["password"]):
            raise serializers.ValidationError({"password": ["The password must not contain your email name."]})
        return attrs


class LoginSerializer(StrictInputMixin, serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    def validate_email(self, value):
        return value.strip().lower()


class TokenSerializer(StrictInputMixin, serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    token = serializers.RegexField(
        regex=r"^\d{6}$",
        max_length=6,
        trim_whitespace=True,
        error_messages={"invalid": "Enter the six-digit verification code from your email."},
    )

    def validate_email(self, value):
        return value.strip().lower()


class PasswordResetRequestSerializer(StrictInputMixin, serializers.Serializer):
    email = serializers.EmailField(max_length=254)

    def validate_email(self, value):
        return value.strip().lower()


class PasswordResetConfirmSerializer(StrictInputMixin, serializers.Serializer):
    uid = serializers.CharField(max_length=128)
    token = serializers.CharField(max_length=256)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    def validate(self, attrs):
        try:
            user_id = force_str(urlsafe_base64_decode(attrs["uid"]))
            user = User.objects.get(pk=user_id, is_active=True)
        except (ValueError, TypeError, OverflowError, UnicodeDecodeError, binascii.Error, User.DoesNotExist):
            raise serializers.ValidationError("The password reset link is invalid or expired.")
        if not default_token_generator.check_token(user, attrs["token"]):
            raise serializers.ValidationError("The password reset link is invalid or expired.")
        validate_password(attrs["new_password"], user=user)
        attrs["user"] = user
        return attrs


class PasswordChangeSerializer(StrictInputMixin, serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)
    new_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)

    def validate_new_password(self, value):
        validate_password(value, user=self.context["request"].user)
        return value


class DeactivateAccountSerializer(StrictInputMixin, serializers.Serializer):
    current_password = serializers.CharField(write_only=True, trim_whitespace=False, max_length=128)


class ProfileUpdateSerializer(StrictInputMixin, serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ("display_name", "bio", "location", "website")

    def validate_display_name(self, value):
        if self.instance is not None and normalise_display_name(value) == self.instance.display_name:
            return value.strip()
        return check_display_name(value, exclude_pk=self.instance.pk if self.instance else None)

    def validate_bio(self, value):
        return value.strip()

    def validate_location(self, value):
        return value.strip()

    def validate_website(self, value):
        value = value.strip()
        if value and not value.lower().startswith(("http://", "https://")):
            raise serializers.ValidationError("Enter a link starting with http:// or https://.")
        return value
