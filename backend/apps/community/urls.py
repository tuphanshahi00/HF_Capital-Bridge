from django.urls import path

from . import views

urlpatterns = [
    path("devices/", views.DeviceTokenView.as_view(), name="community-devices"),
    path("follows/", views.CampaignFollowListView.as_view(), name="community-follows"),
    path("feed/", views.CommunityFeedView.as_view(), name="community-feed"),
    path("notifications/", views.NotificationListView.as_view(), name="community-notifications"),
    path("notifications/read-all/", views.NotificationReadAllView.as_view(), name="community-notifications-read-all"),
    path("notifications/<uuid:notification_id>/", views.NotificationDetailView.as_view(), name="community-notification-detail"),
    path("creator/comments/", views.CreatorCommentsView.as_view(), name="community-creator-comments"),
    path("campaigns/<slug:slug>/comments/", views.CampaignCommentsView.as_view(), name="community-campaign-comments"),
    path("campaigns/<slug:slug>/comments/<uuid:comment_id>/", views.CampaignCommentDetailView.as_view(), name="community-comment-detail"),
    path("campaigns/<slug:slug>/comments/<uuid:comment_id>/report/", views.CampaignCommentReportView.as_view(), name="community-comment-report"),
    path("polls/", views.CampaignPollListCreateView.as_view(), name="community-polls"),
    path("polls/vote/", views.CampaignPollVoteView.as_view(), name="community-poll-vote"),
    path("polls/<uuid:poll_id>/", views.CampaignPollDetailView.as_view(), name="community-poll-detail"),
    path("moderation/comment-reports/", views.CommentReportsQueueView.as_view(), name="community-comment-reports"),
    path("moderation/comment-reports/<uuid:report_id>/", views.CommentReportReviewView.as_view(), name="community-comment-report-review"),
]
