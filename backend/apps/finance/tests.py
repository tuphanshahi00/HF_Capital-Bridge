from decimal import Decimal
from django.utils import timezone
from apps.accounts.models import StaffRoleAssignment, User
from apps.campaigns.models import Campaign
from .models import DonationIntent, PayoutRequest, RefundRecord
from django.core.exceptions import PermissionDenied, ValidationError
from django.test import TestCase
from rest_framework.exceptions import ValidationError as APIValidationError
from .models import LedgerAccount, LedgerEntry, LedgerTransaction
from .services import (
    post_ledger_transaction, reverse_ledger_transaction, request_refund, review_refund,
    record_refund_external_result, request_campaign_payout, review_payout_request,
    record_payout_external_result, campaign_available_balance,
)
from .views import _parse_settlement_csv

class LedgerPostingTests(TestCase):
    def setUp(self):
        self.cash = LedgerAccount.objects.create(code="CASH-NPR", name="Cash clearing", kind="cash_clearing")
        self.payable = LedgerAccount.objects.create(code="PAYABLE-NPR", name="Campaign payable", kind="campaign_payable")

    def _post(self, key="test-balanced-001"):
        return post_ledger_transaction(
            idempotency_key=key, reference_type="test", reference_id="1",
            description="Test contribution", currency="NPR",
            lines=[{"account": self.cash, "debit": "100.00"}, {"account": self.payable, "credit": "100.00"}],
        )

    def test_balanced_transaction_posts(self):
        tx, created = self._post()
        self.assertTrue(created)
        self.assertEqual(tx.entries.count(), 2)
        self.assertEqual(sum((e.debit for e in tx.entries.all()), Decimal("0.00")), Decimal("100.00"))

    def test_unbalanced_transaction_is_rejected(self):
        with self.assertRaises(ValidationError):
            post_ledger_transaction(idempotency_key="test-unbalanced-001", reference_type="test", reference_id="2",
                description="Unbalanced", currency="NPR", lines=[{"account": self.cash, "debit": "100.00"}, {"account": self.payable, "credit": "90.00"}])
        self.assertEqual(LedgerEntry.objects.count(), 0)

    def test_idempotent_retry_returns_existing_transaction(self):
        first, created1 = self._post("test-idempotent-001")
        second, created2 = self._post("test-idempotent-001")
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(first.pk, second.pk)

    def test_fractional_paisa_is_rejected_not_rounded(self):
        with self.assertRaises(ValidationError):
            post_ledger_transaction(idempotency_key="test-fraction-001", reference_type="test", reference_id="4",
                description="Invalid precision", currency="NPR", lines=[{"account": self.cash, "debit": "1.001"}, {"account": self.payable, "credit": "1.001"}])

    def test_reversal_posts_exact_opposite_entries_and_marks_original(self):
        original, _ = self._post("test-reverse-source")
        reversal, created = reverse_ledger_transaction(transaction_id=original.pk, idempotency_key="test-reverse-001", reason="test correction")
        self.assertTrue(created)
        self.assertEqual(original.__class__.objects.get(pk=original.pk).status, LedgerTransaction.Status.REVERSED)
        self.assertEqual(reversal.reversal_of_id, original.pk)
        self.assertEqual(sum((e.debit for e in reversal.entries.all()), Decimal("0.00")), Decimal("100.00"))
        self.assertEqual(sum((e.credit for e in reversal.entries.all()), Decimal("0.00")), Decimal("100.00"))

    def test_second_reversal_is_idempotent(self):
        original, _ = self._post("test-reverse-twice-source")
        first, created1 = reverse_ledger_transaction(transaction_id=original.pk, idempotency_key="test-reverse-twice-1", reason="first")
        second, created2 = reverse_ledger_transaction(transaction_id=original.pk, idempotency_key="test-reverse-twice-2", reason="second")
        self.assertTrue(created1)
        self.assertFalse(created2)
        self.assertEqual(first.pk, second.pk)
        self.assertEqual(LedgerTransaction.objects.filter(reversal_of=original).count(), 1)

    def test_posted_ledger_records_are_immutable_at_model_and_queryset_layers(self):
        tx, _ = self._post("test-immutable-ledger")
        entry = tx.entries.first()
        with self.assertRaises(ValidationError):
            LedgerTransaction.objects.filter(pk=tx.pk).update(description="Tampered journal")
        tx.description = "Tampered journal"
        with self.assertRaises(ValidationError):
            tx.save()
        with self.assertRaises(ValidationError):
            LedgerEntry.objects.filter(pk=entry.pk).update(debit=Decimal("99.00"))
        entry.debit = Decimal("99.00")
        with self.assertRaises(ValidationError):
            entry.save()
        with self.assertRaises(ValidationError):
            tx.delete()
        with self.assertRaises(ValidationError):
            entry.delete()

    def test_transaction_cannot_be_marked_reversed_without_service_reversal(self):
        tx, _ = self._post("test-no-manual-reversal")
        tx.status = LedgerTransaction.Status.REVERSED
        with self.assertRaises(ValidationError):
            tx.save(update_fields=["status"])

    def test_ledger_rows_cannot_be_created_outside_the_posting_service(self):
        with self.assertRaises(ValidationError):
            LedgerTransaction.objects.create(
                idempotency_key="direct-ledger-create", reference_type="test", reference_id="direct",
                description="Must use service", currency="NPR",
            )
        tx, _ = self._post("test-entry-create-guard")
        with self.assertRaises(ValidationError):
            LedgerEntry.objects.create(
                transaction=tx, account=self.cash, debit=Decimal("1.00"), credit=Decimal("0.00"),
            )

    def test_campaign_currency_must_match_ledger_currency(self):
        from apps.campaigns.models import Campaign
        campaign = Campaign(currency="USD")
        with self.assertRaises(ValidationError):
            post_ledger_transaction(
                idempotency_key="test-currency-mismatch", reference_type="test", reference_id="currency",
                description="Currency mismatch", currency="NPR",
                lines=[
                    {"account": self.cash, "campaign": campaign, "debit": "1.00"},
                    {"account": self.payable, "campaign": campaign, "credit": "1.00"},
                ],
            )


class SettlementCSVParserTests(TestCase):
    HEADER = "merchant_reference,provider_reference,amount,currency,status\n"

    def test_valid_settlement_csv_is_normalized_without_changing_identifiers(self):
        rows, total = _parse_settlement_csv(
            "Merchant_Reference,Provider_Reference,Amount,Currency,Status\nCB-001,TX-001,100.00,npr,Settled\n"
        )
        self.assertEqual(rows[0]["merchant_reference"], "CB-001")
        self.assertEqual(rows[0]["provider_reference"], "TX-001")
        self.assertEqual(rows[0]["currency"], "NPR")
        self.assertEqual(total, Decimal("100.00"))

    def test_duplicate_normalized_headers_are_rejected(self):
        content = "merchant_reference, Merchant_Reference ,provider_reference,amount,currency,status\nCB-1,CB-2,TX-1,10,NPR,paid\n"
        with self.assertRaises(APIValidationError):
            _parse_settlement_csv(content)

    def test_long_identifiers_and_currency_are_rejected_not_truncated(self):
        with self.assertRaises(APIValidationError):
            _parse_settlement_csv(self.HEADER + f"{'M' * 81},TX-1,10.00,NPR,paid\n")
        with self.assertRaises(APIValidationError):
            _parse_settlement_csv(self.HEADER + "M-1,TX-1,10.00,NPRXXX,paid\n")

    def test_rows_with_extra_cells_are_rejected(self):
        with self.assertRaises(APIValidationError):
            _parse_settlement_csv(self.HEADER + "M-1,TX-1,10.00,NPR,paid,unexpected\n")

    def test_aggregate_success_total_cannot_overflow_database_decimal(self):
        large = "999999999999.99"
        with self.assertRaises(APIValidationError):
            _parse_settlement_csv(self.HEADER + f"M-1,TX-1,{large},NPR,paid\nM-2,TX-2,{large},NPR,paid\n")

    def test_malformed_quoted_csv_is_rejected(self):
        with self.assertRaises(APIValidationError):
            _parse_settlement_csv(self.HEADER + 'M-1,"unterminated,10.00,NPR,paid\n')


class RefundPayoutWorkflowTests(TestCase):
    def setUp(self):
        self.creator = User.objects.create_user(email="finance-creator@example.test", password="StrongPassphrase123!")
        self.supporter = User.objects.create_user(email="finance-supporter@example.test", password="StrongPassphrase123!")
        self.grantor = User.objects.create_user(email="finance-grantor@example.test", password="StrongPassphrase123!")
        self.reviewer_one = User.objects.create_user(email="finance-reviewer-one@example.test", password="StrongPassphrase123!")
        self.reviewer_two = User.objects.create_user(email="finance-reviewer-two@example.test", password="StrongPassphrase123!")
        for reviewer in (self.reviewer_one, self.reviewer_two):
            StaffRoleAssignment.objects.create(
                user=reviewer, role=StaffRoleAssignment.Role.FINANCE_REVIEWER,
                granted_by=self.grantor, reason="Automated finance workflow test",
            )
        self.campaign = Campaign.objects.create(
            creator=self.creator, title="Finance workflow campaign", slug="finance-workflow-campaign",
            short_description="Test finance operations", story="Test story", category="community",
            beneficiary_name="Verified beneficiary", goal_amount=Decimal("1000.00"), currency="NPR",
            status=Campaign.Status.COMPLETED, payment_eligibility=Campaign.PaymentEligibility.ENABLED,
            identity_verification_status=Campaign.VerificationStatus.VERIFIED,
            beneficiary_verification_status=Campaign.VerificationStatus.VERIFIED,
            campaign_verification_status=Campaign.VerificationStatus.VERIFIED,
        )
        self.cash = LedgerAccount.objects.create(code="NPR-CASH-CLEARING", name="Cash clearing", kind=LedgerAccount.Kind.CASH_CLEARING)
        self.payable = LedgerAccount.objects.create(code="NPR-CAMPAIGN-PAYABLE", name="Campaign payable", kind=LedgerAccount.Kind.CAMPAIGN_PAYABLE)
        self.refund_payable = LedgerAccount.objects.create(code="NPR-REFUND-PAYABLE", name="Refund payable", kind=LedgerAccount.Kind.REFUND_PAYABLE)
        self.payout_payable = LedgerAccount.objects.create(code="NPR-PAYOUT-PAYABLE", name="Payout payable", kind=LedgerAccount.Kind.PAYOUT_PAYABLE)
        self.donation = DonationIntent.objects.create(
            campaign=self.campaign, supporter=self.supporter, amount=Decimal("100.00"), currency="NPR",
            idempotency_key="finance-workflow-donation", status=DonationIntent.Status.SUCCEEDED,
            provider="esewa", provider_reference="ESEWA-FINANCE-100", confirmed_at=timezone.now(),
        )

    def _post_contribution(self, amount="100.00", key="finance-workflow-ledger"):
        return post_ledger_transaction(
            idempotency_key=key, reference_type="donation", reference_id=self.donation.pk,
            description="Verified contribution", currency="NPR",
            lines=[
                {"account": self.cash, "campaign": self.campaign, "debit": amount},
                {"account": self.payable, "campaign": self.campaign, "credit": amount},
            ],
        )

    def test_refund_requires_independent_approval_and_external_processing(self):
        self._post_contribution()
        refund, created = request_refund(
            donation_id=self.donation.pk, requester=self.supporter, amount="25.00",
            reason="The supporter changed their plans.", idempotency_key="refund-workflow-25",
        )
        self.assertTrue(created)
        approved = review_refund(refund_id=refund.pk, reviewer=self.reviewer_one, approve=True, note="Approved after review")
        self.assertEqual(approved.status, RefundRecord.Status.APPROVED)
        self.assertEqual(campaign_available_balance(self.campaign), Decimal("75.00"))
        with self.assertRaises(PermissionDenied):
            record_refund_external_result(
                refund_id=refund.pk, processor=self.reviewer_one, succeeded=True,
                external_reference="BANK-REF-25",
            )
        processed = record_refund_external_result(
            refund_id=refund.pk, processor=self.reviewer_two, succeeded=True,
            external_reference="BANK-REF-25",
        )
        self.assertEqual(processed.status, RefundRecord.Status.PROCESSED)
        self.assertEqual(campaign_available_balance(self.campaign), Decimal("75.00"))
        self.donation.refresh_from_db()
        self.assertEqual(self.donation.status, DonationIntent.Status.SUCCEEDED)

    def test_refund_approval_rejects_insufficient_campaign_balance(self):
        refund, _ = request_refund(
            donation_id=self.donation.pk, requester=self.supporter, amount="50.00",
            reason="The supporter changed their plans.", idempotency_key="refund-no-balance",
        )
        with self.assertRaises(ValidationError):
            review_refund(refund_id=refund.pk, reviewer=self.reviewer_one, approve=True)
        refund.refresh_from_db()
        self.assertEqual(refund.status, RefundRecord.Status.REQUESTED)

    def test_creator_payout_is_reserved_and_requires_two_distinct_finance_staff(self):
        self._post_contribution()
        payout, created = request_campaign_payout(
            campaign_id=self.campaign.pk, requester=self.creator, amount="60.00",
            idempotency_key="payout-workflow-60",
        )
        self.assertTrue(created)
        approved = review_payout_request(payout_id=payout.pk, reviewer=self.reviewer_one, approve=True, note="Approved")
        self.assertEqual(approved.status, PayoutRequest.Status.APPROVED)
        self.assertEqual(campaign_available_balance(self.campaign), Decimal("40.00"))
        with self.assertRaises(PermissionDenied):
            record_payout_external_result(
                payout_id=payout.pk, processor=self.reviewer_one, succeeded=True,
                external_reference="BANK-PAYOUT-60",
            )
        processed = record_payout_external_result(
            payout_id=payout.pk, processor=self.reviewer_two, succeeded=True,
            external_reference="BANK-PAYOUT-60",
        )
        self.assertEqual(processed.status, PayoutRequest.Status.PAID_EXTERNALLY)
        self.assertEqual(campaign_available_balance(self.campaign), Decimal("40.00"))

    def test_creator_cannot_approve_own_payout_request(self):
        self._post_contribution()
        payout, _ = request_campaign_payout(
            campaign_id=self.campaign.pk, requester=self.creator, amount="20.00",
            idempotency_key="payout-self-approval",
        )
        with self.assertRaises(PermissionDenied):
            review_payout_request(payout_id=payout.pk, reviewer=self.creator, approve=True)
        payout.refresh_from_db()
        self.assertEqual(payout.status, PayoutRequest.Status.REQUESTED)


    def test_duplicate_external_refund_reference_is_rejected(self):
        self._post_contribution(key="finance-refund-external-ref-ledger")
        first, _ = request_refund(
            donation_id=self.donation.pk, requester=self.supporter, amount="20.00",
            reason="First refund request reason.", idempotency_key="finance-refund-ext-1",
        )
        review_refund(refund_id=first.pk, reviewer=self.reviewer_one, approve=True)
        record_refund_external_result(
            refund_id=first.pk, processor=self.reviewer_two, succeeded=True,
            external_reference="BANK-REFUND-UNIQUE",
        )
        second, _ = request_refund(
            donation_id=self.donation.pk, requester=self.supporter, amount="10.00",
            reason="Second refund request reason.", idempotency_key="finance-refund-ext-2",
        )
        review_refund(refund_id=second.pk, reviewer=self.reviewer_one, approve=True)
        with self.assertRaises(ValidationError):
            record_refund_external_result(
                refund_id=second.pk, processor=self.reviewer_two, succeeded=True,
                external_reference="BANK-REFUND-UNIQUE",
            )

    def test_duplicate_external_payout_reference_is_rejected(self):
        self._post_contribution(key="finance-payout-external-ref-ledger")
        first, _ = request_campaign_payout(
            campaign_id=self.campaign.pk, requester=self.creator, amount="20.00",
            idempotency_key="finance-payout-ext-1",
        )
        review_payout_request(payout_id=first.pk, reviewer=self.reviewer_one, approve=True)
        record_payout_external_result(
            payout_id=first.pk, processor=self.reviewer_two, succeeded=True,
            external_reference="BANK-PAYOUT-UNIQUE",
        )
        second, _ = request_campaign_payout(
            campaign_id=self.campaign.pk, requester=self.creator, amount="10.00",
            idempotency_key="finance-payout-ext-2",
        )
        review_payout_request(payout_id=second.pk, reviewer=self.reviewer_one, approve=True)
        with self.assertRaises(ValidationError):
            record_payout_external_result(
                payout_id=second.pk, processor=self.reviewer_two, succeeded=True,
                external_reference="BANK-PAYOUT-UNIQUE",
            )
