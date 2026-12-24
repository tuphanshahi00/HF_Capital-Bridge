from django.urls import path

from . import views

urlpatterns = [
    path("donation-intents/", views.DonationIntentListCreateView.as_view(), name="finance-donation-intents"),
    path("refunds/", views.RefundListCreateView.as_view(), name="finance-refunds"),
    path("refunds/<uuid:refund_id>/review/", views.RefundReviewView.as_view(), name="finance-refund-review"),
    path("refunds/<uuid:refund_id>/result/", views.RefundExternalResultView.as_view(), name="finance-refund-result"),
    path("payouts/", views.PayoutListCreateView.as_view(), name="finance-payouts"),
    path("payouts/<uuid:payout_id>/review/", views.PayoutReviewView.as_view(), name="finance-payout-review"),
    path("payouts/<uuid:payout_id>/result/", views.PayoutExternalResultView.as_view(), name="finance-payout-result"),
    path("creator-summary/", views.CreatorFinanceSummaryView.as_view(), name="finance-creator-summary"),
    path("creator-backers/", views.CreatorBackersView.as_view(), name="finance-creator-backers"),
    path("contributions/<uuid:donation_id>/receipt/", views.ContributionReceiptView.as_view(), name="finance-contribution-receipt"),
    path("ledger/", views.LedgerTransactionListView.as_view(), name="finance-ledger"),
    path("reconciliations/", views.SettlementReconciliationListCreateView.as_view(), name="finance-reconciliations"),
    path("reconciliations/<uuid:reconciliation_id>/review/", views.SettlementReconciliationReviewView.as_view(), name="finance-reconciliation-review"),
]
