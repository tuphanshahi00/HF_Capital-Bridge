from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import StaffRoleAssignment
from apps.accounts.permissions import user_has_staff_role
from .models import (
    AdminAuditEvent,
    PenetrationTestAssessment,
    SecurityControlEvidence,
    StaffRoleChangeRequest,
)


SECURITY_CHECKS = {
    "securityRules": {
        "server_validation", "unsafe_input_handling", "secrets_management",
        "login_rate_limits", "encryption_patch_plan",
    },
    "loginRules": {
        "separate_admin_signin", "server_session_expiry", "least_privilege_matrix",
        "permission_change_audit",
    },
    "dataRules": {
        "data_minimization", "payment_card_data_provider_only", "encryption_and_location",
        "retention_deletion", "jurisdiction_mapping",
    },
    "threatMap": {"login_page", "contact_forms", "file_uploads", "admin_panel", "api", "penetration_test"},
    "launchChecklist": {"security_rules", "login_rules", "data_rules", "penetration_test_zero_open_issues"},
}


def is_admin_or_superuser(user):
    """Require a verified, active platform administrator for privileged workflows."""
    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and getattr(user, "email_verified_at", None) is not None
        and (
            user.is_superuser
            or user_has_staff_role(user, StaffRoleAssignment.Role.ADMINISTRATOR)
        )
    )


def is_verified_security_reviewer(user):
    """Security evidence must be reviewed by a verified admin/security admin."""
    return bool(
        user
        and user.is_authenticated
        and user.is_active
        and getattr(user, "email_verified_at", None) is not None
        and (
            user.is_superuser
            or user_has_staff_role(user, StaffRoleAssignment.Role.ADMINISTRATOR)
            or user_has_staff_role(user, StaffRoleAssignment.Role.SECURITY_ADMIN)
        )
    )


def record_admin_audit(*, actor, action, target_type="", target_id="", reason="", outcome="success", metadata=None):
    """Write an append-only application audit record. Do not pass secrets or raw payment data."""
    safe_metadata = metadata if isinstance(metadata, dict) else {}
    return AdminAuditEvent.objects.create(
        actor=actor,
        action=str(action)[:100],
        target_type=str(target_type)[:80],
        target_id=str(target_id)[:80],
        reason=str(reason or "")[:500],
        outcome=outcome,
        metadata=safe_metadata,
    )


@transaction.atomic
def request_staff_role_change(*, target_user, role, action, requester, reason):
    if not is_admin_or_superuser(requester):
        raise PermissionDenied("Only a platform administrator can request staff role changes.")
    # Serialize concurrent requests for the same target before checking pending
    # requests/active grants so duplicate staff-role requests cannot race.
    target_user = type(target_user).objects.select_for_update(of=("self",)).get(pk=target_user.pk)
    if target_user.pk == requester.pk:
        raise ValidationError("Administrators cannot request staff roles for themselves.")
    if target_user.is_superuser:
        raise ValidationError("Superuser accounts are managed outside staff-role requests.")
    if not target_user.is_active or target_user.email_verified_at is None:
        raise ValidationError("Staff roles can only be requested for active, email-verified accounts.")
    valid_roles = {value for value, _label in StaffRoleChangeRequest._meta.get_field("role").choices}
    if role not in valid_roles:
        raise ValidationError({"role": "Choose a supported staff role."})
    if action not in StaffRoleChangeRequest.Action.values:
        raise ValidationError({"action": "Choose grant or revoke."})
    reason = str(reason or "").strip()
    if len(reason) < 10:
        raise ValidationError({"reason": "Provide a reason of at least 10 characters."})
    pending = StaffRoleChangeRequest.objects.filter(
        target_user=target_user, role=role, action=action,
        status=StaffRoleChangeRequest.Status.PENDING,
    ).exists()
    if pending:
        raise ValidationError("A matching staff role change is already awaiting approval.")
    active = StaffRoleAssignment.objects.filter(user=target_user, role=role, revoked_at__isnull=True).exists()
    if action == StaffRoleChangeRequest.Action.GRANT and active:
        raise ValidationError("The target user already has this active role.")
    if action == StaffRoleChangeRequest.Action.REVOKE and not active:
        raise ValidationError("The target user does not have this active role.")
    request = StaffRoleChangeRequest.objects.create(
        target_user=target_user, role=role, action=action,
        requested_by=requester, reason=reason,
    )
    record_admin_audit(
        actor=requester, action="staff_role_change.requested",
        target_type="user", target_id=str(target_user.pk), reason=reason,
        metadata={"request_id": str(request.pk), "role": role, "change_action": action},
    )
    return request


@transaction.atomic
def review_staff_role_change(*, request_id, reviewer, approve, note=""):
    change = StaffRoleChangeRequest.objects.select_for_update(of=("self",)).select_related(
        "target_user", "requested_by"
    ).get(pk=request_id)
    if not is_admin_or_superuser(reviewer):
        raise PermissionDenied("Only a platform administrator can approve staff role changes.")
    if change.requested_by_id == reviewer.pk:
        raise PermissionDenied("A different administrator must review this request.")
    if change.status != StaffRoleChangeRequest.Status.PENDING:
        raise ValidationError("This staff role request has already been reviewed.")
    note = str(note or "").strip()
    if not approve and len(note) < 5:
        raise ValidationError({"note": "A rejection reason of at least 5 characters is required."})
    now = timezone.now()
    if approve:
        if change.target_user.is_superuser:
            raise ValidationError("Superuser accounts cannot receive staff-role changes.")
        if change.action == StaffRoleChangeRequest.Action.GRANT:
            if not change.target_user.is_active or change.target_user.email_verified_at is None:
                raise ValidationError("The target must remain active and email-verified before a role is granted.")
            if StaffRoleAssignment.objects.filter(user=change.target_user, role=change.role, revoked_at__isnull=True).exists():
                raise ValidationError("The target already has this active role.")
            StaffRoleAssignment.objects.create(
                user=change.target_user, role=change.role, granted_by=reviewer,
                reason=change.reason,
            )
        else:
            assignment = StaffRoleAssignment.objects.select_for_update(of=("self",)).filter(
                user=change.target_user, role=change.role, revoked_at__isnull=True
            ).first()
            if assignment is None:
                raise ValidationError("The active role assignment no longer exists.")
            assignment.revoked_at = now
            assignment.revoked_by = reviewer
            assignment.save(update_fields=("revoked_at", "revoked_by"))
        change.status = StaffRoleChangeRequest.Status.APPROVED
    else:
        change.status = StaffRoleChangeRequest.Status.REJECTED
    change.reviewed_by = reviewer
    change.review_note = note
    change.reviewed_at = now
    change.save(update_fields=("status", "reviewed_by", "review_note", "reviewed_at"))
    record_admin_audit(
        actor=reviewer, action=f"staff_role_change.{change.status}",
        target_type="user", target_id=str(change.target_user_id), reason=note or change.reason,
        metadata={"request_id": str(change.pk), "role": change.role, "change_action": change.action},
    )
    return change


@transaction.atomic
def review_security_control(*, evidence_id, reviewer, approve, note=""):
    if not is_verified_security_reviewer(reviewer):
        raise PermissionDenied("A verified security administrator must review security evidence.")
    evidence = SecurityControlEvidence.objects.select_for_update(of=("self",)).select_related("submitted_by").get(pk=evidence_id)
    if evidence.submitted_by_id == reviewer.pk:
        raise PermissionDenied("A different security administrator must verify submitted evidence.")
    if evidence.status != SecurityControlEvidence.Status.PENDING_REVIEW:
        raise ValidationError("This security evidence has already been reviewed.")
    note = str(note or "").strip()
    if not approve and len(note) < 5:
        raise ValidationError({"note": "A rejection reason of at least 5 characters is required."})
    evidence.status = SecurityControlEvidence.Status.VERIFIED if approve else SecurityControlEvidence.Status.REJECTED
    evidence.reviewed_by = reviewer
    evidence.review_note = note
    evidence.reviewed_at = timezone.now()
    evidence.save(update_fields=("status", "reviewed_by", "review_note", "reviewed_at"))
    record_admin_audit(
        actor=reviewer, action=f"security_control.{evidence.status}",
        target_type="security_evidence", target_id=str(evidence.pk), reason=note,
        metadata={"document_key": evidence.document_key, "check_key": evidence.check_key},
    )
    return evidence


@transaction.atomic
def review_penetration_test(*, assessment_id, reviewer, approve, note=""):
    if not is_verified_security_reviewer(reviewer):
        raise PermissionDenied("A verified security administrator must review penetration-test evidence.")
    assessment = PenetrationTestAssessment.objects.select_for_update(of=("self",)).get(pk=assessment_id)
    if assessment.submitted_by_id == reviewer.pk:
        raise PermissionDenied("A different security administrator must review this assessment.")
    if assessment.status != PenetrationTestAssessment.Status.PENDING_REVIEW:
        raise ValidationError("This penetration-test assessment has already been reviewed.")
    note = str(note or "").strip()
    if approve and assessment.open_findings != 0:
        raise ValidationError("A penetration test cannot pass while open findings remain.")
    if not approve and len(note) < 5:
        raise ValidationError({"note": "A rejection reason of at least 5 characters is required."})
    assessment.status = PenetrationTestAssessment.Status.PASSED if approve else PenetrationTestAssessment.Status.FAILED
    assessment.reviewed_by = reviewer
    assessment.review_note = note
    assessment.reviewed_at = timezone.now()
    assessment.save(update_fields=("status", "reviewed_by", "review_note", "reviewed_at"))
    record_admin_audit(
        actor=reviewer, action=f"penetration_test.{assessment.status}",
        target_type="penetration_test", target_id=str(assessment.pk), reason=note,
        metadata={"open_findings": assessment.open_findings, "scope": assessment.scope},
    )
    return assessment


def build_security_readiness():
    now = timezone.now()
    # The newest submitted assessment is authoritative. An older passing report
    # must not keep launch readiness green after a newer failed/pending report.
    latest_assessment = PenetrationTestAssessment.objects.order_by("-submitted_at", "-pk").select_related(
        "reviewed_by"
    ).first()
    latest_test = (
        latest_assessment
        if latest_assessment
        and latest_assessment.status == PenetrationTestAssessment.Status.PASSED
        and latest_assessment.open_findings == 0
        and latest_assessment.reviewed_at is not None
        else None
    )

    documents = {}
    required_total = 0
    verified_total = 0
    for document_key, checks in SECURITY_CHECKS.items():
        rows = []
        for check_key in sorted(checks):
            required_total += 1
            evidence_item = None
            if document_key == "threatMap" and check_key == "penetration_test":
                verified = bool(latest_test)
                status_value = "verified" if verified else (
                    "in_progress" if latest_assessment and latest_assessment.status == PenetrationTestAssessment.Status.PENDING_REVIEW
                    else "blocked" if latest_assessment and (
                        latest_assessment.status == PenetrationTestAssessment.Status.FAILED
                        or latest_assessment.open_findings > 0
                    )
                    else "not_verified"
                )
                evidence_ref = latest_assessment.report_reference if latest_assessment else ""
                verified_by = (latest_test.reviewed_by.display_name or latest_test.reviewed_by.email) if latest_test and latest_test.reviewed_by_id else ""
                verified_at = latest_test.reviewed_at.isoformat() if latest_test and latest_test.reviewed_at else None
            elif document_key == "launchChecklist" and check_key == "penetration_test_zero_open_issues":
                verified = bool(latest_test)
                status_value = "verified" if verified else (
                    "in_progress" if latest_assessment and latest_assessment.status == PenetrationTestAssessment.Status.PENDING_REVIEW
                    else "blocked" if latest_assessment and (
                        latest_assessment.status == PenetrationTestAssessment.Status.FAILED
                        or latest_assessment.open_findings > 0
                    )
                    else "not_verified"
                )
                evidence_ref = latest_assessment.report_reference if latest_assessment else ""
                verified_by = (latest_test.reviewed_by.display_name or latest_test.reviewed_by.email) if latest_test and latest_test.reviewed_by_id else ""
                verified_at = latest_test.reviewed_at.isoformat() if latest_test and latest_test.reviewed_at else None
            else:
                evidence_item = SecurityControlEvidence.objects.filter(
                    document_key=document_key,
                    check_key=check_key,
                    status=SecurityControlEvidence.Status.VERIFIED,
                ).filter(models_q_valid(now)).order_by("-reviewed_at").select_related("reviewed_by").first()
                verified = bool(evidence_item)
                status_value = "verified" if verified else "not_verified"
                evidence_ref = evidence_item.evidence_reference if evidence_item else ""
                verified_by = (evidence_item.reviewed_by.display_name or evidence_item.reviewed_by.email) if evidence_item and evidence_item.reviewed_by_id else ""
                verified_at = evidence_item.reviewed_at.isoformat() if evidence_item and evidence_item.reviewed_at else None
            if verified:
                verified_total += 1
            rows.append({
                "id": check_key,
                "status": status_value,
                "verified": verified,
                "evidence_ref": evidence_ref,
                "verified_by": verified_by,
                "verified_at": verified_at,
            })
        documents[document_key] = {"id": document_key, "checks": rows}

    open_findings = latest_assessment.open_findings if latest_assessment else None
    pen_test_status = latest_assessment.status if latest_assessment else "not_tested"
    pen_test = {
        "status": "passed" if latest_test else pen_test_status,
        "open_findings": open_findings,
        "report_reference": latest_assessment.report_reference if latest_assessment else "",
        "verified_by": (latest_test.reviewed_by.display_name or latest_test.reviewed_by.email) if latest_test and latest_test.reviewed_by_id else "",
        "submitted_at": latest_assessment.submitted_at.isoformat() if latest_assessment else None,
    }
    all_checks_verified = verified_total == required_total
    return {
        "documents": documents,
        "threat_map": {
            "entries": [{"id": key, "risk_rating": "not_assessed", "assessment_date": None} for key in sorted(SECURITY_CHECKS["threatMap"]) if key != "penetration_test"],
            "penetration_test": pen_test,
            "open_findings": open_findings,
        },
        "launch_readiness": {
            "verified": verified_total,
            "required": required_total,
            "ready": all_checks_verified and bool(latest_test) and open_findings == 0,
            "all_controls_verified": all_checks_verified,
        },
    }


def models_q_valid(now, field="valid_until"):
    from django.db.models import Q
    return Q(**{f"{field}__isnull": True}) | Q(**{f"{field}__gt": now})
