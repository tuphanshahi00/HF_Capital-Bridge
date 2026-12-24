import csv
import hashlib
import io
from collections import Counter
from decimal import Decimal
from pathlib import Path

from django.core.exceptions import PermissionDenied as DjangoPermissionDenied, ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.db.models import Q, Sum
from django.http import Http404, HttpResponse
from django.utils.html import format_html
from django.utils import timezone
from rest_framework import status
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework.throttling import ScopedRateThrottle

from apps.accounts.permissions import user_has_staff_role
from apps.campaigns.models import Campaign
from apps.payments.models import PaymentAttempt
from .models import (
    DonationIntent, LedgerEntry, LedgerTransaction, PayoutRequest,
    RefundRecord, SettlementReconciliation, SettlementReconciliationLine,
)
from .permissions import IsFinanceReviewer, IsVerifiedAccount
from .serializers import (
    DonationIntentSerializer, LedgerTransactionSerializer, PayoutRequestSerializer,
    RefundRecordSerializer, SettlementReconciliationSerializer,
)
from .services import (
    campaign_financial_summary, create_donation_intent, money, record_payout_external_result,
    record_refund_external_result, request_campaign_payout, request_refund,
    review_payout_request, review_refund,
)


def _service_call(func, **kwargs):
    try:
        return func(**kwargs)
    except DjangoValidationError as exc:
        if getattr(exc, "message_dict", None):
            raise ValidationError(exc.message_dict)
        raise ValidationError(getattr(exc, "messages", [str(exc)]))
    except DjangoPermissionDenied as exc:
        raise PermissionDenied(str(exc))


def _idempotency_key(request):
    return str(request.headers.get("Idempotency-Key") or request.data.get("idempotency_key") or "").strip()


def _is_finance_staff(user):
    return user_has_staff_role(user, "finance_reviewer") or user_has_staff_role(user, "administrator")


_SETTLEMENT_MAX_AMOUNT = Decimal("999999999999.99")
_SETTLEMENT_SUCCESS_STATES = {"success", "successful", "succeeded", "paid", "settled", "completed"}


def _parse_settlement_csv(content):
    """Parse settlement CSV without truncating identifiers or silently dropping cells."""
    required = {"merchant_reference", "provider_reference", "amount", "currency", "status"}
    extra_columns_key = object()
    try:
        reader = csv.DictReader(
            io.StringIO(content, newline=""), restkey=extra_columns_key, restval=None, strict=True,
        )
        source_headers = reader.fieldnames or []
    except csv.Error as exc:
        raise ValidationError({"file": f"Malformed settlement CSV header: {exc}."})

    normalized_headers = [str(item or "").strip().lower() for item in source_headers]
    if not normalized_headers or any(not item for item in normalized_headers):
        raise ValidationError({"file": "The settlement CSV must have non-empty column headers."})
    if len(normalized_headers) != len(set(normalized_headers)):
        raise ValidationError({"file": "The settlement CSV contains duplicate column headers."})
    headers = set(normalized_headers)
    if not required.issubset(headers):
        raise ValidationError({"file": {"required_columns": sorted(required), "received_columns": sorted(headers)}})

    parsed_rows = []
    provider_total = Decimal("0.00")
    try:
        for row_number, source in enumerate(reader, start=2):
            if len(parsed_rows) >= 10000:
                raise ValidationError({"file": "Settlement reports may contain at most 10,000 data rows."})
            if source.get(extra_columns_key) is not None:
                raise ValidationError({"file": f"CSV row {row_number} contains more values than the header."})
            row = {normalized_headers[index]: str(source.get(source_headers[index]) or "").strip()
                   for index in range(len(source_headers))}
            try:
                amount = money(row.get("amount"), field=f"row_{row_number}_amount")
            except DjangoValidationError as exc:
                raise ValidationError({"file": f"Invalid amount on CSV row {row_number}: {getattr(exc, 'messages', [str(exc)])[0]}"})
            merchant_reference = row.get("merchant_reference", "")
            provider_reference = row.get("provider_reference", "")
            provider_status = row.get("status", "").lower()
            currency = row.get("currency", "").upper()
            if not merchant_reference or not provider_reference or not provider_status or len(currency) != 3:
                raise ValidationError({"file": f"Merchant reference, provider reference, status and three-letter currency are required on CSV row {row_number}."})
            if len(merchant_reference) > 80:
                raise ValidationError({"file": f"Merchant reference exceeds 80 characters on CSV row {row_number}."})
            if len(provider_reference) > 180:
                raise ValidationError({"file": f"Provider reference exceeds 180 characters on CSV row {row_number}."})
            if len(provider_status) > 40:
                raise ValidationError({"file": f"Status exceeds 40 characters on CSV row {row_number}."})
            if currency == "NPR" and provider_status in _SETTLEMENT_SUCCESS_STATES:
                provider_total += amount
                if provider_total > _SETTLEMENT_MAX_AMOUNT:
                    raise ValidationError({"file": "Successful NPR settlement total exceeds the supported maximum."})
            parsed_rows.append({
                "row_number": row_number, "merchant_reference": merchant_reference,
                "provider_reference": provider_reference, "amount": amount,
                "currency": currency, "provider_status": provider_status,
            })
    except csv.Error as exc:
        raise ValidationError({"file": f"Malformed settlement CSV: {exc}."})

    if not parsed_rows:
        raise ValidationError({"file": "The settlement report contains no data rows."})
    return parsed_rows, provider_total


class DonationIntentListCreateView(APIView):
    permission_classes = [IsVerifiedAccount]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "finance_donation"

    def get(self, request):
        qs = DonationIntent.objects.filter(supporter=request.user).select_related("campaign").prefetch_related("refunds").order_by("-created_at")
        return Response({"results": DonationIntentSerializer(qs[:200], many=True, context={"request": request}).data})

    def post(self, request):
        campaign_id = request.data.get("campaign_id")
        try:
            campaign = Campaign.objects.get(pk=campaign_id)
        except (Campaign.DoesNotExist, ValueError, TypeError):
            raise ValidationError({"campaign_id": "A valid campaign ID is required."})
        try:
            intent, created = _service_call(
                create_donation_intent,
                campaign=campaign,
                amount=request.data.get("amount_npr", request.data.get("amount")),
                idempotency_key=_idempotency_key(request),
                supporter=request.user,
                donor_display_name=request.data.get("donor_display_name", ""),
                message_to_creator=request.data.get("message_to_creator", ""),
                is_anonymous=(request.data.get("anonymous", request.data.get("is_anonymous", False)) is True),
                reward_tier_id=request.data.get("reward_tier_id"),
                add_ons=request.data.get("add_ons") or [],
            )
        except DjangoValidationError as exc:
            if getattr(exc, "message_dict", None):
                raise ValidationError(exc.message_dict)
            raise ValidationError(getattr(exc, "messages", [str(exc)]))
        return Response(DonationIntentSerializer(intent).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class CreatorBackersView(APIView):
    """Return verified, campaign-scoped supporter records without exposing email or private profile data."""
    permission_classes = [IsVerifiedAccount]

    def get(self, request):
        from apps.campaigns.models import CampaignTeamMembership
        campaign_ids = set(Campaign.objects.filter(creator=request.user).values_list("pk", flat=True))
        campaign_ids.update(Campaign.objects.filter(
            organization__memberships__user=request.user,
            organization__memberships__status="active",
            organization__memberships__role__in=("owner", "admin"),
        ).values_list("pk", flat=True))
        campaign_ids.update(CampaignTeamMembership.objects.filter(
            user=request.user, active=True,
            role__in=(CampaignTeamMembership.Role.ANALYST,),
        ).values_list("campaign_id", flat=True))
        donations = DonationIntent.objects.filter(
            campaign_id__in=campaign_ids,
            status__in=(DonationIntent.Status.SUCCEEDED, DonationIntent.Status.REFUNDED),
            confirmed_at__isnull=False,
        ).select_related("campaign", "supporter").order_by("-confirmed_at")[:300]
        rows = []
        for donation in donations:
            display_name = "Anonymous supporter" if donation.is_anonymous else (
                donation.donor_display_name or (donation.supporter.display_name if donation.supporter_id else "Supporter") or "Supporter"
            )
            rows.append({
                "id": str(donation.pk),
                "campaign_id": str(donation.campaign_id),
                "campaign_title": donation.campaign.title,
                "display_name": display_name,
                "confirmed_amount": str(donation.amount),
                "currency": donation.currency,
                "status": donation.status,
                "created_at": donation.confirmed_at.isoformat(),
                "anonymous": donation.is_anonymous,
            })
        return Response({"results": rows})


class ContributionReceiptView(APIView):
    permission_classes = [IsVerifiedAccount]

    def get(self, request, donation_id):
        donation = DonationIntent.objects.select_related("campaign", "supporter").filter(
            pk=donation_id, supporter=request.user,
            status__in=(DonationIntent.Status.SUCCEEDED, DonationIntent.Status.REFUNDED),
            confirmed_at__isnull=False,
        ).first()
        if not donation:
            return Response({"detail": "A verified contribution receipt was not found."}, status=status.HTTP_404_NOT_FOUND)
        supporter_name = "Anonymous supporter" if donation.is_anonymous else (donation.donor_display_name or request.user.display_name or "Supporter")
        html = format_html(
            "<!doctype html><html><head><meta charset='utf-8'><title>Capital Bridge receipt</title><style>body{{font-family:Arial,sans-serif;max-width:760px;margin:48px auto;padding:24px;color:#172b45}}h1{{color:#0b2d5b}}.muted{{color:#63758a}}.row{{display:flex;justify-content:space-between;border-bottom:1px solid #dde5ec;padding:12px 0}}.amount{{font-size:28px;font-weight:700}}@media print{{button{{display:none}}}}</style></head><body><h1>Capital Bridge</h1><p class='muted'>Verified contribution receipt</p><div class='row'><span>Receipt reference</span><b>{}</b></div><div class='row'><span>Campaign</span><b>{}</b></div><div class='row'><span>Supporter</span><b>{}</b></div><div class='row'><span>Payment status</span><b>{}</b></div><div class='row'><span>Provider</span><b>{}</b></div><div class='row'><span>Provider reference</span><b>{}</b></div><div class='row'><span>Confirmed at</span><b>{}</b></div><p class='amount'>{} {}</p><p class='muted'>This receipt is generated from a server-confirmed Capital Bridge contribution record. It is not a bank statement or tax invoice.</p><button onclick='window.print()'>Print / Save as PDF</button></body></html>",
            str(donation.pk), donation.campaign.title, supporter_name, donation.status,
            donation.provider or "Not supplied", donation.provider_reference or "Not supplied",
            donation.confirmed_at.isoformat(), donation.amount, donation.currency,
        )
        response = HttpResponse(html, content_type="text/html; charset=utf-8")
        response["Cache-Control"] = "private, no-store"
        response["X-Content-Type-Options"] = "nosniff"
        response["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'"
        return response


class RefundListCreateView(APIView):
    permission_classes = [IsVerifiedAccount]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "finance_refund"

    def get(self, request):
        qs = RefundRecord.objects.select_related("donation__campaign", "requested_by", "reviewed_by", "processed_by").order_by("-created_at")
        if not _is_finance_staff(request.user):
            qs = qs.filter(requested_by=request.user)
        return Response({"results": RefundRecordSerializer(qs[:200], many=True).data})

    def post(self, request):
        donation_id = request.data.get("contribution_id") or request.data.get("donation_id")
        try:
            amount = request.data.get("amount_npr", request.data.get("amount"))
            refund, created = _service_call(
                request_refund,
                donation_id=donation_id,
                requester=request.user,
                amount=amount,
                reason=request.data.get("reason", ""),
                idempotency_key=_idempotency_key(request),
            )
        except (DjangoValidationError, DjangoPermissionDenied) as exc:
            if isinstance(exc, DjangoPermissionDenied):
                raise PermissionDenied(str(exc))
            if getattr(exc, "message_dict", None):
                raise ValidationError(exc.message_dict)
            raise ValidationError(getattr(exc, "messages", [str(exc)]))
        return Response(RefundRecordSerializer(refund).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class RefundReviewView(APIView):
    permission_classes = [IsVerifiedAccount, IsFinanceReviewer]

    def post(self, request, refund_id):
        approve = request.data.get("decision") == "approve"
        if request.data.get("decision") not in {"approve", "reject"}:
            raise ValidationError({"decision": "Choose approve or reject."})
        refund = _service_call(review_refund, refund_id=refund_id, reviewer=request.user, approve=approve, note=request.data.get("note", ""))
        return Response(RefundRecordSerializer(refund).data)


class RefundExternalResultView(APIView):
    permission_classes = [IsVerifiedAccount, IsFinanceReviewer]

    def post(self, request, refund_id):
        succeeded = request.data.get("result") == "processed"
        if request.data.get("result") not in {"processed", "failed"}:
            raise ValidationError({"result": "Result must be processed or failed."})
        refund = _service_call(
            record_refund_external_result,
            refund_id=refund_id,
            processor=request.user,
            succeeded=succeeded,
            external_reference=request.data.get("external_reference", ""),
            failure_reason=request.data.get("failure_reason", ""),
        )
        return Response(RefundRecordSerializer(refund).data)


class PayoutListCreateView(APIView):
    permission_classes = [IsVerifiedAccount]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "finance_payout"

    def get(self, request):
        qs = PayoutRequest.objects.select_related("campaign", "requested_by", "reviewed_by", "processed_by").order_by("-created_at")
        if not _is_finance_staff(request.user):
            qs = qs.filter(Q(requested_by=request.user) | Q(campaign__creator=request.user))
        return Response({"results": PayoutRequestSerializer(qs[:200], many=True).data})

    def post(self, request):
        payout, created = _service_call(
            request_campaign_payout,
            campaign_id=request.data.get("campaign_id"),
            requester=request.user,
            amount=request.data.get("amount_npr", request.data.get("amount")),
            idempotency_key=_idempotency_key(request),
        )
        return Response(PayoutRequestSerializer(payout).data, status=status.HTTP_201_CREATED if created else status.HTTP_200_OK)


class PayoutReviewView(APIView):
    permission_classes = [IsVerifiedAccount, IsFinanceReviewer]

    def post(self, request, payout_id):
        decision = request.data.get("decision")
        if decision not in {"approve", "reject"}:
            raise ValidationError({"decision": "Choose approve or reject."})
        payout = _service_call(review_payout_request, payout_id=payout_id, reviewer=request.user, approve=decision == "approve", note=request.data.get("note", ""))
        return Response(PayoutRequestSerializer(payout).data)


class PayoutExternalResultView(APIView):
    permission_classes = [IsVerifiedAccount, IsFinanceReviewer]

    def post(self, request, payout_id):
        result = request.data.get("result")
        if result not in {"paid_externally", "failed"}:
            raise ValidationError({"result": "Result must be paid_externally or failed."})
        payout = _service_call(
            record_payout_external_result,
            payout_id=payout_id,
            processor=request.user,
            succeeded=result == "paid_externally",
            external_reference=request.data.get("external_reference", ""),
            failure_reason=request.data.get("failure_reason", ""),
        )
        return Response(PayoutRequestSerializer(payout).data)


class CreatorFinanceSummaryView(APIView):
    permission_classes = [IsVerifiedAccount]

    def get(self, request):
        campaigns = list(
            Campaign.objects.filter(
                Q(creator=request.user)
                | Q(
                    organization__memberships__user=request.user,
                    organization__memberships__status="active",
                    organization__memberships__role__in=("owner", "admin"),
                )
            ).distinct().order_by("-created_at")
        )
        campaign_summaries = []
        gross = Decimal("0.00")
        available = Decimal("0.00")
        paid_out = Decimal("0.00")
        refunded = Decimal("0.00")
        eligible = False
        all_balances_integrity_ok = True
        transactions = []
        all_campaign_ids = [item.pk for item in campaigns]
        for campaign in campaigns:
            summary = campaign_financial_summary(campaign)
            gross += summary["gross_received_npr"]
            available += summary["available_balance_npr"]
            paid_out += summary["paid_out_npr"]
            refunded += summary["refunded_npr"]
            campaign_balance_ok = summary["available_balance_npr"] >= 0
            all_balances_integrity_ok = all_balances_integrity_ok and campaign_balance_ok
            payout_allowed = (
                campaign_balance_ok
                and campaign.status == Campaign.Status.COMPLETED
                and campaign.payment_eligibility == Campaign.PaymentEligibility.ENABLED
                and campaign.identity_verification_status == Campaign.VerificationStatus.VERIFIED
                and campaign.beneficiary_verification_status == Campaign.VerificationStatus.VERIFIED
                and campaign.campaign_verification_status == Campaign.VerificationStatus.VERIFIED
                and summary["available_balance_npr"] > 0
            )
            eligible = eligible or payout_allowed
            campaign_summaries.append({
                "id": str(campaign.pk), "title": campaign.title, "currency": campaign.currency,
                "gross_received_npr": str(summary["gross_received_npr"]),
                "available_balance_npr": str(summary["available_balance_npr"]),
                "paid_out_npr": str(summary["paid_out_npr"]), "refunded_npr": str(summary["refunded_npr"]),
                "payout_request_allowed": payout_allowed,
                "balance_integrity_ok": campaign_balance_ok,
                "status": campaign.status,
            })
        donations = DonationIntent.objects.filter(
            campaign_id__in=all_campaign_ids,
            status__in=(DonationIntent.Status.SUCCEEDED, DonationIntent.Status.REFUNDED),
        ).select_related("campaign").order_by("-confirmed_at")[:50]
        for donation in donations:
            transactions.append({
                "id": str(donation.pk), "campaign_id": str(donation.campaign_id),
                "campaign_title": donation.campaign.title, "amount": str(donation.amount),
                "currency": donation.currency, "status": donation.status, "verified": bool(donation.confirmed_at),
                "provider": donation.provider, "transaction_reference": donation.provider_reference,
                "created_at": donation.confirmed_at.isoformat() if donation.confirmed_at else donation.created_at.isoformat(),
            })
        payouts = PayoutRequest.objects.filter(campaign_id__in=all_campaign_ids).order_by("-created_at")[:50]
        return Response({
            "currency": "NPR", "gross_received_npr": str(gross), "pending_settlement_npr": None,
            "available_balance_npr": str(available), "paid_out_npr": str(paid_out), "refunded_npr": str(refunded),
            "balance_integrity_ok": all_balances_integrity_ok,
            "payout_request_allowed": eligible and all_balances_integrity_ok, "campaigns": campaign_summaries,
            "transactions": transactions, "payouts": PayoutRequestSerializer(payouts, many=True).data,
        })


class LedgerTransactionListView(APIView):
    permission_classes = [IsVerifiedAccount, IsFinanceReviewer]

    def get(self, request):
        qs = LedgerTransaction.objects.prefetch_related("entries__account", "entries__campaign").order_by("-created_at")
        if request.query_params.get("reference_type"):
            qs = qs.filter(reference_type=request.query_params["reference_type"])
        return Response({"results": LedgerTransactionSerializer(qs[:200], many=True).data})


class SettlementReconciliationListCreateView(APIView):
    permission_classes = [IsVerifiedAccount, IsFinanceReviewer]
    parser_classes = [MultiPartParser, FormParser]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "finance_reconciliation"

    def get(self, request):
        qs = SettlementReconciliation.objects.prefetch_related("lines").select_related("created_by", "reviewed_by")
        return Response({"results": SettlementReconciliationSerializer(qs[:100], many=True).data})

    @transaction.atomic
    def post(self, request):
        upload = request.FILES.get("file")
        provider = str(request.data.get("provider", "")).strip().lower()
        allowed = {"esewa", "khalti", "fonepay", "connectips"}
        if provider not in allowed:
            raise ValidationError({"provider": "Choose a supported provider code."})
        if not upload or not upload.name.lower().endswith(".csv"):
            raise ValidationError({"file": "Upload a CSV settlement report."})
        if upload.size <= 0 or upload.size > 5 * 1024 * 1024:
            raise ValidationError({"file": "CSV size must be between 1 byte and 5 MB."})
        raw = upload.read()
        if b"\x00" in raw:
            raise ValidationError({"file": "The uploaded file is not valid UTF-8 CSV."})
        try:
            content = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise ValidationError({"file": "The CSV must use UTF-8 encoding."})
        digest = hashlib.sha256(raw).hexdigest()
        existing = SettlementReconciliation.objects.filter(provider=provider, source_sha256=digest).first()
        if existing:
            return Response(SettlementReconciliationSerializer(existing).data, status=status.HTTP_200_OK)
        parsed_rows, provider_total = _parse_settlement_csv(content)

        duplicates = {key for key, count in Counter(item["merchant_reference"] for item in parsed_rows).items() if count > 1}
        duplicate_provider_references = {
            key for key, count in Counter(item["provider_reference"] for item in parsed_rows if item["provider_reference"]).items()
            if count > 1
        }
        try:
            with transaction.atomic():
                reconciliation = SettlementReconciliation.objects.create(
                    provider=provider,
                    source_file_name=Path(upload.name).name[:180],
                    source_sha256=digest,
                    status=SettlementReconciliation.Status.NEEDS_REVIEW,
                    row_count=len(parsed_rows),
                    provider_total=provider_total,
                    created_by=request.user,
                )
        except IntegrityError:
            # Another request may have imported the same provider file after the
            # duplicate pre-check. Resolve the unique-key race idempotently.
            existing = SettlementReconciliation.objects.filter(provider=provider, source_sha256=digest).first()
            if existing:
                return Response(SettlementReconciliationSerializer(existing).data, status=status.HTTP_200_OK)
            raise
        lines = []
        matched = 0
        for row in parsed_rows:
            match_status = SettlementReconciliationLine.MatchStatus.MATCHED
            note = ""
            attempt = None
            if row["merchant_reference"] in duplicates or row["provider_reference"] in duplicate_provider_references:
                match_status = SettlementReconciliationLine.MatchStatus.DUPLICATE_REFERENCE
                note = "The merchant or provider reference appears more than once in this report."
            else:
                attempt = PaymentAttempt.objects.select_related("donation").filter(
                    provider=provider, merchant_reference=row["merchant_reference"],
                ).first()
                success_status = row["provider_status"] in {"success", "successful", "succeeded", "paid", "settled", "completed"}
                if not success_status:
                    match_status = SettlementReconciliationLine.MatchStatus.UNSUPPORTED_STATUS
                    note = "Only successful settlement rows are matched in this report version."
                elif not attempt:
                    match_status = SettlementReconciliationLine.MatchStatus.UNKNOWN_ATTEMPT
                    note = "No payment attempt matches this merchant reference and provider."
                elif row["currency"] != attempt.currency:
                    match_status = SettlementReconciliationLine.MatchStatus.CURRENCY_MISMATCH
                    note = "Provider report currency differs from the payment attempt."
                elif row["amount"] != attempt.amount:
                    match_status = SettlementReconciliationLine.MatchStatus.AMOUNT_MISMATCH
                    note = "Provider report amount differs from the payment attempt."
                elif attempt.status != PaymentAttempt.Status.SUCCEEDED or attempt.donation.status != DonationIntent.Status.SUCCEEDED:
                    match_status = SettlementReconciliationLine.MatchStatus.PAYMENT_NOT_CONFIRMED
                    note = "A settlement report cannot itself confirm a contribution."
                elif not LedgerTransaction.objects.filter(
                    reference_type="donation", reference_id=str(attempt.donation_id), status=LedgerTransaction.Status.POSTED,
                ).exists():
                    match_status = SettlementReconciliationLine.MatchStatus.LEDGER_MISSING
                    note = "Payment is confirmed but its ledger posting is missing."
                elif row["provider_reference"] != attempt.provider_reference:
                    match_status = SettlementReconciliationLine.MatchStatus.PROVIDER_REFERENCE_MISMATCH
                    note = "Provider transaction reference differs from the verified payment record."
                if match_status == SettlementReconciliationLine.MatchStatus.MATCHED:
                    matched += 1
            lines.append(SettlementReconciliationLine(
                reconciliation=reconciliation,
                row_number=row["row_number"],
                merchant_reference=row["merchant_reference"],
                provider_reference=row["provider_reference"],
                amount=row["amount"], currency=row["currency"], provider_status=row["provider_status"],
                match_status=match_status, payment_attempt_id=attempt.pk if attempt else None, note=note,
            ))
        SettlementReconciliationLine.objects.bulk_create(lines)
        reconciliation.matched_count = matched
        reconciliation.exception_count = len(lines) - matched
        reconciliation.status = SettlementReconciliation.Status.READY if matched == len(lines) else SettlementReconciliation.Status.NEEDS_REVIEW
        reconciliation.save(update_fields=["matched_count", "exception_count", "status"])
        reconciliation = SettlementReconciliation.objects.prefetch_related("lines").get(pk=reconciliation.pk)
        return Response(SettlementReconciliationSerializer(reconciliation).data, status=status.HTTP_201_CREATED)


class SettlementReconciliationReviewView(APIView):
    permission_classes = [IsVerifiedAccount, IsFinanceReviewer]

    @transaction.atomic
    def post(self, request, reconciliation_id):
        reconciliation = SettlementReconciliation.objects.select_for_update(of=("self",)).filter(pk=reconciliation_id).first()
        if not reconciliation:
            raise Http404
        decision = request.data.get("decision")
        note = str(request.data.get("note", "")).strip()[:500]
        if reconciliation.created_by_id == request.user.pk:
            raise PermissionDenied("The report uploader cannot independently approve their own reconciliation.")
        if reconciliation.status not in {SettlementReconciliation.Status.READY, SettlementReconciliation.Status.NEEDS_REVIEW}:
            raise ValidationError({"status": "This reconciliation has already been finalized."})
        if decision == "reconciled":
            if reconciliation.status != SettlementReconciliation.Status.READY or reconciliation.exception_count != 0:
                raise ValidationError({"decision": "A report with unmatched or mismatched rows cannot be marked reconciled."})
            reconciliation.status = SettlementReconciliation.Status.RECONCILED
        elif decision == "rejected":
            if len(note) < 5:
                raise ValidationError({"note": "Provide a reason of at least five characters when rejecting a report."})
            reconciliation.status = SettlementReconciliation.Status.REJECTED
        else:
            raise ValidationError({"decision": "Choose reconciled or rejected."})
        reconciliation.reviewed_by = request.user
        reconciliation.review_note = note
        reconciliation.reviewed_at = timezone.now()
        reconciliation.save(update_fields=["status", "reviewed_by", "review_note", "reviewed_at"])
        reconciliation = SettlementReconciliation.objects.prefetch_related("lines").get(pk=reconciliation.pk)
        return Response(SettlementReconciliationSerializer(reconciliation).data)
