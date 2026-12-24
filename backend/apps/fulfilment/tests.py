from decimal import Decimal

from cryptography.fernet import Fernet
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APITestCase

from apps.accounts.models import User
from apps.campaigns.models import Campaign, CampaignRewardTier
from apps.finance.models import DonationIntent
from .models import RewardOrder, RewardSurveyQuestion
from .serializers import BackerRewardOrderSerializer, CreatorRewardOrderSerializer
from .services import (
    create_reward_order_for_confirmed_donation,
    submit_shipping_address,
    submit_survey,
    update_fulfilment_status,
)


PASSWORD = "Bridge-Fulfilment-Test-Password-2026!"
