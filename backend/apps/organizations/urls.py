from django.urls import path

from . import views

urlpatterns = [
    path("", views.OrganizationCollectionView.as_view(), name="organization-list-create"),
    path("<uuid:organization_id>/evidence/", views.OrganizationEvidenceView.as_view(), name="organization-evidence"),
    path("<uuid:organization_id>/evidence/submit/", views.OrganizationEvidenceSubmitView.as_view(), name="organization-evidence-submit"),
    path("<uuid:organization_id>/evidence/<uuid:evidence_id>/file/", views.OrganizationEvidenceFileView.as_view(), name="organization-evidence-file"),
    path("invitations/accept/", views.AcceptOrganizationInvitationView.as_view(), name="organization-invite-accept"),
    path("<uuid:pk>/", views.OrganizationDetailView.as_view(), name="organization-detail"),
    path("<uuid:organization_id>/members/", views.OrganizationMembersView.as_view(), name="organization-members"),
    path("<uuid:organization_id>/invitations/", views.OrganizationInvitationCreateView.as_view(), name="organization-invite-create"),
    path("<uuid:organization_id>/transfer-ownership/", views.OrganizationOwnershipTransferView.as_view(), name="organization-transfer-ownership"),
    path("<uuid:organization_id>/members/<uuid:membership_id>/", views.OrganizationMemberDetailView.as_view(), name="organization-member-detail"),
]
