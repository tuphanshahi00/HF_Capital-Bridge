"""Payment quote, attempt and trusted provider-event services.

No adapter in this project currently initiates real Khalti/eSewa/etc. checkout.
A mock event is retained for isolated tests and can never post a ledger entry.
"""
import hashlib
import uuid
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.campaigns.models import Campaign, CampaignRewardAddOn, CampaignRewardTier
from apps.finance.models import DonationIntent
from apps.finance.services import create_donation_intent, money
from .models import PaymentAttempt, PaymentQuote, ProviderEvent
from .providers import ProviderNotConfigured, ProviderRegistry


MAX_MOCK_PROVIDER_EVENT_BYTES = 64 * 1024
MAX_PROVIDER_EVENT_ID_LENGTH = 180
MAX_PROVIDER_SIGNATURE_LENGTH = 128


def available_checkout_providers():
    """Return only providers with a fully implemented, enabled checkout adapter."""
    # No real provider adapter is approved/configured in this source package.
    return []


@transaction.atomic
def create_payment_quote(
    *, supporter, campaign_id, amount_npr, currency="NPR", reward_tier_id=None,
    add_ons=None, anonymous=False, donor_display_name="", message_to_creator="",
):
    if str(currency).upper() != "NPR":
        raise ValidationError({"currency": "Only NPR quotes are currently available."})
    try:
        campaign = Campaign.objects.select_for_update(of=("self",)).get(pk=campaign_id)
    except (Campaign.DoesNotExist, ValueError):
        raise ValidationError({"campaign_id": "The selected campaign could not be found."})
    if campaign.status != Campaign.Status.ACTIVE or campaign.payment_eligibility != Campaign.PaymentEligibility.ENABLED:
        raise ValidationError({"campaign_id": "This campaign is not currently accepting contributions."})
    if campaign.campaign_model not in {Campaign.Model.DONATION, Campaign.Model.REWARD} or campaign.currency != "NPR":
        raise ValidationError({"campaign_id": "This campaign is not enabled for NPR contributions."})

    amount = money(amount_npr, field="amount_npr")
    minimum = money(getattr(settings, "PAYMENT_MINIMUM_AMOUNT_NPR", "10.00"), field="minimum_amount_npr")
    maximum_raw = getattr(settings, "PAYMENT_MAXIMUM_AMOUNT_NPR", "")
    maximum = money(maximum_raw, field="maximum_amount_npr") if str(maximum_raw).strip() else None
    if amount < minimum:
        raise ValidationError({"amount_npr": f"The minimum contribution is NPR {minimum}."})
    if maximum is not None and amount > maximum:
        raise ValidationError({"amount_npr": f"The maximum contribution is NPR {maximum}."})

    selected_tier = None
    line_items = []
    selected_add_on_snapshot = []
    if reward_tier_id:
        if campaign.campaign_model != Campaign.Model.REWARD:
            raise ValidationError({"reward_tier_id": "A reward tier is not valid for this campaign model."})
        try:
            selected_tier = CampaignRewardTier.objects.select_for_update(of=("self",)).get(
                pk=reward_tier_id, campaign=campaign, is_active=True,
            )
        except (CampaignRewardTier.DoesNotExist, ValueError):
            raise ValidationError({"reward_tier_id": "The selected reward tier is unavailable."})
        if amount < selected_tier.amount:
            raise ValidationError({"amount_npr": "Contribution must be at least the selected reward amount."})
        if selected_tier.quantity_limit is not None:
            reserved = DonationIntent.objects.filter(
                reward_tier=selected_tier,
                status__in=(DonationIntent.Status.CREATED, DonationIntent.Status.PENDING, DonationIntent.Status.SUCCEEDED),
            ).count()
            if reserved >= selected_tier.quantity_limit:
                raise ValidationError({"reward_tier_id": "The selected reward tier is sold out."})
        line_items.append({"id": str(selected_tier.pk), "type": "reward", "label": selected_tier.title, "amount_npr": str(selected_tier.amount)})
        additional = amount - selected_tier.amount
        if additional > 0:
            line_items.append({"id": "additional-contribution", "type": "contribution", "label": "Additional contribution", "amount_npr": str(additional)})

        if add_ons is not None and not isinstance(add_ons, (list, tuple)):
            raise ValidationError({"add_ons": "Add-on selections must be a list."})
        seen = set()
        for item in add_ons or []:
            if not isinstance(item, dict):
                raise ValidationError({"add_ons": "Each add-on selection must be an object."})
            item_id = str(item.get("id") or item.get("reward_add_on_id") or "")
            if not item_id or item_id in seen:
                raise ValidationError({"add_ons": "Add-on selections must contain unique valid IDs."})
            seen.add(item_id)
            raw_quantity = item.get("quantity", 1)
            if isinstance(raw_quantity, bool):
                raise ValidationError({"add_ons": "Add-on quantity must be a whole number."})
            try:
                quantity = int(raw_quantity)
            except (TypeError, ValueError):
                raise ValidationError({"add_ons": "Add-on quantity must be a whole number."})
            if str(raw_quantity).strip() not in {str(quantity), f"{quantity}.0"}:
                raise ValidationError({"add_ons": "Add-on quantity must be a whole number."})
            if quantity < 1 or quantity > 10:
                raise ValidationError({"add_ons": "Add-on quantity must be between 1 and 10."})
            try:
                add_on = CampaignRewardAddOn.objects.get(pk=item_id, reward_tier=selected_tier)
            except (CampaignRewardAddOn.DoesNotExist, ValueError):
                raise ValidationError({"add_ons": "An add-on does not belong to the selected reward."})
            line_amount = add_on.amount * quantity
            amount += line_amount
            line_items.append({"id": str(add_on.pk), "type": "add_on", "label": add_on.title, "amount_npr": str(line_amount), "quantity": quantity})
            selected_add_on_snapshot.append({
                "id": str(add_on.pk), "quantity": quantity,
                "title_snapshot": add_on.title,
                "unit_amount_npr": str(add_on.amount),
            })
    else:
        if add_ons:
            raise ValidationError({"add_ons": "Add-ons require a selected reward tier."})
        line_items.append({"id": "contribution", "type": "contribution", "label": "Campaign contribution", "amount_npr": str(amount)})

    amount = money(amount, field="total_npr")
    # Platform fee and processing fee are intentionally zero until the commercial
    # fee model and provider rates are formally approved. No fee is inferred.
    quote = PaymentQuote.objects.create(
        supporter=supporter,
        campaign=campaign,
        reward_tier=selected_tier,
        currency="NPR",
        subtotal=amount,
        platform_fee=Decimal("0.00"),
        processing_fee=Decimal("0.00"),
        total=amount,
        line_items=line_items,
        selected_add_ons=selected_add_on_snapshot,
        is_anonymous=bool(anonymous),
        donor_display_name="" if anonymous else str(donor_display_name or supporter.display_name or "").strip()[:120],
        message_to_creator=str(message_to_creator or "").strip()[:500],
        expires_at=timezone.now() + timedelta(seconds=600),
    )
    return quote


@transaction.atomic
def initiate_payment_from_quote(*, quote_id, supporter, provider, idempotency_key):
    """Create no donation/attempt unless a real checkout adapter is configured.

    Current provider registry deliberately rejects all production providers; this
    makes the API safe to expose without pretending to have merchant onboarding.
    """
    if not idempotency_key or len(idempotency_key) > 128:
        raise ValidationError("A valid idempotency key is required.")
    quote = PaymentQuote.objects.select_for_update(of=("self",)).filter(pk=quote_id, supporter=supporter).first()
    if not quote:
        raise ValidationError({"quote_id": "The quote was not found for this account."})
    if quote.status != PaymentQuote.Status.OPEN or quote.expires_at <= timezone.now():
        if quote.status == PaymentQuote.Status.OPEN:
            quote.status = PaymentQuote.Status.EXPIRED
            quote.save(update_fields=["status"])
        raise ValidationError({"quote_id": "This quote has expired or has already been used."})
    adapter = ProviderRegistry.get(provider)
    if not hasattr(adapter, "create_checkout_session"):
        raise ProviderNotConfigured(f"{provider!r} is verified for tests only or has no checkout implementation.")
    # Future provider-specific adapters must implement and test their checkout
    # session contract before the following state transition is enabled.
    raise ProviderNotConfigured(f"{provider!r} checkout is not enabled for this merchant account.")


@transaction.atomic
def create_payment_attempt(*, donation_id, provider, idempotency_key, expires_at=None):
    """Create a local mock attempt safely and make retries truly idempotent.

    Existing attempts are returned before checking the donation's current state;
    this lets a retried request retrieve the original attempt after a later state
    transition without creating another payment or failing with a false conflict.
    """
    key = str(idempotency_key or "").strip()
    provider_code = str(provider or "").strip().lower()
    if not key or len(key) > 128:
        raise ValidationError("A valid idempotency key is required.")
    if not provider_code:
        raise ValidationError({"provider": "Choose a configured payment provider."})

    try:
        donation = DonationIntent.objects.select_for_update(of=("self",)).get(pk=donation_id)
    except (DonationIntent.DoesNotExist, ValueError, TypeError):
        raise ValidationError({"donation_id": "The donation intent could not be found."})

    def return_matching_existing(existing):
        if (
            existing.donation_id != donation.pk
            or existing.provider != provider_code
            or existing.amount != donation.amount
            or existing.currency != donation.currency
        ):
            raise ValidationError("Idempotency key was already used for another payment attempt.")
        return existing, False

    existing = PaymentAttempt.objects.filter(idempotency_key=key).first()
    if existing:
        return return_matching_existing(existing)

    if donation.status not in {DonationIntent.Status.CREATED, DonationIntent.Status.PENDING}:
        raise ValidationError("This donation intent is not available for a new payment attempt.")
    if donation.currency != "NPR" or donation.amount <= 0:
        raise ValidationError("Only positive NPR payment attempts are supported.")

    adapter = ProviderRegistry.get(provider_code)
    now = timezone.now()
    expiry = expires_at or (now + timedelta(minutes=15))
    if not timezone.is_aware(expiry) or expiry <= now:
        raise ValidationError({"expires_at": "Payment attempt expiry must be a future timezone-aware timestamp."})
    if expiry > now + timedelta(hours=24):
        raise ValidationError({"expires_at": "Payment attempt expiry cannot be more than 24 hours away."})

    try:
        with transaction.atomic():
            attempt = PaymentAttempt.objects.create(
                donation=donation,
                provider=adapter.name,
                amount=donation.amount,
                currency=donation.currency,
                merchant_reference=f"CB-{uuid.uuid4().hex[:24].upper()}",
                idempotency_key=key,
                expires_at=expiry,
                status=PaymentAttempt.Status.PENDING,
            )
    except IntegrityError:
        # A competing request may have won the unique idempotency-key insert.
        # Roll back only to the savepoint, then return its exact attempt if the
        # key was used for the same donation/provider tuple.
        existing = PaymentAttempt.objects.filter(idempotency_key=key).first()
        if existing:
            return return_matching_existing(existing)
        raise

    if donation.status == DonationIntent.Status.CREATED:
        donation.status = DonationIntent.Status.PENDING
        donation.save(update_fields=["status", "updated_at"])
    return attempt, True


@transaction.atomic
def record_mock_provider_event(*, attempt_id, event_id, raw_body, signature):
    """Persist a bounded mock event inbox record; mock events never confirm money."""
    normalized_event_id = str(event_id or "").strip()
    if not normalized_event_id or len(normalized_event_id) > MAX_PROVIDER_EVENT_ID_LENGTH:
        raise ValidationError({"event_id": "A provider event ID of 1 to 180 characters is required."})
    if not isinstance(raw_body, (bytes, bytearray)):
        raise ValidationError({"raw_body": "Provider event payload must be raw bytes."})
    if not raw_body:
        raise ValidationError({"raw_body": "Provider event payload cannot be empty."})
    if len(raw_body) > MAX_MOCK_PROVIDER_EVENT_BYTES:
        raise ValidationError({"raw_body": "Provider event payload exceeds the 64 KiB sandbox limit."})
    raw_body = bytes(raw_body)
    normalized_signature = str(signature or "").strip()
    if len(normalized_signature) > MAX_PROVIDER_SIGNATURE_LENGTH:
        raise ValidationError({"signature": "Provider signature exceeds the supported length."})

    attempt = PaymentAttempt.objects.select_for_update(of=("self",)).get(pk=attempt_id)
    adapter = ProviderRegistry.get(attempt.provider)
    valid = adapter.verify(raw_body, normalized_signature)
    digest = hashlib.sha256(raw_body).hexdigest()
    try:
        with transaction.atomic():
            event = ProviderEvent.objects.create(
                attempt=attempt, provider=attempt.provider, event_id=normalized_event_id,
                payload_sha256=digest, signature_valid=valid,
                processing_status=(ProviderEvent.ProcessingStatus.VERIFIED if valid else ProviderEvent.ProcessingStatus.REJECTED),
            )
        created = True
    except IntegrityError:
        event = ProviderEvent.objects.get(provider=attempt.provider, event_id=normalized_event_id)
        if event.attempt_id != attempt.pk or event.payload_sha256 != digest:
            raise ValidationError("Provider event ID was replayed with different content or attempt.")
        created = False
    return event, created
