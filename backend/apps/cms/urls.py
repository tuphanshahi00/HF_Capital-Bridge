from django.urls import path, re_path

from . import views

KIND = r"(?P<kind>pages|articles)"

urlpatterns = [
    path("pages/<slug:slug>/", views.PublicPageView.as_view(), name="cms-public-page"),
    path("articles/", views.PublicArticleListView.as_view(), name="cms-public-articles"),
    path("articles/<slug:slug>/", views.PublicArticleDetailView.as_view(), name="cms-public-article"),
    path("media/<uuid:asset_id>/file/", views.PublicMediaFileView.as_view(), name="cms-media-file"),
    path("manage/me/", views.ManageMeView.as_view(), name="cms-manage-me"),
    path("manage/media/", views.ManageMediaListCreateView.as_view(), name="cms-manage-media"),
    path("manage/media/<uuid:asset_id>/", views.ManageMediaDetailView.as_view(), name="cms-manage-media-detail"),
    re_path(rf"^manage/{KIND}/$", views.ManageEntryListCreateView.as_view(), name="cms-manage-list"),
    re_path(rf"^manage/{KIND}/(?P<entry_id>[0-9a-f-]{{36}})/$", views.ManageEntryDetailView.as_view(), name="cms-manage-detail"),
    re_path(rf"^manage/{KIND}/(?P<entry_id>[0-9a-f-]{{36}})/transition/$", views.ManageEntryTransitionView.as_view(), name="cms-manage-transition"),
    re_path(rf"^manage/{KIND}/(?P<entry_id>[0-9a-f-]{{36}})/revisions/$", views.ManageRevisionListView.as_view(), name="cms-manage-revisions"),
    re_path(rf"^manage/{KIND}/(?P<entry_id>[0-9a-f-]{{36}})/revisions/(?P<version>[0-9]+)/restore/$", views.ManageRevisionRestoreView.as_view(), name="cms-manage-restore"),
]
