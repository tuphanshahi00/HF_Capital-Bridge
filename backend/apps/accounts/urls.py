from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.CsrfBootstrapView.as_view(), name="auth-csrf"),
    path("register/", views.RegisterView.as_view(), name="auth-register"),
    path("verify-email/", views.VerifyEmailView.as_view(), name="auth-verify-email"),
    path("resend-verification/", views.ResendVerificationView.as_view(), name="auth-resend-verification"),
    path("availability/", views.AvailabilityView.as_view(), name="auth-availability"),
    path("login/", views.LoginView.as_view(), name="auth-login"),
    path("logout/", views.LogoutView.as_view(), name="auth-logout"),
    path("me/", views.CurrentUserView.as_view(), name="auth-me"),
    path("me/verification-cases/", views.MyIdentityVerificationCasesView.as_view(), name="auth-my-verification-cases"),
    path("avatar/", views.AvatarView.as_view(), name="auth-avatar"),
    path("avatar/<uuid:user_id>/", views.AvatarFileView.as_view(), name="auth-avatar-file"),
    path("sessions/", views.ActiveSessionsView.as_view(), name="auth-sessions"),
    path("sessions/<str:session_id>/", views.RevokeSessionView.as_view(), name="auth-session-revoke"),
    path("password/change/", views.PasswordChangeView.as_view(), name="auth-password-change"),
    path("password/reset/request/", views.PasswordResetRequestView.as_view(), name="auth-password-reset-request"),
    path("password/reset/confirm/", views.PasswordResetConfirmView.as_view(), name="auth-password-reset-confirm"),
    path("deactivate/", views.DeactivateAccountView.as_view(), name="auth-deactivate"),
]
