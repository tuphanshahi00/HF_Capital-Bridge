from django.urls import path

from . import views

urlpatterns = [
    path("", views.CampaignListCreateView.as_view(), name="campaign-list-create"),
    path("stats/", views.PublicStatsView.as_view(), name="campaign-stats"),
    path("mine/", views.MyCampaignsView.as_view(), name="campaign-mine"),
    path("review-queue/", views.CampaignReviewQueueView.as_view(), name="campaign-review-queue"),
    path("updates/mine/", views.MyCampaignUpdatesView.as_view(), name="campaign-updates-mine"),
    path("<slug:slug>/studio/", views.CampaignStudioView.as_view(), name="campaign-studio"),
    path("<slug:slug>/media/", views.CampaignMediaView.as_view(), name="campaign-media"),
    path("<slug:slug>/media/<uuid:media_id>/", views.CampaignMediaDetailView.as_view(), name="campaign-media-detail"),
    path("<slug:slug>/media/<uuid:media_id>/file/", views.CampaignMediaFileView.as_view(), name="campaign-media-file"),
    path("<slug:slug>/evidence/", views.CampaignEvidenceView.as_view(), name="campaign-evidence"),
    path("<slug:slug>/evidence/<uuid:evidence_id>/file/", views.CampaignEvidenceFileView.as_view(), name="campaign-evidence-file"),
    path("<slug:slug>/evidence/<uuid:evidence_id>/review/", views.CampaignEvidenceReviewView.as_view(), name="campaign-evidence-review"),
    path("<slug:slug>/evidence/<uuid:evidence_id>/review-history/", views.CampaignEvidenceReviewHistoryView.as_view(), name="campaign-evidence-review-history"),
    path("<slug:slug>/review-assignment/", views.CampaignReviewAssignmentView.as_view(), name="campaign-review-assignment"),
    path("<slug:slug>/", views.CampaignDetailView.as_view(), name="campaign-detail"),
    path("<slug:slug>/submit/", views.CampaignSubmitView.as_view(), name="campaign-submit"),
    path("<slug:slug>/review/", views.CampaignReviewDecisionView.as_view(), name="campaign-review"),
    path("<slug:slug>/review-history/", views.CampaignReviewHistoryView.as_view(), name="campaign-review-history"),
    path("<slug:slug>/publish/", views.CampaignPublishView.as_view(), name="campaign-publish"),
    path("<slug:slug>/team/", views.CampaignTeamView.as_view(), name="campaign-team"),
    path("<slug:slug>/team/<uuid:membership_id>/", views.CampaignTeamMemberDetailView.as_view(), name="campaign-team-member-detail"),
    path("<slug:slug>/updates/", views.CampaignUpdatesView.as_view(), name="campaign-updates"),
    path("<slug:slug>/updates/<uuid:update_id>/", views.CampaignUpdateDetailView.as_view(), name="campaign-update-detail"),
]
