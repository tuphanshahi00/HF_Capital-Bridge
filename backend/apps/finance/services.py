"""Transactional financial workflows for Capital Bridge.

This module contains no provider HTTP calls and never treats a browser redirect as
proof of payment. A trusted provider adapter must verify a server-to-server event
before calling ``process_verified_payment_event``.
"""
from decimal import Decimal, InvalidOperation

from django.core.exceptions import PermissionDenied, ValidationError
from django.db import IntegrityError, transaction
from django.db.models import Sum
from django.utils import timezone

from apps.accounts.permissions import user_has_staff_role
from apps.campaigns.models import Campaign, CampaignRewardAddOn, CampaignRewardTier
from apps.organizations.models import OrganizationMembership
from .models import (
    DonationIntent,
    DonationIntentAddOn,
    LedgerAccount,
    LedgerEntry,
    LedgerTransaction,
    PayoutRequest,
    RefundRecord,
    ledger_posting_context,
)

CENT = Decimal("0.01")
MAX_MONEY = Decimal("999999999999.99")
FINANCE_ROLES = ("finance_reviewer", "administrator")


def money(value, *, allow_zero=False, field="amount"):
    try:
        amount = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        raise ValidationError({field: "Enter a valid decimal amount."})
    if not amount.is_finite() or amount > MAX_MONEY:
        raise ValidationError({field: "Amount is outside the supported range."})
    if amount != amount.quantize(CENT):
        raise ValidationError({field: "Amounts may contain no more than two decimal places."})
    if amount < 0 or (amount == 0 and not allow_zero):
        raise ValidationError({field: "Amount must be greater than zero."})
    return amount


def require_finance_reviewer(actor):
    if not any(user_has_staff_role(actor, role) for role in FINANCE_ROLES):
        raise PermissionDenied("An active finance-reviewer or administrator role is required.")


def _account(code):
    try:
        account = LedgerAccount.objects.get(code=code, is_active=True, currency="NPR")
    except LedgerAccount.DoesNotExist:
        raise ValidationError(f"Required chart-of-accounts entry is missing or inactive: {code}.")
    return account


def _validate_idempotency_key(value):
    if not isinstance(value, str) or not value.strip() or len(value.strip()) > 128:
        raise ValidationError("A valid idempotency key is required (1–128 characters).")
    return value.strip()


def _existing_ledger_transaction(*, idempotency_key, reference_type, reference_id, description, currency, normalized):
    existing = LedgerTransaction.objects.filter(idempotency_key=idempotency_key).first()
    if not existing:
        return None
    if (
        existing.reference_type != reference_type
        or existing.reference_id != str(reference_id)
        or existing.description != description
        or existing.currency != currency
    ):
        raise ValidationError("Ledger idempotency key was reused for a different transaction.")
    stored = list(existing.entries.select_related("account").all())
    expected = sorted(
        (str(account.pk), str(campaign.pk) if campaign else "", debit, credit)
        for account, campaign, debit, credit in normalized
    )
    actual = sorted(
        (str(entry.account_id), str(entry.campaign_id or ""), entry.debit, entry.credit)
        for entry in stored
    )
    if expected != actual:
        raise ValidationError("Ledger idempotency key was reused with different journal lines.")
    return existing


@transaction.atomic
def create_donation_intent(
    *, campaign, amount=None, idempotency_key, supporter=None, donor_display_name="",
    message_to_creator="", is_anonymous=False, reward_tier_id=None, add_ons=None,
):
    """Create a donation intention and snapshot selected reward add-ons.

    For reward tiers, the server computes the amount from current tier/add-on prices;
    client-provided totals are ignored.
    """
    key = _validate_idempotency_key(idempotency_key)
    if campaign.status != Campaign.Status.ACTIVE or campaign.payment_eligibility != Campaign.PaymentEligibility.ENABLED:
        raise ValidationError("This campaign is not currently eligible to receive contributions.")
    if campaign.campaign_model not in {Campaign.Model.DONATION, Campaign.Model.REWARD}:
        raise ValidationError("This campaign model is not enabled for contributions.")
    if campaign.currency != "NPR":
        raise ValidationError("Only NPR contributions are currently enabled.")

    selected_tier = None
    selected_add_ons = []
    add_on_total = Decimal("0.00")
    if reward_tier_id:
        if campaign.campaign_model != Campaign.Model.REWARD:
            raise ValidationError({"reward_tier_id": "Reward tiers can only be selected for reward campaigns."})
        try:
            selected_tier = CampaignRewardTier.objects.select_for_update(of=("self",)).get(
                pk=reward_tier_id, campaign=campaign, is_active=True
            )
        except CampaignRewardTier.DoesNotExist:
            raise ValidationError({"reward_tier_id": "The selected reward tier is not available."})
        if selected_tier.quantity_limit is not None:
            claimed = DonationIntent.objects.filter(
                reward_tier=selected_tier,
                status__in=(DonationIntent.Status.CREATED, DonationIntent.Status.PENDING, DonationIntent.Status.SUCCEEDED),
            ).count()
            if claimed >= selected_tier.quantity_limit:
                raise ValidationError({"reward_tier_id": "This reward tier has reached its available quantity."})
        # `amount` is the supporter-selected base pledge (at least the reward price).
        # Add-on prices and quantities are read from the database, never from the client.
        base_amount = money(amount if amount is not None else selected_tier.amount)
        if base_amount < selected_tier.amount:
            raise ValidationError({"amount": "The selected pledge must be at least the reward tier amount."})
        seen_add_on_ids = set()
        for selection in add_ons or []:
            if not isinstance(selection, dict):
                raise ValidationError({"add_ons": "Each add-on selection must be an object."})
            add_on_id = str(selection.get("id") or selection.get("reward_add_on_id") or "")
            quantity = selection.get("quantity", 1)
            if isinstance(quantity, bool):
                raise ValidationError({"add_ons": "Add-on quantity must be a whole number."})
            try:
                parsed_quantity = int(quantity)
            except (TypeError, ValueError):
                raise ValidationError({"add_ons": "Add-on quantity must be a whole number."})
            if str(quantity).strip() not in {str(parsed_quantity), f"{parsed_quantity}.0"}:
                raise ValidationError({"add_ons": "Add-on quantity must be a whole number."})
            quantity = parsed_quantity
            if quantity < 1 or quantity > 10:
                raise ValidationError({"add_ons": "Add-on quantity must be between 1 and 10."})
            if add_on_id in seen_add_on_ids:
                raise ValidationError({"add_ons": "Duplicate add-ons are not allowed."})
            seen_add_on_ids.add(add_on_id)
            try:
                add_on = CampaignRewardAddOn.objects.get(pk=add_on_id, reward_tier=selected_tier)
            except (CampaignRewardAddOn.DoesNotExist, ValueError):
                raise ValidationError({"add_ons": "An add-on does not belong to the selected reward tier."})
            selected_add_ons.append((add_on, quantity))
            add_on_total += add_on.amount * quantity
        amount = base_amount + add_on_total
    else:
        if add_ons:
            raise ValidationError({"add_ons": "Add-ons require a selected reward tier."})
        amount = money(amount)

    amount = money(amount)
    display_name = "" if is_anonymous else str(donor_display_name or "").strip()[:120]
    clean_message = str(message_to_creator or "").strip()[:500]
    existing = DonationIntent.objects.filter(idempotency_key=key).first()
    if existing:
        expected_addons = sorted((str(add_on.pk), quantity) for add_on, quantity in selected_add_ons)
        stored_addons = sorted((str(item.reward_add_on_id), item.quantity) for item in existing.selected_add_ons.all())
        if (
            existing.campaign_id != campaign.pk
            or existing.amount != amount
            or existing.supporter_id != getattr(supporter, "pk", None)
            or existing.reward_tier_id != getattr(selected_tier, "pk", None)
            or existing.is_anonymous != bool(is_anonymous)
            or existing.donor_display_name != display_name
            or existing.message_to_creator != clean_message
            or stored_addons != expected_addons
        ):
            raise ValidationError("Idempotency key was already used for a different donation intent.")
        return existing, False

    try:
        with transaction.atomic():
            intent = DonationIntent.objects.create(
                campaign=campaign,
                supporter=supporter,
                reward_tier=selected_tier,
                amount=amount,
                currency="NPR",
                idempotency_key=key,
                donor_display_name=display_name,
                message_to_creator=clean_message,
                is_anonymous=bool(is_anonymous),
            )
            DonationIntentAddOn.objects.bulk_create([
                DonationIntentAddOn(
                    donation=intent,
                    reward_add_on=add_on,
                    title_snapshot=add_on.title,
                    unit_amount=add_on.amount,
                    quantity=quantity,
                )
                for add_on, quantity in selected_add_ons
            ])
        return intent, True
    except IntegrityError:
        existing = DonationIntent.objects.filter(idempotency_key=key).first()
        if existing:
            expected_addons = sorted((str(add_on.pk), quantity) for add_on, quantity in selected_add_ons)
            stored_addons = sorted((str(item.reward_add_on_id), item.quantity) for item in existing.selected_add_ons.all())
            same_request = (
                existing.campaign_id == campaign.pk
                and existing.amount == amount
                and existing.supporter_id == getattr(supporter, "pk", None)
                and existing.reward_tier_id == getattr(selected_tier, "pk", None)
                and existing.is_anonymous == bool(is_anonymous)
                and existing.donor_display_name == display_name
                and existing.message_to_creator == clean_message
                and stored_addons == expected_addons
            )
            if same_request:
                return existing, False
            raise ValidationError("Idempotency key was concurrently used for a different donation intent.")
        raise


@transaction.atomic
def transition_donation_intent(*, intent_id, new_status):
    allowed = {
        DonationIntent.Status.CREATED: {DonationIntent.Status.PENDING, DonationIntent.Status.CANCELLED},
        DonationIntent.Status.PENDING: {DonationIntent.Status.FAILED, DonationIntent.Status.CANCELLED},
        DonationIntent.Status.SUCCEEDED: {DonationIntent.Status.REFUNDED},
    }
    intent = DonationIntent.objects.select_for_update(of=("self",)).get(pk=intent_id)
    if new_status == DonationIntent.Status.SUCCEEDED:
        raise ValidationError("Only the verified provider-event processor can confirm a donation.")
    if new_status not in allowed.get(intent.status, set()):
        raise ValidationError(f"Invalid donation status transition: {intent.status} -> {new_status}.")
    intent.status = new_status
    intent.save(update_fields=["status", "updated_at"])
    return intent


@transaction.atomic
def post_ledger_transaction(*, idempotency_key, reference_type, reference_id, description, currency, lines):
    """Post balanced, campaign-attributed debit/credit lines atomically."""
    key = _validate_idempotency_key(idempotency_key)
    if currency != "NPR":
        raise ValidationError("Only NPR ledger transactions are enabled.")
    if not isinstance(lines, (list, tuple)) or len(lines) < 2:
        raise ValidationError("A ledger transaction requires at least two entries.")

    normalized = []
    total_debit = Decimal("0.00")
    total_credit = Decimal("0.00")
    for line in lines:
        try:
            account = LedgerAccount.objects.get(pk=line["account"].pk)
        except (KeyError, AttributeError, LedgerAccount.DoesNotExist):
            raise ValidationError("Every ledger line must reference an existing account.")
        campaign = line.get("campaign")
        try:
            debit = money(line.get("debit", "0.00"), allow_zero=True, field="debit")
            credit = money(line.get("credit", "0.00"), allow_zero=True, field="credit")
        except ValidationError:
            raise
        if not account.is_active or account.currency != currency:
            raise ValidationError("All ledger accounts must be active and use the transaction currency.")
        if (debit > 0) == (credit > 0):
            raise ValidationError("Each ledger line must have exactly one positive debit or credit.")
        if campaign is not None and not isinstance(campaign, Campaign):
            raise ValidationError("Ledger campaign attribution is invalid.")
        if campaign is not None and campaign.currency != currency:
            raise ValidationError("Ledger campaign currency must match the transaction currency.")
        total_debit += debit
        total_credit += credit
        normalized.append((account, campaign, debit, credit))

    if total_debit <= 0 or total_debit != total_credit:
        raise ValidationError("Ledger debits and credits must be equal and greater than zero.")

    clean_description = str(description)[:240]
    existing = _existing_ledger_transaction(
        idempotency_key=key,
        reference_type=reference_type,
        reference_id=reference_id,
        description=clean_description,
        currency=currency,
        normalized=normalized,
    )
    if existing:
        return existing, False

    try:
        with transaction.atomic(), ledger_posting_context():
            record = LedgerTransaction.objects.create(
                idempotency_key=key,
                reference_type=reference_type,
                reference_id=str(reference_id),
                description=clean_description,
                currency=currency,
            )
            for account, campaign, debit, credit in normalized:
                LedgerEntry.objects.create(
                    transaction=record, account=account, campaign=campaign, debit=debit, credit=credit,
                )
        return record, True
    except IntegrityError:
        existing = LedgerTransaction.objects.filter(idempotency_key=key).first()
        if existing:
            resolved = _existing_ledger_transaction(
                idempotency_key=key, reference_type=reference_type, reference_id=reference_id,
                description=clean_description, currency=currency, normalized=normalized,
            )
            return resolved, False
        raise


@transaction.atomic
def reverse_ledger_transaction(*, transaction_id, idempotency_key, reason):
    original = LedgerTransaction.objects.select_for_update(of=("self",)).get(pk=transaction_id)
    existing_reversal = LedgerTransaction.objects.filter(reversal_of=original).first()
    if existing_reversal:
        return existing_reversal, False
    if original.status != LedgerTransaction.Status.POSTED:
        raise ValidationError("Only a posted transaction can be reversed.")
    entries = list(original.entries.select_related("account", "campaign").all())
    reversal, created = post_ledger_transaction(
        idempotency_key=idempotency_key,
        reference_type="reversal",
        reference_id=original.pk,
        description=(f"Reversal: {reason}")[:240],
        currency=original.currency,
        lines=[
            {"account": e.account, "campaign": e.campaign, "debit": e.credit, "credit": e.debit}
            for e in entries
        ],
    )
    if created:
        with ledger_posting_context():
            reversal.reversal_of = original
            reversal.save(update_fields=["reversal_of"])
            original.status = LedgerTransaction.Status.REVERSED
            original.save(update_fields=["status"])
    return reversal, created


def campaign_available_balance(campaign):
    """Net campaign-payable balance after approved refund/payout reservations."""
    values = LedgerEntry.objects.filter(
        campaign=campaign, account__code="NPR-CAMPAIGN-PAYABLE",
    ).aggregate(debits=Sum("debit"), credits=Sum("credit"))
    return (values["credits"] or Decimal("0.00")) - (values["debits"] or Decimal("0.00"))


def campaign_financial_summary(campaign):
    payable = LedgerAccount.objects.filter(code="NPR-CAMPAIGN-PAYABLE", currency="NPR").first()
    if not payable:
        return {
            "gross_received_npr": Decimal("0.00"), "available_balance_npr": Decimal("0.00"),
            "paid_out_npr": Decimal("0.00"), "refunded_npr": Decimal("0.00"),
        }
    gross = LedgerEntry.objects.filter(
        campaign=campaign, account=payable, credit__gt=0,
        transaction__reference_type="donation", transaction__status=LedgerTransaction.Status.POSTED,
    ).aggregate(total=Sum("credit"))["total"] or Decimal("0.00")
    available = campaign_available_balance(campaign)
    paid_out = LedgerEntry.objects.filter(
        campaign=campaign, account__code="NPR-CASH-CLEARING", credit__gt=0,
        transaction__reference_type="payout-paid", transaction__status=LedgerTransaction.Status.POSTED,
    ).aggregate(total=Sum("credit"))["total"] or Decimal("0.00")
    refunded = LedgerEntry.objects.filter(
        campaign=campaign, account__code="NPR-CASH-CLEARING", credit__gt=0,
        transaction__reference_type="refund-paid", transaction__status=LedgerTransaction.Status.POSTED,
    ).aggregate(total=Sum("credit"))["total"] or Decimal("0.00")
    return {
        "gross_received_npr": gross,
        "available_balance_npr": available,
        "paid_out_npr": paid_out,
        "refunded_npr": refunded,
    }


@transaction.atomic
def process_verified_payment_event(
    *, event_id, confirmed_amount, confirmed_currency, merchant_reference, provider_reference,
):
    """Post a donation only after a trusted provider adapter has verified all fields.

    This is an internal service boundary, not a public callback. It explicitly refuses
    the mock provider so test fixtures can never create financial entries.
    """
    from apps.payments.models import PaymentAttempt, ProviderEvent

    event = ProviderEvent.objects.select_for_update(of=("self",)).select_related("attempt", "attempt__donation", "attempt__donation__campaign").get(pk=event_id)
    attempt = event.attempt
    donation = DonationIntent.objects.select_for_update(of=("self",)).select_related("campaign").get(pk=attempt.donation_id)
    if event.provider == PaymentAttempt.Provider.MOCK:
        raise ValidationError("Mock provider events can never confirm real contributions.")
    if not event.signature_valid or event.processing_status not in {
        ProviderEvent.ProcessingStatus.VERIFIED, ProviderEvent.ProcessingStatus.PROCESSED,
    }:
        raise ValidationError("Provider event has not passed signature verification.")
    if attempt.provider != event.provider:
        raise ValidationError("Provider event does not match the payment attempt provider.")
    if str(merchant_reference) != attempt.merchant_reference:
        raise ValidationError("Provider merchant reference does not match the payment attempt.")
    amount = money(confirmed_amount, field="confirmed_amount")
    if amount != attempt.amount or amount != donation.amount:
        raise ValidationError("Provider-confirmed amount does not match the server-side payment attempt.")
    if str(confirmed_currency).upper() != attempt.currency or attempt.currency != "NPR":
        raise ValidationError("Provider-confirmed currency does not match the server-side attempt.")
    provider_reference = str(provider_reference or "").strip()
    if not provider_reference or len(provider_reference) > 180:
        raise ValidationError("A valid provider transaction reference is required.")
    reused_reference = PaymentAttempt.objects.filter(
        provider=event.provider, provider_reference=provider_reference,
    ).exclude(pk=attempt.pk).exists()
    if reused_reference:
        raise ValidationError("This provider transaction reference is already attached to another payment attempt.")

    if attempt.status == PaymentAttempt.Status.SUCCEEDED:
        if attempt.provider_reference != str(provider_reference):
            raise ValidationError("This payment attempt was already confirmed with a different provider reference.")
        if event.processing_status != ProviderEvent.ProcessingStatus.PROCESSED:
            event.processing_status = ProviderEvent.ProcessingStatus.PROCESSED
            event.processed_at = event.processed_at or timezone.now()
            event.save(update_fields=["processing_status", "processed_at"])
        return attempt, False
    if attempt.status not in {PaymentAttempt.Status.CREATED, PaymentAttempt.Status.PENDING}:
        raise ValidationError("This payment attempt is no longer eligible for confirmation.")
    if donation.status not in {DonationIntent.Status.CREATED, DonationIntent.Status.PENDING}:
        raise ValidationError("This donation intent is no longer eligible for confirmation.")
    if donation.campaign.payment_eligibility != Campaign.PaymentEligibility.ENABLED:
        raise ValidationError("Campaign payment eligibility has been disabled.")

    cash = _account("NPR-CASH-CLEARING")
    payable = _account("NPR-CAMPAIGN-PAYABLE")
    ledger, created = post_ledger_transaction(
        idempotency_key=f"payment-confirm:{attempt.pk}",
        reference_type="donation",
        reference_id=donation.pk,
        description=f"Confirmed contribution for {donation.campaign.title}"[:240],
        currency="NPR",
        lines=[
            {"account": cash, "campaign": donation.campaign, "debit": amount},
            {"account": payable, "campaign": donation.campaign, "credit": amount},
        ],
    )
    if not created and attempt.status != PaymentAttempt.Status.SUCCEEDED:
        raise ValidationError("A ledger posting already exists for this payment attempt; manual reconciliation is required.")
    now = timezone.now()
    attempt.status = PaymentAttempt.Status.SUCCEEDED
    attempt.provider_reference = provider_reference
    attempt.confirmed_at = now
    attempt.failure_reason = ""
    try:
        with transaction.atomic():
            attempt.save(update_fields=["status", "provider_reference", "confirmed_at", "failure_reason", "updated_at"])
    except IntegrityError:
        raise ValidationError("This provider transaction reference was concurrently attached to another payment attempt.")
    donation.status = DonationIntent.Status.SUCCEEDED
    donation.provider = attempt.provider
    donation.provider_reference = str(provider_reference)[:180]
    donation.confirmed_at = now
    donation.save(update_fields=["status", "provider", "provider_reference", "confirmed_at", "updated_at"])
    # Reward orders and in-app notifications are created only inside this trusted
    # verified-payment service, after amount/currency/merchant/reference checks and ledger posting.
    from apps.community.models import Notification
    from apps.community.services import notify_user
    from apps.fulfilment.services import create_reward_order_for_confirmed_donation
    create_reward_order_for_confirmed_donation(donation=donation)
    if donation.supporter_id:
        notify_user(
            recipient=donation.supporter,
            kind=Notification.Kind.CONTRIBUTION,
            title="Your contribution is confirmed",
            message=f"Your contribution to {donation.campaign.title} has been confirmed by the payment service.",
            target_path="/backer/contributions",
            dedupe_key=f"contribution-confirmed:{donation.pk}",
        )
    creator_message = "An anonymous supporter contributed to your campaign." if donation.is_anonymous else (
        f"{donation.donor_display_name or donation.supporter.display_name or 'A supporter'} contributed to your campaign."
    )
    notify_user(
        recipient=donation.campaign.creator,
        kind=Notification.Kind.CONTRIBUTION,
        title="A contribution was confirmed",
        message=creator_message,
        target_path="/creator/backers",
        dedupe_key=f"creator-contribution:{donation.pk}",
    )
    event.processing_status = ProviderEvent.ProcessingStatus.PROCESSED
    event.processed_at = now
    event.save(update_fields=["processing_status", "processed_at"])
    return attempt, True


def _reserved_refund_amount(donation):
    return RefundRecord.objects.filter(
        donation=donation,
        status__in=(RefundRecord.Status.REQUESTED, RefundRecord.Status.APPROVED, RefundRecord.Status.PROCESSED),
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")


@transaction.atomic
def request_refund(*, donation_id, requester, amount=None, reason, idempotency_key):
    key = _validate_idempotency_key(idempotency_key)
    donation = DonationIntent.objects.select_for_update(of=("self",)).select_related("campaign").get(pk=donation_id)
    if donation.status != DonationIntent.Status.SUCCEEDED:
        raise ValidationError("Only a server-confirmed contribution can be refunded.")
    if donation.supporter_id != requester.pk:
        raise PermissionDenied("You can request a refund only for your own contribution.")
    clean_reason = str(reason or "").strip()
    if len(clean_reason) < 10 or len(clean_reason) > 500:
        raise ValidationError({"reason": "Provide a reason between 10 and 500 characters."})
    refund_amount = money(amount if amount is not None else donation.amount)
    existing = RefundRecord.objects.filter(idempotency_key=key).first()
    if existing:
        if existing.donation_id == donation.pk and existing.requested_by_id == requester.pk and existing.amount == refund_amount and existing.reason == clean_reason:
            return existing, False
        raise ValidationError("Idempotency key was already used for a different refund request.")
    remaining = donation.amount - _reserved_refund_amount(donation)
    if refund_amount > remaining:
        raise ValidationError({"amount": f"Refund exceeds the remaining refundable amount ({remaining} NPR)."})
    record = RefundRecord.objects.create(
        donation=donation, amount=refund_amount, reason=clean_reason,
        requested_by=requester, idempotency_key=key,
    )
    return record, True


@transaction.atomic
def review_refund(*, refund_id, reviewer, approve, note=""):
    require_finance_reviewer(reviewer)
    refund = RefundRecord.objects.select_for_update(of=("self",)).select_related("donation", "requested_by").get(pk=refund_id)
    campaign = Campaign.objects.select_for_update(of=("self",)).get(pk=refund.donation.campaign_id)
    if refund.status != RefundRecord.Status.REQUESTED:
        raise ValidationError("Only requested refunds can be reviewed.")
    if refund.requested_by_id == reviewer.pk:
        raise PermissionDenied("A refund requester cannot approve or reject their own request.")
    if approve:
        available = campaign_available_balance(campaign)
        if refund.amount > available:
            raise ValidationError({"amount": f"Campaign funds available for this refund are insufficient ({max(available, Decimal('0.00'))} NPR)."})
        refund_account = _account("NPR-REFUND-PAYABLE")
        campaign_payable = _account("NPR-CAMPAIGN-PAYABLE")
        post_ledger_transaction(
            idempotency_key=f"refund-reserve:{refund.pk}", reference_type="refund-reserve",
            reference_id=refund.pk, description=f"Reserve refund for donation {refund.donation_id}", currency="NPR",
            lines=[
                {"account": campaign_payable, "campaign": refund.donation.campaign, "debit": refund.amount},
                {"account": refund_account, "campaign": refund.donation.campaign, "credit": refund.amount},
            ],
        )
        refund.status = RefundRecord.Status.APPROVED
    else:
        refund.status = RefundRecord.Status.REJECTED
    refund.reviewed_by = reviewer
    refund.reviewed_at = timezone.now()
    refund.review_note = str(note or "").strip()[:500]
    refund.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_note", "updated_at"])
    return refund


@transaction.atomic
def record_refund_external_result(*, refund_id, processor, succeeded, external_reference="", failure_reason=""):
    require_finance_reviewer(processor)
    refund = RefundRecord.objects.select_for_update(of=("self",)).select_related("donation", "donation__campaign", "reviewed_by").get(pk=refund_id)
    if refund.status != RefundRecord.Status.APPROVED:
        raise ValidationError("Only an approved refund can receive an external processing result.")
    if refund.reviewed_by_id == processor.pk:
        raise PermissionDenied("Refund approval and external processing must be performed by different staff members.")
    now = timezone.now()
    refund_payable = _account("NPR-REFUND-PAYABLE")
    cash = _account("NPR-CASH-CLEARING")
    campaign_payable = _account("NPR-CAMPAIGN-PAYABLE")
    if succeeded:
        reference = str(external_reference or "").strip()
        if not reference or len(reference) > 180:
            raise ValidationError({"external_reference": "A valid external refund reference is required."})
        if RefundRecord.objects.exclude(pk=refund.pk).filter(external_reference=reference).exists():
            raise ValidationError({"external_reference": "This external refund reference is already recorded."})
        post_ledger_transaction(
            idempotency_key=f"refund-paid:{refund.pk}", reference_type="refund-paid", reference_id=refund.pk,
            description=f"Externally processed refund {refund.pk}", currency="NPR",
            lines=[
                {"account": refund_payable, "campaign": refund.donation.campaign, "debit": refund.amount},
                {"account": cash, "campaign": refund.donation.campaign, "credit": refund.amount},
            ],
        )
        refund.status = RefundRecord.Status.PROCESSED
        refund.external_reference = reference
        refund.failure_reason = ""
        processed_total = RefundRecord.objects.filter(
            donation=refund.donation, status=RefundRecord.Status.PROCESSED,
        ).exclude(pk=refund.pk).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
        if processed_total + refund.amount >= refund.donation.amount:
            donation = DonationIntent.objects.select_for_update(of=("self",)).get(pk=refund.donation_id)
            donation.status = DonationIntent.Status.REFUNDED
            donation.save(update_fields=["status", "updated_at"])
    else:
        reason = str(failure_reason or "").strip()
        if len(reason) < 5 or len(reason) > 500:
            raise ValidationError({"failure_reason": "Provide a failure reason between 5 and 500 characters."})
        post_ledger_transaction(
            idempotency_key=f"refund-release:{refund.pk}", reference_type="refund-release", reference_id=refund.pk,
            description=f"Release failed refund reservation {refund.pk}", currency="NPR",
            lines=[
                {"account": refund_payable, "campaign": refund.donation.campaign, "debit": refund.amount},
                {"account": campaign_payable, "campaign": refund.donation.campaign, "credit": refund.amount},
            ],
        )
        refund.status = RefundRecord.Status.FAILED
        refund.failure_reason = reason
    refund.processed_by = processor
    refund.processed_at = now
    try:
        with transaction.atomic():
            refund.save(update_fields=["status", "external_reference", "failure_reason", "processed_by", "processed_at", "updated_at"])
    except IntegrityError:
        raise ValidationError("This external refund reference is already recorded.")
    return refund


def _can_request_campaign_payout(user, campaign):
    if campaign.creator_id == user.pk:
        return True
    if not campaign.organization_id:
        return False
    return OrganizationMembership.objects.filter(
        organization_id=campaign.organization_id,
        user=user,
        status=OrganizationMembership.Status.ACTIVE,
        role__in=(OrganizationMembership.Role.OWNER, OrganizationMembership.Role.ADMIN),
    ).exists()


@transaction.atomic
def request_campaign_payout(*, campaign_id, requester, amount, idempotency_key):
    key = _validate_idempotency_key(idempotency_key)
    campaign = Campaign.objects.select_for_update(of=("self",)).get(pk=campaign_id)
    if not _can_request_campaign_payout(requester, campaign):
        raise PermissionDenied("Only the campaign creator or organization owner/admin can request a payout.")
    if campaign.status != Campaign.Status.COMPLETED:
        raise ValidationError("Payouts can be requested only for completed campaigns.")
    if campaign.payment_eligibility != Campaign.PaymentEligibility.ENABLED:
        raise ValidationError("Campaign payment eligibility is not enabled.")
    if campaign.currency != "NPR":
        raise ValidationError("Only NPR campaign payouts are enabled.")
    if campaign.beneficiary_verification_status != Campaign.VerificationStatus.VERIFIED:
        raise ValidationError("Beneficiary verification must be complete before payout requests.")
    if campaign.identity_verification_status != Campaign.VerificationStatus.VERIFIED or campaign.campaign_verification_status != Campaign.VerificationStatus.VERIFIED:
        raise ValidationError("Identity and campaign verification must be complete before payout requests.")
    request_amount = money(amount)
    existing = PayoutRequest.objects.filter(idempotency_key=key).first()
    if existing:
        if existing.campaign_id == campaign.pk and existing.requested_by_id == requester.pk and existing.amount == request_amount:
            return existing, False
        raise ValidationError("Idempotency key was already used for a different payout request.")
    available = campaign_available_balance(campaign)
    if request_amount > available:
        raise ValidationError({"amount": f"Payout exceeds the available campaign balance ({max(available, Decimal('0.00'))} NPR)."})
    return PayoutRequest.objects.create(
        campaign=campaign,
        amount=request_amount,
        currency=campaign.currency,
        beneficiary_name=campaign.beneficiary_name,
        requested_by=requester,
        idempotency_key=key,
    ), True


@transaction.atomic
def review_payout_request(*, payout_id, reviewer, approve, note=""):
    require_finance_reviewer(reviewer)
    payout = PayoutRequest.objects.select_for_update(of=("self",)).select_related("campaign", "requested_by").get(pk=payout_id)
    campaign = Campaign.objects.select_for_update(of=("self",)).get(pk=payout.campaign_id)
    if payout.status != PayoutRequest.Status.REQUESTED:
        raise ValidationError("Only requested payouts can be reviewed.")
    if payout.requested_by_id == reviewer.pk:
        raise PermissionDenied("A payout requester cannot approve or reject their own request.")
    if approve:
        if (
            campaign.status != Campaign.Status.COMPLETED
            or campaign.payment_eligibility != Campaign.PaymentEligibility.ENABLED
            or campaign.currency != "NPR"
            or campaign.identity_verification_status != Campaign.VerificationStatus.VERIFIED
            or campaign.beneficiary_verification_status != Campaign.VerificationStatus.VERIFIED
            or campaign.campaign_verification_status != Campaign.VerificationStatus.VERIFIED
        ):
            raise ValidationError("Campaign completion, payment eligibility and all verification checks are required for payout approval.")
        if payout.amount > campaign_available_balance(campaign):
            raise ValidationError("Campaign available balance changed; this payout can no longer be approved.")
        campaign_payable = _account("NPR-CAMPAIGN-PAYABLE")
        payout_payable = _account("NPR-PAYOUT-PAYABLE")
        post_ledger_transaction(
            idempotency_key=f"payout-reserve:{payout.pk}", reference_type="payout-reserve", reference_id=payout.pk,
            description=f"Reserve approved payout {payout.pk}", currency="NPR",
            lines=[
                {"account": campaign_payable, "campaign": campaign, "debit": payout.amount},
                {"account": payout_payable, "campaign": campaign, "credit": payout.amount},
            ],
        )
        payout.status = PayoutRequest.Status.APPROVED
    else:
        payout.status = PayoutRequest.Status.REJECTED
    payout.reviewed_by = reviewer
    payout.reviewed_at = timezone.now()
    payout.review_note = str(note or "").strip()[:500]
    payout.save(update_fields=["status", "reviewed_by", "reviewed_at", "review_note", "updated_at"])
    return payout


@transaction.atomic
def record_payout_external_result(*, payout_id, processor, succeeded, external_reference="", failure_reason=""):
    require_finance_reviewer(processor)
    payout = PayoutRequest.objects.select_for_update(of=("self",)).select_related("campaign", "reviewed_by").get(pk=payout_id)
    if payout.status != PayoutRequest.Status.APPROVED:
        raise ValidationError("Only an approved payout can receive an external processing result.")
    if payout.reviewed_by_id == processor.pk:
        raise PermissionDenied("Payout approval and external processing must be performed by different staff members.")
    payout_payable = _account("NPR-PAYOUT-PAYABLE")
    campaign_payable = _account("NPR-CAMPAIGN-PAYABLE")
    cash = _account("NPR-CASH-CLEARING")
    if succeeded:
        reference = str(external_reference or "").strip()
        if not reference or len(reference) > 180:
            raise ValidationError({"external_reference": "A valid external bank/provider reference is required."})
        if PayoutRequest.objects.exclude(pk=payout.pk).filter(external_reference=reference).exists():
            raise ValidationError({"external_reference": "This external payout reference is already recorded."})
        post_ledger_transaction(
            idempotency_key=f"payout-paid:{payout.pk}", reference_type="payout-paid", reference_id=payout.pk,
            description=f"Externally paid campaign payout {payout.pk}", currency="NPR",
            lines=[
                {"account": payout_payable, "campaign": payout.campaign, "debit": payout.amount},
                {"account": cash, "campaign": payout.campaign, "credit": payout.amount},
            ],
        )
        payout.status = PayoutRequest.Status.PAID_EXTERNALLY
        payout.external_reference = reference
        payout.failure_reason = ""
    else:
        reason = str(failure_reason or "").strip()
        if len(reason) < 5 or len(reason) > 500:
            raise ValidationError({"failure_reason": "Provide a failure reason between 5 and 500 characters."})
        post_ledger_transaction(
            idempotency_key=f"payout-release:{payout.pk}", reference_type="payout-release", reference_id=payout.pk,
            description=f"Release failed payout reservation {payout.pk}", currency="NPR",
            lines=[
                {"account": payout_payable, "campaign": payout.campaign, "debit": payout.amount},
                {"account": campaign_payable, "campaign": payout.campaign, "credit": payout.amount},
            ],
        )
        payout.status = PayoutRequest.Status.FAILED
        payout.failure_reason = reason
    payout.processed_by = processor
    payout.processed_at = timezone.now()
    try:
        with transaction.atomic():
            payout.save(update_fields=["status", "external_reference", "failure_reason", "processed_by", "processed_at", "updated_at"])
    except IntegrityError:
        raise ValidationError("This external payout reference is already recorded.")
    return payout
