from rest_framework.throttling import UserRateThrottle


class OrganizationEvidenceUploadThrottle(UserRateThrottle):
    """Limit private organization verification document uploads per user."""
    scope = "organization_evidence_upload"
