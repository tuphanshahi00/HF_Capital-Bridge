import uuid

from django.contrib.auth import get_user_model
from django.utils.text import slugify
from rest_framework import serializers

from .models import Organization, OrganizationEvidence, OrganizationEvidenceReviewEvent, OrganizationInvitation, OrganizationMembership

User = get_user_model()


class StrictInputMixin:
    """Reject unknown and read-only input fields instead of ignoring them."""

    def to_internal_value(self, data):
        if hasattr(data, "keys"):
            allowed = {name for name, field in self.fields.items() if not field.read_only}
            unexpected = set(data.keys()) - allowed
            if unexpected:
                raise serializers.ValidationError({
                    name: ["This field is not accepted."] for name in sorted(unexpected)
                })
        return super().to_internal_value(data)


class OrganizationSerializer(StrictInputMixin, serializers.ModelSerializer):
    my_role = serializers.SerializerMethodField()

    class Meta:
        model = Organization
        fields = (
            "id", "name", "slug", "organization_type", "description", "website",
            "verification_status", "my_role", "created_at", "updated_at",
        )
        read_only_fields = ("id", "slug", "verification_status", "my_role", "created_at", "updated_at")

    def get_my_role(self, obj):
        request = self.context.get("request")
        if not request or not request.user.is_authenticated:
            return None
        membership = obj.memberships.filter(user=request.user, status=OrganizationMembership.Status.ACTIVE).first()
        return membership.role if membership else None

    def create(self, validated_data):
        base_slug = slugify(validated_data["name"])[:191] or "organization"
        slug = f"{base_slug}-{uuid.uuid4().hex[:8]}"
        return Organization.objects.create(slug=slug, **validated_data)



class OrganizationProfileUpdateSerializer(StrictInputMixin, serializers.ModelSerializer):
    class Meta:
        model = Organization
        fields = ("name", "description", "website")


class OrganizationMemberSerializer(serializers.ModelSerializer):
    user_id = serializers.UUIDField(source="user.id", read_only=True)
    email = serializers.EmailField(source="user.email", read_only=True)
    display_name = serializers.CharField(source="user.display_name", read_only=True)
    is_eligible_owner = serializers.SerializerMethodField()

    class Meta:
        model = OrganizationMembership
        fields = ("id", "user_id", "email", "display_name", "role", "status", "joined_at", "is_eligible_owner")
        read_only_fields = fields

    def get_is_eligible_owner(self, instance):
        return bool(instance.user.is_active and instance.user.email_verified_at is not None)

    def to_representation(self, instance):
        data = super().to_representation(instance)
        if not self.context.get("show_email", False):
            data.pop("email", None)
        return data


class OrganizationInviteSerializer(StrictInputMixin, serializers.Serializer):
    email = serializers.EmailField(max_length=254)
    role = serializers.ChoiceField(
        choices=(
            OrganizationMembership.Role.ADMIN,
            OrganizationMembership.Role.EDITOR,
            OrganizationMembership.Role.MEMBER,
        )
    )

    def validate_email(self, value):
        return value.strip().lower()


class MembershipRoleSerializer(StrictInputMixin, serializers.Serializer):
    role = serializers.ChoiceField(
        choices=(
            OrganizationMembership.Role.ADMIN,
            OrganizationMembership.Role.EDITOR,
            OrganizationMembership.Role.MEMBER,
        )
    )
    reason = serializers.CharField(max_length=500, allow_blank=True, required=False)


class AcceptOrganizationInvitationSerializer(StrictInputMixin, serializers.Serializer):
    token = serializers.CharField(max_length=256, trim_whitespace=True)


class OwnershipTransferSerializer(StrictInputMixin, serializers.Serializer):
    membership_id = serializers.UUIDField()
    reason = serializers.CharField(max_length=500, allow_blank=True, required=False)


class OrganizationEvidenceSerializer(serializers.ModelSerializer):
    file_url = serializers.SerializerMethodField()

    class Meta:
        model = OrganizationEvidence
        fields = ("id", "evidence_type", "original_filename", "mime_type", "file_size", "sha256", "status", "review_note", "created_at", "reviewed_at", "file_url")
        read_only_fields = fields

    def get_file_url(self, obj):
        request = self.context.get("request")
        if not request:
            return None
        return request.build_absolute_uri(f"/api/v1/organizations/{obj.organization_id}/evidence/{obj.pk}/file/")


class OrganizationEvidenceReviewSerializer(serializers.Serializer):
    decision = serializers.ChoiceField(choices=(OrganizationEvidenceReviewEvent.Decision.VERIFIED, OrganizationEvidenceReviewEvent.Decision.CHANGES_REQUESTED, OrganizationEvidenceReviewEvent.Decision.REJECTED))
    note = serializers.CharField(max_length=2000, allow_blank=True, required=False, default="")

    def validate(self, attrs):
        if attrs["decision"] != OrganizationEvidence.Status.VERIFIED and len(attrs["note"].strip()) < 5:
            raise serializers.ValidationError({"note": "A review note of at least 5 characters is required for changes or rejection."})
        attrs["note"] = attrs["note"].strip()
        return attrs
