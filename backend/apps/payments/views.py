from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.exceptions import ValidationError
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from apps.accounts.permissions import IsEmailVerified
from apps.finance.serializers import DonationIntentSerializer
from apps.finance.models import DonationIntent
from .models import PaymentAttempt
from .providers import ProviderNotConfigured
from .services import available_checkout_providers, create_payment_quote, initiate_payment_from_quote


def _payment_error(exc):
    if getattr(exc, "message_dict", None):
        return exc.message_dict
    return getattr(exc, "messages", [str(exc)])


def _idempotency_key(request):
    return str(request.headers.get("Idempotency-Key") or request.data.get("idempotency_key") or "").strip()


class PaymentOptionsView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        maximum = getattr(settings, "PAYMENT_MAXIMUM_AMOUNT_NPR", "")
        return Response({
            "currency": "NPR",
            "minimum_amount_npr": str(getattr(settings, "PAYMENT_MINIMUM_AMOUNT_NPR", "10.00")),
            "maximum_amount_npr": str(maximum) if maximum else None,
            "providers": available_checkout_providers(),
            "checkout_enabled": bool(available_checkout_providers()),
            "message": "No payment gateway is enabled. Merchant onboarding and provider verification are pending.",
            "fee_status": "not_configured",
        })


class PaymentQuoteView(APIView):
    permission_classes = [IsEmailVerified]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment_quote"

    def post(self, request):
        try:
            quote = create_payment_quote(
                supporter=request.user,
                campaign_id=request.data.get("campaign_id"),
                amount_npr=request.data.get("amount_npr"),
                currency=request.data.get("currency", "NPR"),
                reward_tier_id=request.data.get("reward_tier_id"),
                add_ons=request.data.get("add_ons") or [],
                anonymous=request.data.get("anonymous") is True,
                donor_display_name=request.data.get("donor_display_name", ""),
                message_to_creator=request.data.get("message_to_creator", ""),
            )
        except DjangoValidationError as exc:
            raise ValidationError(_payment_error(exc))
        return Response({
            "quote": {
                "quote_id": str(quote.pk),
                "currency": quote.currency,
                "subtotal_npr": str(quote.subtotal),
                "platform_fee_npr": str(quote.platform_fee),
                "processing_fee_npr": str(quote.processing_fee),
                "total_npr": str(quote.total),
                "line_items": quote.line_items,
                "expires_at": quote.expires_at.isoformat(),
                "fee_status": "not_configured",
            },
        }, status=status.HTTP_201_CREATED)


class PaymentInitiateView(APIView):
    permission_classes = [IsEmailVerified]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "payment_initiate"

    def post(self, request):
        try:
            attempt = initiate_payment_from_quote(
                quote_id=request.data.get("quote_id"),
                supporter=request.user,
                provider=request.data.get("provider", ""),
                idempotency_key=_idempotency_key(request),
            )
        except ProviderNotConfigured as exc:
            return Response({"code": "provider_not_configured", "detail": str(exc)}, status=status.HTTP_503_SERVICE_UNAVAILABLE)
        except DjangoValidationError as exc:
            raise ValidationError(_payment_error(exc))
        return Response({
            "payment_id": str(attempt.pk),
            "status": attempt.status,
            "verified": False,
            "gateway": None,
        }, status=status.HTTP_201_CREATED)


class PaymentStatusView(APIView):
    permission_classes = [IsEmailVerified]

    def get(self, request):
        payment_id = request.query_params.get("payment_id", "")
        attempt = PaymentAttempt.objects.select_related("donation", "donation__campaign").filter(
            pk=payment_id, donation__supporter=request.user,
        ).first()
        if not attempt:
            return Response({"detail": "Payment attempt not found."}, status=status.HTTP_404_NOT_FOUND)
        verified = bool(
            attempt.status == PaymentAttempt.Status.SUCCEEDED
            and attempt.confirmed_at
            and attempt.donation.status == DonationIntent.Status.SUCCEEDED
            and attempt.donation.confirmed_at
        )
        return Response({
            "payment_id": str(attempt.pk),
            "donation_id": str(attempt.donation_id),
            "campaign": {"id": str(attempt.donation.campaign_id), "title": attempt.donation.campaign.title},
            "amount": str(attempt.amount),
            "currency": attempt.currency,
            "provider": attempt.provider,
            "status": attempt.status,
            "verified": verified,
            "transaction_reference": attempt.provider_reference,
            "created_at": attempt.created_at.isoformat(),
            "confirmed_at": attempt.confirmed_at.isoformat() if attempt.confirmed_at else None,
            "receipt_url": None,
        })


class BackerContributionsView(APIView):
    permission_classes = [IsEmailVerified]

    def get(self, request):
        qs = DonationIntent.objects.filter(supporter=request.user).select_related("campaign").prefetch_related("refunds").order_by("-created_at")
        return Response({"results": DonationIntentSerializer(qs[:200], many=True).data})
