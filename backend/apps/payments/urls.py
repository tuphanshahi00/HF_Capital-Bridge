from django.urls import path

from . import views

urlpatterns = [
    path("options/", views.PaymentOptionsView.as_view(), name="payment-options"),
    path("quote/", views.PaymentQuoteView.as_view(), name="payment-quote"),
    path("initiate/", views.PaymentInitiateView.as_view(), name="payment-initiate"),
    path("status/", views.PaymentStatusView.as_view(), name="payment-status"),
    path("contributions/", views.BackerContributionsView.as_view(), name="payment-contributions"),
]
