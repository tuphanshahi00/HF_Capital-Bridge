from django.urls import path

from . import views

urlpatterns = [
    path("backer/orders/", views.BackerRewardOrdersView.as_view(), name="fulfilment-backer-orders"),
    path("orders/survey/", views.BackerRewardSurveyView.as_view(), name="fulfilment-order-survey"),
    path("orders/shipping/", views.BackerRewardShippingView.as_view(), name="fulfilment-order-shipping"),
    path("creator/orders/", views.CreatorRewardOrdersView.as_view(), name="fulfilment-creator-orders"),
    path("creator/survey-campaigns/", views.CreatorSurveyCampaignsView.as_view(), name="fulfilment-creator-survey-campaigns"),
    path("creator/orders/update/", views.CreatorRewardOrderUpdateView.as_view(), name="fulfilment-creator-order-update"),
    path("campaigns/<slug:slug>/survey-questions/", views.CampaignSurveyQuestionsView.as_view(), name="fulfilment-survey-questions"),
    path("campaigns/<slug:slug>/survey-questions/<uuid:question_id>/", views.CampaignSurveyQuestionDetailView.as_view(), name="fulfilment-survey-question-detail"),
]
