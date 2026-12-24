from __future__ import annotations

from pathlib import Path

from django.db import IntegrityError, transaction
from django.utils import timezone
from django.utils.text import get_valid_filename
from django.http import FileResponse
from django.shortcuts import get_object_or_404
from django.utils.decorators import method_decorator
from django.views.decorators.csrf import csrf_protect
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.exceptions import NotFound, PermissionDenied, ValidationError
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsEmailVerified

from .models import (
    Organization,
    OrganizationAuditEvent,
    OrganizationEvidence,
    OrganizationEvidenceReviewEvent,
    OrganizationInvitation,
    OrganizationMembership,
)
from .permissions import get_active_membership
from .serializers import (
    AcceptOrganizationInvitationSerializer,
    MembershipRoleSerializer,
    OrganizationInviteSerializer,
    OrganizationMemberSerializer,
    OrganizationProfileUpdateSerializer,
    OrganizationSerializer,
    OwnershipTransferSerializer,
    OrganizationEvidenceSerializer,
)
from .tokens import create_organization_invitation, digest_invitation_token
from .throttles import OrganizationEvidenceUploadThrottle


@method_decorator(csrf_protect, name="dispatch")
class OrganizationCollectionView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]

    def get(self, request):
        organizations = Organization.objects.filter(
            memberships__user=request.user,
            memberships__status=OrganizationMembership.Status.ACTIVE,
        ).distinct()
        return Response(OrganizationSerializer(organizations, many=True, context={"request": request}).data)

    def post(self, request):
        serializer = OrganizationSerializer(data=request.data, context={"request": request})
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            organization = serializer.save(created_by=request.user)
            membership = OrganizationMembership.objects.create(
                organization=organization,
                user=request.user,
                role=OrganizationMembership.Role.OWNER,
                status=OrganizationMembership.Status.ACTIVE,
            )
            OrganizationAuditEvent.objects.create(
                organization=organization,
                actor=request.user,
                subject_user=request.user,
                action=OrganizationAuditEvent.Action.CREATED,
                new_role=membership.role,
            )
        return Response(
            OrganizationSerializer(organization, context={"request": request}).data,
            status=status.HTTP_201_CREATED,
        )


@method_decorator(csrf_protect, name="dispatch")
class OrganizationDetailView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]

    def _get_org_and_membership(self, request, pk):
        try:
            organization = Organization.objects.get(pk=pk)
        except Organization.DoesNotExist:
            raise NotFound("Organization not found.")
        membership = get_active_membership(request.user, organization)
        if not membership:
            raise NotFound("Organization not found.")
        return organization, membership

    def get(self, request, pk):
        organization, _ = self._get_org_and_membership(request, pk)
        return Response(OrganizationSerializer(organization, context={"request": request}).data)

    def patch(self, request, pk):
        with transaction.atomic():
            try:
                organization = Organization.objects.select_for_update(of=("self",)).get(pk=pk)
            except Organization.DoesNotExist:
                raise NotFound("Organization not found.")
            membership = get_active_membership(request.user, organization, for_update=True)
            if not membership:
                raise NotFound("Organization not found.")
            if membership.role not in {OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN}:
                raise PermissionDenied("Only organization owners and admins can edit this profile.")
            serializer = OrganizationProfileUpdateSerializer(organization, data=request.data, partial=True)
            serializer.is_valid(raise_exception=True)
            changed_fields = sorted(
                field for field, value in serializer.validated_data.items()
                if getattr(organization, field) != value
            )
            identity_fields = {"name", "website"}.intersection(changed_fields)
            if identity_fields and organization.verification_status in {
                Organization.VerificationStatus.PENDING_REVIEW,
                Organization.VerificationStatus.VERIFIED,
            }:
                raise ValidationError({
                    "detail": "Organization name and website cannot be changed while verification is pending or after verification. Contact platform support for an identity update."
                })
            if changed_fields:
                serializer.save()
                OrganizationAuditEvent.objects.create(
                    organization=organization,
                    actor=request.user,
                    action=OrganizationAuditEvent.Action.PROFILE_UPDATED,
                    metadata={"changed_fields": changed_fields},
                )
            return Response(OrganizationSerializer(organization, context={"request": request}).data)


class OrganizationMembersView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]

    def get(self, request, organization_id):
        organization = self._get_member_org(request, organization_id)
        actor_membership = get_active_membership(request.user, organization)
        memberships = organization.memberships.filter(status=OrganizationMembership.Status.ACTIVE).select_related("user")
        return Response(OrganizationMemberSerializer(
            memberships,
            many=True,
            context={"show_email": actor_membership.role in {OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN}},
        ).data)

    def _get_member_org(self, request, organization_id):
        try:
            organization = Organization.objects.get(pk=organization_id)
        except Organization.DoesNotExist:
            raise NotFound("Organization not found.")
        if not get_active_membership(request.user, organization):
            raise NotFound("Organization not found.")
        return organization


@method_decorator(csrf_protect, name="dispatch")
class OrganizationInvitationCreateView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "organization_invite"

    def post(self, request, organization_id):
        serializer = OrganizationInviteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email, role = serializer.validated_data["email"], serializer.validated_data["role"]
        try:
            with transaction.atomic():
                try:
                    organization = Organization.objects.select_for_update(of=("self",)).get(pk=organization_id)
                except Organization.DoesNotExist:
                    raise NotFound("Organization not found.")
                actor_membership = get_active_membership(request.user, organization, for_update=True)
                if not actor_membership or actor_membership.role not in {
                    OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN
                }:
                    raise NotFound("Organization not found.")
                if email == request.user.email:
                    raise ValidationError({"email": "You are already an organization member."})
                if actor_membership.role == OrganizationMembership.Role.ADMIN and role == OrganizationMembership.Role.ADMIN:
                    raise PermissionDenied("Only the organization owner can invite another admin.")
                from django.contrib.auth import get_user_model
                User = get_user_model()
                member = User.objects.filter(email=email).first()
                if member:
                    existing_membership = OrganizationMembership.objects.select_for_update(of=("self",)).filter(
                        organization=organization,
                        user=member,
                    ).first()
                    if existing_membership and existing_membership.status == OrganizationMembership.Status.ACTIVE:
                        raise ValidationError({"email": "This person is already an active member."})
                    if existing_membership and existing_membership.status == OrganizationMembership.Status.SUSPENDED:
                        raise PermissionDenied({"email": "This person's organization membership is suspended and cannot be restored through an invitation. Contact platform support."})
                if OrganizationInvitation.objects.select_for_update(of=("self",)).filter(
                    organization=organization,
                    email=email,
                    accepted_at__isnull=True,
                    revoked_at__isnull=True,
                    expires_at__gt=timezone.now(),
                ).exists():
                    raise ValidationError({"email": "An active invitation has already been sent to this address."})
                invitation = create_organization_invitation(
                    organization=organization, email=email, role=role, invited_by=request.user
                )
                OrganizationAuditEvent.objects.create(
                    organization=organization,
                    actor=request.user,
                    subject_user=member,
                    action=OrganizationAuditEvent.Action.INVITED,
                    new_role=role,
                    metadata={"invited_email": email},
                )
        except IntegrityError:
            raise ValidationError({"email": "An invitation for this address is already active."})
        return Response(
            {"detail": "Invitation sent if email delivery is configured.", "invitation_id": str(invitation.id)},
            status=status.HTTP_201_CREATED,
        )


@method_decorator(csrf_protect, name="dispatch")
class AcceptOrganizationInvitationView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "organization_invite"

    def post(self, request):
        serializer = AcceptOrganizationInvitationSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        token_hash = digest_invitation_token(serializer.validated_data["token"])
        now = timezone.now()
        with transaction.atomic():
            invitation = (
                OrganizationInvitation.objects.select_for_update(of=("self",))
                .select_related("organization")
                .filter(
                    token_hash=token_hash,
                    accepted_at__isnull=True,
                    revoked_at__isnull=True,
                    expires_at__gt=now,
                )
                .first()
            )
            if invitation is None:
                raise ValidationError("The invitation is invalid or expired.")
            if invitation.email.lower() != request.user.email.lower():
                raise PermissionDenied("Sign in with the email address that received the invitation.")
            existing = OrganizationMembership.objects.select_for_update(of=("self",)).filter(
                organization=invitation.organization, user=request.user
            ).first()
            if existing and existing.status == OrganizationMembership.Status.ACTIVE:
                raise ValidationError("You are already an active member of this organization.")
            if existing and existing.status == OrganizationMembership.Status.SUSPENDED:
                raise PermissionDenied("A suspended organization membership cannot be reactivated through an invitation. Contact an organization owner or platform support.")
            if existing:
                existing.role = invitation.role
                existing.status = OrganizationMembership.Status.ACTIVE
                existing.invited_by = invitation.invited_by
                existing.joined_at = now
                existing.save(update_fields=("role", "status", "invited_by", "joined_at", "updated_at"))
                membership = existing
            else:
                membership = OrganizationMembership.objects.create(
                    organization=invitation.organization,
                    user=request.user,
                    role=invitation.role,
                    status=OrganizationMembership.Status.ACTIVE,
                    invited_by=invitation.invited_by,
                )
            invitation.accepted_at = now
            invitation.save(update_fields=("accepted_at",))
            OrganizationAuditEvent.objects.create(
                organization=invitation.organization,
                actor=request.user,
                subject_user=request.user,
                action=OrganizationAuditEvent.Action.INVITATION_ACCEPTED,
                new_role=membership.role,
                metadata={"invitation_id": str(invitation.id)},
            )
        return Response({"detail": "Organization invitation accepted.", "role": membership.role})


@method_decorator(csrf_protect, name="dispatch")
class OrganizationMemberDetailView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]

    def patch(self, request, organization_id, membership_id):
        with transaction.atomic():
            organization, actor_membership, target = self._get_memberships(request, organization_id, membership_id)
            if actor_membership.role not in {OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN}:
                raise NotFound("Member not found.")
            serializer = MembershipRoleSerializer(data=request.data)
            serializer.is_valid(raise_exception=True)
            new_role = serializer.validated_data["role"]
            if target.role == OrganizationMembership.Role.OWNER:
                raise PermissionDenied("Organization ownership cannot be changed through the member role endpoint.")
            if actor_membership.role == OrganizationMembership.Role.ADMIN:
                if target.role == OrganizationMembership.Role.ADMIN or new_role == OrganizationMembership.Role.ADMIN:
                    raise PermissionDenied("Admins cannot grant, change or remove another admin.")
            previous_role = target.role
            if new_role == previous_role:
                return Response(OrganizationMemberSerializer(target, context={"show_email": True}).data)
            target.role = new_role
            target.save(update_fields=("role", "updated_at"))
            OrganizationAuditEvent.objects.create(
                organization=organization,
                actor=request.user,
                subject_user=target.user,
                action=OrganizationAuditEvent.Action.ROLE_CHANGED,
                previous_role=previous_role,
                new_role=new_role,
                reason=serializer.validated_data.get("reason", ""),
            )
            return Response(OrganizationMemberSerializer(target, context={"show_email": True}).data)

    def delete(self, request, organization_id, membership_id):
        with transaction.atomic():
            organization, actor_membership, target = self._get_memberships(request, organization_id, membership_id)
            if target.role == OrganizationMembership.Role.OWNER:
                raise PermissionDenied("The organization owner must transfer ownership before leaving or being removed.")
            if target.user_id != request.user.id:
                if actor_membership.role not in {OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN}:
                    raise NotFound("Member not found.")
                if actor_membership.role == OrganizationMembership.Role.ADMIN and target.role == OrganizationMembership.Role.ADMIN:
                    raise PermissionDenied("Admins cannot remove another admin.")
            previous_role = target.role
            target.status = OrganizationMembership.Status.REMOVED
            target.save(update_fields=("status", "updated_at"))
            OrganizationAuditEvent.objects.create(
                organization=organization,
                actor=request.user,
                subject_user=target.user,
                action=OrganizationAuditEvent.Action.MEMBER_REMOVED,
                previous_role=previous_role,
                reason="Membership removed or member left the organization.",
            )
            return Response(status=status.HTTP_204_NO_CONTENT)

    def _get_memberships(self, request, organization_id, membership_id):
        try:
            organization = Organization.objects.select_for_update(of=("self",)).get(pk=organization_id)
        except Organization.DoesNotExist:
            raise NotFound("Organization not found.")
        actor_membership = get_active_membership(request.user, organization, for_update=True)
        if not actor_membership:
            raise NotFound("Organization not found.")
        try:
            target = OrganizationMembership.objects.select_for_update(of=("self",)).select_related("user").get(
                pk=membership_id, organization=organization, status=OrganizationMembership.Status.ACTIVE
            )
        except OrganizationMembership.DoesNotExist:
            raise NotFound("Member not found.")
        return organization, actor_membership, target


@method_decorator(csrf_protect, name="dispatch")
class OrganizationOwnershipTransferView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]

    def post(self, request, organization_id):
        serializer = OwnershipTransferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            try:
                organization = Organization.objects.select_for_update(of=("self",)).get(pk=organization_id)
            except Organization.DoesNotExist:
                raise NotFound("Organization not found.")
            owner = OrganizationMembership.objects.select_for_update(of=("self",)).filter(
                organization=organization,
                user=request.user,
                role=OrganizationMembership.Role.OWNER,
                status=OrganizationMembership.Status.ACTIVE,
            ).first()
            if not owner:
                raise NotFound("Organization not found.")
            target = OrganizationMembership.objects.select_for_update(of=("self",)).select_related("user").filter(
                pk=serializer.validated_data["membership_id"],
                organization=organization,
                status=OrganizationMembership.Status.ACTIVE,
                user__is_active=True,
                user__email_verified_at__isnull=False,
            ).first()
            if not target:
                raise NotFound("An active, email-verified organization member is required for ownership transfer.")
            if target.pk == owner.pk:
                raise ValidationError("The current owner already owns this organization.")
            former_role = owner.role
            new_owner_previous_role = target.role
            target.role = OrganizationMembership.Role.OWNER
            owner.role = OrganizationMembership.Role.ADMIN
            target.save(update_fields=("role", "updated_at"))
            owner.save(update_fields=("role", "updated_at"))
            OrganizationAuditEvent.objects.create(
                organization=organization,
                actor=request.user,
                subject_user=target.user,
                action=OrganizationAuditEvent.Action.OWNERSHIP_TRANSFERRED,
                previous_role=new_owner_previous_role,
                new_role=OrganizationMembership.Role.OWNER,
                reason=serializer.validated_data.get("reason", ""),
                metadata={"former_owner_user_id": str(request.user.id), "former_owner_role": former_role},
            )
        return Response({"detail": "Organization ownership transferred. You are now an admin."})


@method_decorator(csrf_protect, name="dispatch")
class OrganizationEvidenceView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]
    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [OrganizationEvidenceUploadThrottle]

    def _organization(self, request, organization_id):
        organization = get_object_or_404(Organization, pk=organization_id)
        membership = get_active_membership(request.user, organization)
        if not membership or not membership.is_manager:
            raise PermissionDenied("Only organization owners and admins can manage private verification evidence.")
        return organization

    def get(self, request, organization_id):
        organization = self._organization(request, organization_id)
        rows = organization.evidence_documents.select_related("uploaded_by", "reviewed_by")
        return Response(OrganizationEvidenceSerializer(rows, many=True, context={"request": request}).data)

    @transaction.atomic
    def post(self, request, organization_id):
        from apps.campaigns.uploads import inspect_campaign_upload
        organization = get_object_or_404(Organization.objects.select_for_update(of=("self",)), pk=organization_id)
        membership = get_active_membership(request.user, organization)
        if not membership or not membership.is_manager:
            raise PermissionDenied("Only organization owners and admins can manage private verification evidence.")
        if organization.verification_status not in (Organization.VerificationStatus.DRAFT, Organization.VerificationStatus.CHANGES_REQUESTED, Organization.VerificationStatus.REJECTED):
            raise ValidationError("Evidence can only be changed while verification is in draft, changes-requested or rejected status.")
        uploaded = request.FILES.get("file")
        inspected = inspect_campaign_upload(uploaded, purpose="evidence")
        evidence_type = str(request.data.get("evidence_type") or "").strip()
        valid_types = {choice for choice, _label in OrganizationEvidence.EvidenceType.choices}
        if evidence_type not in valid_types:
            raise ValidationError({"evidence_type": "Choose a supported organization evidence type."})
        if organization.evidence_documents.count() >= 10:
            raise ValidationError("An organization can have at most ten evidence documents.")
        evidence = OrganizationEvidence.objects.create(
            organization=organization, evidence_type=evidence_type, file=uploaded,
            original_filename=inspected["original_filename"], mime_type=inspected["mime_type"],
            file_size=inspected["file_size"], sha256=inspected["sha256"], uploaded_by=request.user, status=OrganizationEvidence.Status.DRAFT,
        )
        return Response(OrganizationEvidenceSerializer(evidence, context={"request": request}).data, status=status.HTTP_201_CREATED)


@method_decorator(csrf_protect, name="dispatch")
class OrganizationEvidenceSubmitView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]

    @transaction.atomic
    def post(self, request, organization_id):
        organization = get_object_or_404(Organization.objects.select_for_update(of=("self",)), pk=organization_id)
        membership = get_active_membership(request.user, organization)
        if not membership or not membership.is_manager:
            raise PermissionDenied("Only organization owners and admins can submit verification evidence.")
        if organization.verification_status not in (Organization.VerificationStatus.DRAFT, Organization.VerificationStatus.CHANGES_REQUESTED, Organization.VerificationStatus.REJECTED):
            raise ValidationError("This organization is not currently accepting a verification submission.")
        evidence = list(organization.evidence_documents.order_by("-created_at", "-pk"))
        required = {OrganizationEvidence.EvidenceType.IDENTITY, OrganizationEvidence.EvidenceType.AUTHORITY}
        if organization.organization_type in {Organization.Type.NONPROFIT, Organization.Type.COMPANY, Organization.Type.EDUCATION}:
            required.add(OrganizationEvidence.EvidenceType.REGISTRATION)
        supplied = {item.evidence_type for item in evidence}
        missing = sorted(required - supplied)
        if missing:
            raise ValidationError({"evidence": f"Upload the required documents before submitting: {', '.join(missing)}."})
        latest_by_type = {}
        for item in evidence:
            latest_by_type.setdefault(item.evidence_type, item)
        invalid_required = [key for key in required if latest_by_type[key].status not in (OrganizationEvidence.Status.DRAFT, OrganizationEvidence.Status.PENDING, OrganizationEvidence.Status.VERIFIED)]
        if invalid_required:
            raise ValidationError({"evidence": f"Replace evidence requiring changes before resubmission: {', '.join(sorted(invalid_required))}."})
        OrganizationEvidence.objects.filter(organization=organization, status=OrganizationEvidence.Status.DRAFT).update(status=OrganizationEvidence.Status.PENDING)
        organization.verification_status = Organization.VerificationStatus.PENDING_REVIEW
        organization.save(update_fields=("verification_status", "updated_at"))
        OrganizationAuditEvent.objects.create(
            organization=organization, actor=request.user,
            action=OrganizationAuditEvent.Action.VERIFICATION_SUBMITTED,
            reason="Organization verification evidence submitted",
            metadata={"evidence_count": len(evidence), "submission": "verification"},
        )
        return Response({"id": str(organization.pk), "verification_status": organization.verification_status})


@method_decorator(csrf_protect, name="dispatch")
class OrganizationEvidenceFileView(APIView):
    permission_classes = [IsAuthenticated, IsEmailVerified]

    def get(self, request, organization_id, evidence_id):
        organization = get_object_or_404(Organization, pk=organization_id)
        evidence = get_object_or_404(OrganizationEvidence, organization=organization, pk=evidence_id)
        membership = get_active_membership(request.user, organization)
        is_manager = bool(membership and membership.is_manager)
        is_reviewer = request.user.is_superuser or request.user.staff_role_assignments.filter(role="verification_reviewer", revoked_at__isnull=True).exists() or request.user.staff_role_assignments.filter(role="administrator", revoked_at__isnull=True).exists()
        if not (is_manager or (is_reviewer and organization.verification_status == Organization.VerificationStatus.PENDING_REVIEW)):
            raise PermissionDenied("You are not allowed to access this private organization evidence.")
        if not evidence.file or not evidence.file.storage.exists(evidence.file.name):
            raise ValidationError("The evidence document is unavailable.")
        response = FileResponse(evidence.file.open("rb"), content_type="application/octet-stream", as_attachment=True)
        safe_name = get_valid_filename(Path(evidence.original_filename).name) or "organization-evidence"
        response["Content-Disposition"] = f'attachment; filename="{safe_name}"'
        response["X-Content-Type-Options"] = "nosniff"
        response["Cache-Control"] = "private, no-store"
        return response
