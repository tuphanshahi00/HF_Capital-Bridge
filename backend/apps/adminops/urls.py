from django.urls import path

from . import views

urlpatterns = [
    path("dashboard/", views.AdminDashboardView.as_view(), name="admin-dashboard"),
    path("users/", views.AdminUserListView.as_view(), name="admin-users"),
    path("users/<uuid:user_id>/status/", views.AdminUserStatusView.as_view(), name="admin-user-status"),
    path("creators/", views.AdminCreatorListView.as_view(), name="admin-creators"),
    path("campaigns/", views.AdminCampaignListView.as_view(), name="admin-campaigns"),
    path("organizations/", views.AdminOrganizationListView.as_view(), name="admin-organizations"),
    path("identity-verification-cases/", views.AdminIdentityVerificationCasesView.as_view(), name="admin-identity-verification-cases"),
    path("identity-verification-cases/<uuid:case_id>/review/", views.AdminIdentityVerificationReviewView.as_view(), name="admin-identity-verification-review"),
    path("organizations/<uuid:organization_id>/evidence/", views.AdminOrganizationEvidenceListView.as_view(), name="admin-organization-evidence-list"),
    path("organizations/<uuid:organization_id>/verification/", views.AdminOrganizationVerificationView.as_view(), name="admin-organization-verification"),
    path("organizations/<uuid:organization_id>/evidence/<uuid:evidence_id>/review/", views.AdminOrganizationEvidenceReviewView.as_view(), name="admin-organization-evidence-review"),
    path("payments/", views.AdminPaymentListView.as_view(), name="admin-payments"),
    path("refunds/", views.AdminRefundListView.as_view(), name="admin-refunds"),
    path("payouts/", views.AdminPayoutListView.as_view(), name="admin-payouts"),
    path("reports/", views.AdminCommentReportListView.as_view(), name="admin-reports"),
    path("staff-role-requests/", views.StaffRoleChangeRequestListCreateView.as_view(), name="admin-staff-role-requests"),
    path("staff-role-requests/<uuid:request_id>/review/", views.StaffRoleChangeRequestReviewView.as_view(), name="admin-staff-role-request-review"),
    path("audit-logs/", views.AdminAuditLogListView.as_view(), name="admin-audit-logs"),
    path("support/", views.SupportTicketListCreateView.as_view(), name="admin-support"),
    path("support/<uuid:ticket_id>/", views.SupportTicketDetailView.as_view(), name="admin-support-detail"),
    path("feedback/", views.FeedbackListCreateView.as_view(), name="admin-feedback"),
    path("feedback/<uuid:feedback_id>/", views.FeedbackDetailView.as_view(), name="admin-feedback-detail"),
    path("security/controls/", views.SecurityControlEvidenceListCreateView.as_view(), name="admin-security-controls"),
    path("security/controls/<uuid:evidence_id>/review/", views.SecurityControlEvidenceReviewView.as_view(), name="admin-security-control-review"),
    path("security/penetration-tests/", views.PenetrationTestAssessmentListCreateView.as_view(), name="admin-security-pentests"),
    path("security/penetration-tests/<uuid:assessment_id>/review/", views.PenetrationTestAssessmentReviewView.as_view(), name="admin-security-pentest-review"),
    path("security/launch-readiness/", views.AdminLaunchReadinessView.as_view(), name="admin-launch-readiness"),
    path("analytics/", views.AdminAnalyticsView.as_view(), name="admin-analytics"),
]
