"""Release policy for campaign categories in the current product specification."""

from .models import Campaign

LIVE_CAMPAIGN_MODELS = (Campaign.Model.DONATION, Campaign.Model.REWARD)
FUTURE_CAMPAIGN_MODELS = (Campaign.Model.EQUITY,)
LEGACY_DISABLED_CAMPAIGN_MODELS = (Campaign.Model.LENDING,)

CAMPAIGN_CATEGORY_CATALOG = (
    {"key": Campaign.Model.DONATION, "label": "Donation", "status": "live"},
    {"key": Campaign.Model.REWARD, "label": "Reward-based", "status": "live"},
    {"key": Campaign.Model.EQUITY, "label": "Equity-based", "status": "coming_soon"},
)


def is_campaign_model_available(model):
    """Only donation and reward campaigns may be created/edited in this release."""
    return model in LIVE_CAMPAIGN_MODELS
