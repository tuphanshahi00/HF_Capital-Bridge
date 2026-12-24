import uuid
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.db import IntegrityError, transaction
from django.utils import timezone

from apps.campaigns.models import Campaign, CampaignRewardTier
from apps.community.models import Notification
from apps.community.services import notify_user
from .models import RewardFulfilmentEvent, RewardOrder, RewardOrderAddOn, RewardSurveyQuestion
from .private_data import decrypt_private_payload, encrypt_private_payload


FULFILMENT_TRANSITIONS = {
    RewardOrder.Status.PROCESSING: {RewardOrder.Status.READY_TO_SHIP, RewardOrder.Status.ISSUE},
    RewardOrder.Status.READY_TO_SHIP: {RewardOrder.Status.SHIPPED, RewardOrder.Status.ISSUE},
    RewardOrder.Status.SHIPPED: {RewardOrder.Status.DELIVERED, RewardOrder.Status.ISSUE},
    RewardOrder.Status.ISSUE: {RewardOrder.Status.PROCESSING, RewardOrder.Status.READY_TO_SHIP},
}


def _current_survey_question_snapshot(*, campaign, reward_tier):
    base = RewardSurveyQuestion.objects.filter(
        campaign=campaign, reward_tier__isnull=True, is_active=True
    )
    tier_specific = RewardSurveyQuestion.objects.filter(
        campaign=campaign, reward_tier=reward_tier, is_active=True
    )
    questions = (base | tier_specific).distinct().order_by("sort_order", "created_at")
    return [
        {
            "id": str(question.pk),
            "label": question.label,
            "type": question.field_type,
            "options": question.options or [],
            "required": question.required,
        }
        for question in questions
    ]


def _initial_order_status(*, campaign, reward_tier, survey_questions=None):
    questions = survey_questions if survey_questions is not None else _current_survey_question_snapshot(
        campaign=campaign, reward_tier=reward_tier
    )
    if any(question.get("required") for question in questions):
        return RewardOrder.Status.AWAITING_SURVEY
    if reward_tier.requires_shipping:
        return RewardOrder.Status.ADDRESS_REQUIRED
    return RewardOrder.Status.PROCESSING


@transaction.atomic
def create_reward_order_for_confirmed_donation(*, donation):
    """Create a reward order only from the trusted, verified-payment posting path."""
    donation = donation.__class__.objects.select_for_update(of=("self",)).select_related(
        "campaign", "supporter", "reward_tier"
    ).get(pk=donation.pk)
    if donation.status != donation.Status.SUCCEEDED or not donation.confirmed_at:
        raise ValidationError("A reward order can only be created from a server-confirmed contribution.")
    if not donation.reward_tier_id:
        return None, False
    if donation.campaign.campaign_model != Campaign.Model.REWARD:
        raise ValidationError("A reward tier cannot be attached to a non-reward campaign.")
    existing = RewardOrder.objects.filter(donation=donation).first()
    if existing:
        return existing, False
    tier = CampaignRewardTier.objects.select_for_update(of=("self",)).get(pk=donation.reward_tier_id)
    survey_snapshot = _current_survey_question_snapshot(campaign=donation.campaign, reward_tier=tier)
    status = _initial_order_status(campaign=donation.campaign, reward_tier=tier, survey_questions=survey_snapshot)
    order = RewardOrder.objects.create(
        order_reference=f"CBR-{uuid.uuid4().hex[:18].upper()}",
        donation=donation,
        campaign=donation.campaign,
        supporter=donation.supporter,
        reward_tier=tier,
        reward_title_snapshot=tier.title,
        quantity=1,
        amount=donation.amount,
        currency=donation.currency,
        status=status,
        shipping_required=tier.requires_shipping,
        survey_questions_snapshot=survey_snapshot,
    )
    for snapshot in donation.selected_add_ons.all():
        RewardOrderAddOn.objects.create(
            order=order,
            title_snapshot=snapshot.title_snapshot,
            unit_amount=snapshot.unit_amount,
            quantity=snapshot.quantity,
        )
    notify_user(
        recipient=donation.supporter,
        kind=Notification.Kind.REWARD_ORDER,
        title="Your reward order is ready",
        message=f"Your {tier.title} reward for {donation.campaign.title} has been recorded.",
        target_path="/backer/rewards",
        dedupe_key=f"reward-order-created:{order.pk}",
    )
    return order, True


def survey_questions_for_order(order):
    """Return the immutable question set presented when this reward order was created.

    Legacy orders with a NULL snapshot fall back to currently active campaign questions.
    New orders always store a list, including an empty list, so later edits never alter
    an existing supporter's survey contract.
    """
    if order.survey_questions_snapshot is not None:
        return list(order.survey_questions_snapshot)
    return _current_survey_question_snapshot(campaign=order.campaign, reward_tier=order.reward_tier)


def serialize_survey_questions(order):
    return survey_questions_for_order(order)


@transaction.atomic
def submit_survey(*, order, supporter, answers):
    order = RewardOrder.objects.select_for_update(of=("self",)).select_related("campaign", "reward_tier").get(pk=order.pk)
    if order.supporter_id != supporter.pk:
        raise ValidationError("This reward order does not belong to your account.")
    if order.status in {RewardOrder.Status.SHIPPED, RewardOrder.Status.DELIVERED, RewardOrder.Status.CANCELLED}:
        raise ValidationError("This order no longer accepts survey responses.")
    if not isinstance(answers, dict):
        raise ValidationError({"answers": "Survey answers must be an object."})
    questions = survey_questions_for_order(order)
    known = {str(question.get("id")): question for question in questions if question.get("id")}
    if set(str(key) for key in answers) - set(known):
        raise ValidationError({"answers": "One or more submitted questions are not part of this order's survey."})
    normalized = {}
    total_length = 0
    for key, question in known.items():
        value = answers.get(key, "")
        if isinstance(value, (dict, list, tuple, set)):
            raise ValidationError({"answers": [f"{key}: Answers must be simple text values."]})
        value = str(value).strip() if value is not None else ""
        if len(value) > 5000:
            raise ValidationError({"answers": [f"{key}: An answer cannot exceed 5,000 characters."]})
        total_length += len(value)
        if total_length > 12000:
            raise ValidationError({"answers": "The combined survey response is too large."})
        if question.get("required") and not value:
            raise ValidationError({"answers": [f"{key}: This answer is required."]})
        question_type = question.get("type")
        if question_type == RewardSurveyQuestion.FieldType.EMAIL and value:
            try:
                validate_email(value)
            except ValidationError:
                raise ValidationError({"answers": [f"{key}: Enter a valid email address."]})
        if question_type == RewardSurveyQuestion.FieldType.NUMBER and value:
            try:
                numeric_value = Decimal(value)
                if not numeric_value.is_finite() or abs(numeric_value) > Decimal("1000000000000"):
                    raise InvalidOperation
            except (InvalidOperation, ValueError):
                raise ValidationError({"answers": [f"{key}: Enter a valid finite number within the supported range."]})
        if question_type == RewardSurveyQuestion.FieldType.CHOICE and value and value not in [str(option.get("value") if isinstance(option, dict) else option) for option in (question.get("options") or [])]:
            raise ValidationError({"answers": [f"{key}: Choose one of the available options."]})
        normalized[key] = value
    order.survey_ciphertext = encrypt_private_payload(normalized)
    order.survey_submitted_at = timezone.now()
    order.status = _next_ready_status(order, survey_complete=True)
    order.save(update_fields=["survey_ciphertext", "survey_submitted_at", "status", "updated_at"])
    RewardFulfilmentEvent.objects.create(
        order=order, actor=supporter, from_status="", to_status=order.status,
        note="Supporter survey submitted.",
    )
    return order


def _next_ready_status(order, *, survey_complete=None, address_complete=None):
    survey_done = survey_complete if survey_complete is not None else bool(order.survey_submitted_at)
    address_done = address_complete if address_complete is not None else bool(order.shipping_submitted_at)
    required_survey = any(question.get("required") for question in survey_questions_for_order(order))
    if required_survey and not survey_done:
        return RewardOrder.Status.AWAITING_SURVEY
    if order.shipping_required and not address_done:
        return RewardOrder.Status.ADDRESS_REQUIRED
    return RewardOrder.Status.PROCESSING


@transaction.atomic
def submit_shipping_address(*, order, supporter, address):
    order = RewardOrder.objects.select_for_update(of=("self",)).select_related("campaign", "reward_tier").get(pk=order.pk)
    if order.supporter_id != supporter.pk:
        raise ValidationError("This reward order does not belong to your account.")
    if not order.shipping_required:
        raise ValidationError("This reward does not require a delivery address.")
    if order.status in {RewardOrder.Status.SHIPPED, RewardOrder.Status.DELIVERED, RewardOrder.Status.CANCELLED}:
        raise ValidationError("This order no longer accepts shipping details.")
    if not isinstance(address, dict):
        raise ValidationError({"shipping_address": "Shipping details must be an object."})
    allowed_fields = {"recipient_name", "address_line1", "address_line2", "city", "district", "postal_code", "phone", "country"}
    if set(address) - allowed_fields:
        raise ValidationError({"shipping_address": "Unexpected shipping fields were supplied."})
    required = ("recipient_name", "address_line1", "city", "district", "phone")
    normalized = {key: str(address.get(key) or "").strip() for key in required}
    for key in required:
        if not normalized[key]:
            raise ValidationError({"shipping_address": [f"{key}: This field is required."]})
    max_lengths = {"recipient_name": 180, "address_line1": 240, "city": 120, "district": 120, "phone": 24}
    for key, limit in max_lengths.items():
        if len(normalized[key]) > limit:
            raise ValidationError({"shipping_address": [f"{key}: This field cannot exceed {limit} characters."]})
    phone = "".join(ch for ch in normalized["phone"] if ch.isdigit() or ch == "+")
    if len("".join(ch for ch in phone if ch.isdigit())) < 7 or len("".join(ch for ch in phone if ch.isdigit())) > 15:
        raise ValidationError({"shipping_address": ["phone: Enter a valid phone number."]})
    country = str(address.get("country") or "Nepal").strip()
    if country.lower() not in {"nepal", "np"}:
        raise ValidationError({"shipping_address": ["country: Shipping currently supports Nepal only."]})
    address_line2 = str(address.get("address_line2") or "").strip()
    postal_code = str(address.get("postal_code") or "").strip()
    if len(address_line2) > 240 or len(postal_code) > 24:
        raise ValidationError({"shipping_address": ["address_line2: Address line 2 or postal code is too long."]})
    normalized.update({
        "address_line2": address_line2,
        "postal_code": postal_code,
        "country": "Nepal",
        "phone": phone,
    })
    order.shipping_ciphertext = encrypt_private_payload(normalized)
    order.shipping_submitted_at = timezone.now()
    order.status = _next_ready_status(order, address_complete=True)
    order.save(update_fields=["shipping_ciphertext", "shipping_submitted_at", "status", "updated_at"])
    RewardFulfilmentEvent.objects.create(
        order=order, actor=supporter, from_status="", to_status=order.status,
        note="Supporter submitted shipping details.",
    )
    return order


def decrypt_order_shipping(order):
    return decrypt_private_payload(order.shipping_ciphertext)


@transaction.atomic
def update_fulfilment_status(*, order, actor, next_status, tracking_number="", carrier=""):
    order = RewardOrder.objects.select_for_update(of=("self",)).select_related("campaign", "supporter").get(pk=order.pk)
    allowed = FULFILMENT_TRANSITIONS.get(order.status, set())
    if next_status not in allowed:
        raise ValidationError({"fulfilment_status": f"Transition from {order.status} to {next_status} is not allowed."})
    if next_status == RewardOrder.Status.READY_TO_SHIP:
        if order.shipping_required and not order.shipping_submitted_at:
            raise ValidationError("A shipping address is required before preparing this order.")
        if any(question.get("required") for question in survey_questions_for_order(order)) and not order.survey_submitted_at:
            raise ValidationError("Required survey answers must be submitted before preparing this order.")
    tracking_number = str(tracking_number or "").strip()[:180]
    carrier = str(carrier or "").strip()[:100]
    if next_status == RewardOrder.Status.SHIPPED and not tracking_number:
        raise ValidationError({"tracking_number": "A tracking reference is required before marking an order as shipped."})
    previous = order.status
    order.status = next_status
    order.tracking_number = tracking_number
    order.carrier = carrier
    order.save(update_fields=["status", "tracking_number", "carrier", "updated_at"])
    RewardFulfilmentEvent.objects.create(
        order=order, actor=actor, from_status=previous, to_status=next_status,
        note="Creator updated reward fulfilment status.",
        carrier_snapshot=carrier, tracking_snapshot=tracking_number,
    )
    notify_user(
        recipient=order.supporter,
        kind=Notification.Kind.FULFILMENT,
        title="Reward delivery update",
        message=f"Your {order.reward_title_snapshot} order is now {next_status.replace('_', ' ')}.",
        target_path="/backer/rewards",
        dedupe_key=f"fulfilment:{order.pk}:{order.updated_at.isoformat()}:{next_status}",
    )
    return order
