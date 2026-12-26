from django.urls import path

from . import views

urlpatterns = [
    path("", views.ConversationsView.as_view()),
    path("<uuid:pk>/", views.MessagesView.as_view()),
]
