from rest_framework.throttling import UserRateThrottle


class CampaignMediaUploadThrottle(UserRateThrottle):
    """Per-authenticated-user limit for campaign images and videos."""
    scope = "campaign_media_upload"


class CampaignEvidenceUploadThrottle(UserRateThrottle):
    """Stricter per-user limit for private identity/beneficiary evidence."""
    scope = "campaign_evidence_upload"
