import json
from decimal import Decimal
from datetime import timedelta
from django.test import TestCase, override_settings
from django.utils import timezone
from django.db import IntegrityError, transaction
from django.core.exceptions import ValidationError
from apps.finance.models import DonationIntent, LedgerAccount, LedgerTransaction
from apps.campaigns.models import Campaign, CampaignRewardAddOn, CampaignRewardTier
from apps.accounts.models import User
from .models import PaymentAttempt, ProviderEvent
from .providers import ProviderRegistry, ProviderNotConfigured, MockSandboxAdapter
from apps.finance.services import process_verified_payment_event
from .services import create_payment_attempt, create_payment_quote, record_mock_provider_event


@override_settings(PAYMENT_MOCK_WEBHOOK_SECRET="unit-test-secret")
class PaymentSandboxTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(email="phase5@example.test", password="StrongPassphrase123!")
        self.campaign = Campaign.objects.create(
            creator=self.user, title="Sandbox campaign", slug="sandbox-campaign",
            short_description="A sandbox-only test campaign", story="Test story",
            category="community", beneficiary_name="Test beneficiary",
            goal_amount=Decimal("1000.00"), currency="NPR",
            status=Campaign.Status.ACTIVE, payment_eligibility=Campaign.PaymentEligibility.ENABLED,
        )
        self.donation = DonationIntent.objects.create(
            campaign=self.campaign, supporter=self.user, amount=Decimal("100.00"),
            currency="NPR", idempotency_key="donation-phase5-test",
        )

    def test_creates_mock_attempt_and_is_idempotent(self):
        first, created1 = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-test-1")
        second, created2 = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-test-1")
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(first.amount, Decimal("100.00"))
        self.assertEqual(first.status, PaymentAttempt.Status.PENDING)

    def test_real_provider_is_not_silently_mocked(self):
        with self.assertRaises(ProviderNotConfigured):
            ProviderRegistry.get("esewa")

    def test_idempotent_attempt_retry_returns_original_after_donation_state_changes(self):
        attempt, created = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-retry-after-success")
        self.assertTrue(created)
        attempt.status = PaymentAttempt.Status.SUCCEEDED
        attempt.confirmed_at = timezone.now()
        attempt.save(update_fields=["status", "confirmed_at", "updated_at"])
        self.donation.status = DonationIntent.Status.SUCCEEDED
        self.donation.confirmed_at = timezone.now()
        self.donation.save(update_fields=["status", "confirmed_at", "updated_at"])

        retried, retry_created = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-retry-after-success")
        self.assertFalse(retry_created)
        self.assertEqual(retried.pk, attempt.pk)
        self.assertEqual(PaymentAttempt.objects.filter(donation=self.donation).count(), 1)

    def test_new_attempt_defaults_to_short_future_expiry_and_rejects_invalid_expiry(self):
        attempt, _ = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-expiry-default")
        self.assertIsNotNone(attempt.expires_at)
        self.assertGreater(attempt.expires_at, timezone.now())

        other_donation = DonationIntent.objects.create(
            campaign=self.campaign, supporter=self.user, amount=Decimal("50.00"), currency="NPR",
            idempotency_key="donation-expiry-invalid",
        )
        with self.assertRaises(ValidationError):
            create_payment_attempt(
                donation_id=other_donation.pk, provider="mock", idempotency_key="attempt-expiry-past",
                expires_at=timezone.now() - timedelta(minutes=1),
            )
        with self.assertRaises(ValidationError):
            create_payment_attempt(
                donation_id=other_donation.pk, provider="mock", idempotency_key="attempt-expiry-too-long",
                expires_at=timezone.now() + timedelta(days=2),
            )

    def test_mock_event_rejects_invalid_identifiers_and_oversized_payloads(self):
        attempt, _ = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-event-validation")
        with self.assertRaises(ValidationError):
            record_mock_provider_event(attempt_id=attempt.pk, event_id=" ", raw_body=b"{}", signature="")
        with self.assertRaises(ValidationError):
            record_mock_provider_event(attempt_id=attempt.pk, event_id="x" * 181, raw_body=b"{}", signature="")
        with self.assertRaises(ValidationError):
            record_mock_provider_event(attempt_id=attempt.pk, event_id="event-bad-type", raw_body="{}", signature="")
        with self.assertRaises(ValidationError):
            record_mock_provider_event(attempt_id=attempt.pk, event_id="event-too-large", raw_body=b"x" * (64 * 1024 + 1), signature="")
        with self.assertRaises(ValidationError):
            record_mock_provider_event(attempt_id=attempt.pk, event_id="event-signature-too-long", raw_body=b"{}", signature="s" * 129)

    def test_valid_mock_event_is_recorded_but_not_paid(self):
        attempt, _ = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-test-2")
        raw = json.dumps({"status": "success", "reference": attempt.merchant_reference}).encode()
        signature = MockSandboxAdapter.sign(raw)
        event, created = record_mock_provider_event(
            attempt_id=attempt.pk, event_id="mock-event-1", raw_body=raw, signature=signature)
        self.assertTrue(created)
        self.assertTrue(event.signature_valid)
        self.assertEqual(self.donation.__class__.objects.get(pk=self.donation.pk).status, DonationIntent.Status.PENDING)
        self.assertEqual(LedgerTransaction.objects.count(), 0)

    def test_invalid_signature_is_rejected(self):
        attempt, _ = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-test-3")
        event, created = record_mock_provider_event(
            attempt_id=attempt.pk, event_id="mock-event-bad", raw_body=b'{"status":"success"}', signature="bad")
        self.assertTrue(created)
        self.assertFalse(event.signature_valid)
        self.assertEqual(ProviderEvent.objects.get(event_id="mock-event-bad").processing_status,
                         ProviderEvent.ProcessingStatus.REJECTED)

    def test_duplicate_event_is_idempotent(self):
        attempt, _ = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-test-4")
        raw = b'{"status":"pending"}'
        signature = MockSandboxAdapter.sign(raw)
        first, created1 = record_mock_provider_event(
            attempt_id=attempt.pk, event_id="mock-event-duplicate", raw_body=raw, signature=signature)
        second, created2 = record_mock_provider_event(
            attempt_id=attempt.pk, event_id="mock-event-duplicate", raw_body=raw, signature=signature)
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(first.pk, second.pk)


    def test_duplicate_event_with_changed_payload_is_rejected(self):
        attempt, _ = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-test-replay-payload")
        first_raw = b'{"status":"pending"}'
        record_mock_provider_event(
            attempt_id=attempt.pk, event_id="mock-event-replay-payload",
            raw_body=first_raw, signature=MockSandboxAdapter.sign(first_raw))

        changed_raw = b'{"status":"success"}'
        with self.assertRaises(ValidationError):
            record_mock_provider_event(
                attempt_id=attempt.pk, event_id="mock-event-replay-payload",
                raw_body=changed_raw, signature=MockSandboxAdapter.sign(changed_raw))

        self.assertEqual(ProviderEvent.objects.filter(event_id="mock-event-replay-payload").count(), 1)
        self.assertEqual(DonationIntent.objects.get(pk=self.donation.pk).status, DonationIntent.Status.PENDING)
        self.assertEqual(LedgerTransaction.objects.count(), 0)

    def test_duplicate_event_reused_for_another_attempt_is_rejected(self):
        first_attempt, _ = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-test-replay-first")

        second_donation = DonationIntent.objects.create(
            campaign=self.campaign, supporter=self.user, amount=Decimal("50.00"),
            currency="NPR", idempotency_key="donation-phase5-second",
        )
        second_attempt, _ = create_payment_attempt(
            donation_id=second_donation.pk, provider="mock", idempotency_key="attempt-test-replay-second")

        raw = b'{"status":"pending"}'
        signature = MockSandboxAdapter.sign(raw)
        record_mock_provider_event(
            attempt_id=first_attempt.pk, event_id="mock-event-replay-attempt",
            raw_body=raw, signature=signature)

        with self.assertRaises(ValidationError):
            record_mock_provider_event(
                attempt_id=second_attempt.pk, event_id="mock-event-replay-attempt",
                raw_body=raw, signature=signature)

        self.assertEqual(ProviderEvent.objects.filter(event_id="mock-event-replay-attempt").count(), 1)
        self.assertEqual(DonationIntent.objects.get(pk=self.donation.pk).status, DonationIntent.Status.PENDING)
        self.assertEqual(DonationIntent.objects.get(pk=second_donation.pk).status, DonationIntent.Status.PENDING)
        self.assertEqual(LedgerTransaction.objects.count(), 0)

    def test_invalid_signature_cannot_advance_financial_state(self):
        attempt, _ = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-test-invalid-no-payment")
        event, created = record_mock_provider_event(
            attempt_id=attempt.pk, event_id="mock-event-invalid-no-payment",
            raw_body=b'{"status":"success"}', signature="invalid-signature")

        self.assertTrue(created)
        self.assertFalse(event.signature_valid)
        self.assertEqual(event.processing_status, ProviderEvent.ProcessingStatus.REJECTED)
        self.assertEqual(DonationIntent.objects.get(pk=self.donation.pk).status, DonationIntent.Status.PENDING)
        self.assertEqual(LedgerTransaction.objects.count(), 0)

    def test_mock_event_never_marks_donation_paid_or_posts_ledger(self):
        attempt, _ = create_payment_attempt(
            donation_id=self.donation.pk, provider="mock", idempotency_key="attempt-test-mock-isolation")
        raw = b'{"status":"success"}'
        record_mock_provider_event(
            attempt_id=attempt.pk, event_id="mock-event-mock-isolation",
            raw_body=raw, signature=MockSandboxAdapter.sign(raw))

        self.donation.refresh_from_db()
        attempt.refresh_from_db()
        self.assertEqual(self.donation.status, DonationIntent.Status.PENDING)
        self.assertEqual(attempt.status, PaymentAttempt.Status.PENDING)
        self.assertEqual(LedgerTransaction.objects.count(), 0)


class VerifiedPaymentPostingTests(TestCase):
    """Internal provider verification boundary tests; no live provider is contacted."""

    def setUp(self):
        self.user = User.objects.create_user(email="verified-payments@example.test", password="StrongPassphrase123!")
        self.campaign = Campaign.objects.create(
            creator=self.user, title="Verified payment campaign", slug="verified-payment-campaign",
            short_description="Verified provider posting test", story="Test story", category="community",
            beneficiary_name="Test beneficiary", goal_amount=Decimal("5000.00"), currency="NPR",
            status=Campaign.Status.ACTIVE, payment_eligibility=Campaign.PaymentEligibility.ENABLED,
        )
        self.cash = LedgerAccount.objects.create(
            code="NPR-CASH-CLEARING", name="Provider cash clearing", kind=LedgerAccount.Kind.CASH_CLEARING,
        )
        self.payable = LedgerAccount.objects.create(
            code="NPR-CAMPAIGN-PAYABLE", name="Campaign payable", kind=LedgerAccount.Kind.CAMPAIGN_PAYABLE,
        )

    def _pending_attempt(self, suffix="one", amount="100.00"):
        donation = DonationIntent.objects.create(
            campaign=self.campaign, supporter=self.user, amount=Decimal(amount), currency="NPR",
            idempotency_key=f"verified-donation-{suffix}", status=DonationIntent.Status.PENDING,
        )
        attempt = PaymentAttempt.objects.create(
            donation=donation, provider=PaymentAttempt.Provider.ESEWA,
            status=PaymentAttempt.Status.PENDING, amount=Decimal(amount), currency="NPR",
            merchant_reference=f"CB-VERIFIED-{suffix.upper()}",
            idempotency_key=f"verified-attempt-{suffix}",
        )
        event = ProviderEvent.objects.create(
            attempt=attempt, provider=PaymentAttempt.Provider.ESEWA, event_id=f"event-{suffix}",
            payload_sha256="a" * 64, signature_valid=True,
            processing_status=ProviderEvent.ProcessingStatus.VERIFIED,
        )
        return donation, attempt, event

    def _confirm(self, attempt, event, provider_reference="ESEWA-TRANSACTION-001", amount="100.00"):
        return process_verified_payment_event(
            event_id=event.pk, confirmed_amount=amount, confirmed_currency="NPR",
            merchant_reference=attempt.merchant_reference, provider_reference=provider_reference,
        )

    def test_verified_provider_event_posts_balanced_ledger_exactly_once(self):
        donation, attempt, event = self._pending_attempt()
        posted, created = self._confirm(attempt, event)
        self.assertTrue(created)
        self.assertEqual(posted.status, PaymentAttempt.Status.SUCCEEDED)
        donation.refresh_from_db()
        self.assertEqual(donation.status, DonationIntent.Status.SUCCEEDED)
        self.assertIsNotNone(donation.confirmed_at)
        transaction_record = LedgerTransaction.objects.get(reference_type="donation", reference_id=str(donation.pk))
        self.assertEqual(transaction_record.entries.count(), 2)
        self.assertEqual(sum((row.debit for row in transaction_record.entries.all()), Decimal("0.00")), Decimal("100.00"))
        self.assertEqual(sum((row.credit for row in transaction_record.entries.all()), Decimal("0.00")), Decimal("100.00"))
        self.assertEqual(ProviderEvent.objects.get(pk=event.pk).processing_status, ProviderEvent.ProcessingStatus.PROCESSED)

    def test_duplicate_verified_event_does_not_post_a_second_ledger_transaction(self):
        donation, attempt, first_event = self._pending_attempt("duplicate")
        self._confirm(attempt, first_event, provider_reference="ESEWA-DUP-001")
        duplicate_event = ProviderEvent.objects.create(
            attempt=attempt, provider=PaymentAttempt.Provider.ESEWA, event_id="event-duplicate-second",
            payload_sha256="b" * 64, signature_valid=True,
            processing_status=ProviderEvent.ProcessingStatus.VERIFIED,
        )
        _, created = self._confirm(attempt, duplicate_event, provider_reference="ESEWA-DUP-001")
        self.assertFalse(created)
        self.assertEqual(LedgerTransaction.objects.filter(reference_type="donation", reference_id=str(donation.pk)).count(), 1)
        self.assertEqual(ProviderEvent.objects.get(pk=duplicate_event.pk).processing_status, ProviderEvent.ProcessingStatus.PROCESSED)

    def test_provider_reference_cannot_be_reused_for_another_attempt(self):
        _, first_attempt, first_event = self._pending_attempt("reference-first")
        self._confirm(first_attempt, first_event, provider_reference="ESEWA-UNIQUE-REF")
        second_donation, second_attempt, second_event = self._pending_attempt("reference-second", amount="50.00")
        with self.assertRaises(ValidationError):
            self._confirm(second_attempt, second_event, provider_reference="ESEWA-UNIQUE-REF", amount="50.00")
        second_donation.refresh_from_db()
        second_attempt.refresh_from_db()
        self.assertEqual(second_donation.status, DonationIntent.Status.PENDING)
        self.assertEqual(second_attempt.status, PaymentAttempt.Status.PENDING)
        self.assertEqual(LedgerTransaction.objects.filter(reference_type="donation").count(), 1)

    def test_database_constraint_enforces_unique_provider_transaction_reference(self):
        first_donation, _, _ = self._pending_attempt("db-reference-first")
        second_donation, _, _ = self._pending_attempt("db-reference-second", amount="50.00")
        PaymentAttempt.objects.filter(donation=first_donation).update(provider_reference="ESEWA-DB-UNIQUE")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                PaymentAttempt.objects.filter(donation=second_donation).update(provider_reference="ESEWA-DB-UNIQUE")
        self.assertEqual(PaymentAttempt.objects.filter(provider_reference="ESEWA-DB-UNIQUE").count(), 1)

    def test_amount_currency_and_merchant_reference_must_match_server_attempt(self):
        _, attempt, event = self._pending_attempt("mismatch")
        with self.assertRaises(ValidationError):
            process_verified_payment_event(
                event_id=event.pk, confirmed_amount="99.00", confirmed_currency="NPR",
                merchant_reference=attempt.merchant_reference, provider_reference="ESEWA-MISMATCH",
            )
        with self.assertRaises(ValidationError):
            process_verified_payment_event(
                event_id=event.pk, confirmed_amount="100.00", confirmed_currency="USD",
                merchant_reference=attempt.merchant_reference, provider_reference="ESEWA-MISMATCH",
            )
        with self.assertRaises(ValidationError):
            process_verified_payment_event(
                event_id=event.pk, confirmed_amount="100.00", confirmed_currency="NPR",
                merchant_reference="WRONG-MERCHANT-REF", provider_reference="ESEWA-MISMATCH",
            )
        self.assertEqual(LedgerTransaction.objects.count(), 0)

    def test_payment_quote_prices_reward_addons_on_server(self):
        self.campaign.campaign_model = Campaign.Model.REWARD
        self.campaign.save(update_fields=["campaign_model"])
        tier = CampaignRewardTier.objects.create(
            campaign=self.campaign, title="Supporter pack", amount=Decimal("100.00"), is_active=True,
        )
        addon = CampaignRewardAddOn.objects.create(
            reward_tier=tier, title="Extra postcard", amount=Decimal("20.00"),
        )
        quote = create_payment_quote(
            supporter=self.user, campaign_id=self.campaign.pk, amount_npr="100.00",
            currency="NPR", reward_tier_id=tier.pk, add_ons=[{"id": str(addon.pk), "quantity": 1}],
        )
        self.assertEqual(quote.subtotal, Decimal("120.00"))
        self.assertEqual(quote.total, Decimal("120.00"))
        self.assertEqual(quote.selected_add_ons[0]["title_snapshot"], "Extra postcard")

    def test_payment_quote_rejects_malformed_addon_selection(self):
        self.campaign.campaign_model = Campaign.Model.REWARD
        self.campaign.save(update_fields=["campaign_model"])
        tier = CampaignRewardTier.objects.create(
            campaign=self.campaign, title="Supporter pack", amount=Decimal("100.00"), is_active=True,
        )
        with self.assertRaises(ValidationError):
            create_payment_quote(
                supporter=self.user, campaign_id=self.campaign.pk, amount_npr="100.00",
                currency="NPR", reward_tier_id=tier.pk, add_ons=[None],
            )

    def test_payment_quote_rejects_boolean_addon_quantity(self):
        self.campaign.campaign_model = Campaign.Model.REWARD
        self.campaign.save(update_fields=["campaign_model"])
        tier = CampaignRewardTier.objects.create(
            campaign=self.campaign, title="Supporter pack", amount=Decimal("100.00"), is_active=True,
        )
        addon = CampaignRewardAddOn.objects.create(reward_tier=tier, title="Extra postcard", amount=Decimal("20.00"))
        with self.assertRaises(ValidationError):
            create_payment_quote(
                supporter=self.user, campaign_id=self.campaign.pk, amount_npr="100.00",
                currency="NPR", reward_tier_id=tier.pk,
                add_ons=[{"id": str(addon.pk), "quantity": True}],
            )

    def test_no_production_payment_provider_is_advertised(self):
        from .services import available_checkout_providers
        self.assertEqual(available_checkout_providers(), [])
