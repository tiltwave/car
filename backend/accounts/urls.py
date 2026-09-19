from django.urls import path

from . import views

urlpatterns = [
    path("csrf/", views.CsrfView.as_view(), name="account-csrf"),
    path("register/", views.RegistrationView.as_view(), name="account-register"),
    path("email/request/", views.EmailRequestView.as_view(), name="account-email-request"),
    path("email/confirm/", views.EmailLinkView.as_view(), name="account-email-confirm"),
    path("email/redeem/", views.RedeemView.as_view(), name="account-email-redeem"),
    path("login/", views.PasswordLoginView.as_view(), name="account-login"),
    path("logout/", views.LogoutView.as_view(), name="account-logout"),
    path("me/", views.MeView.as_view(), name="account-me"),
    path("me/password/", views.PasswordSetupView.as_view(), name="account-password"),
    path("me/deactivate/", views.DeactivateView.as_view(), name="account-deactivate"),
    path("profiles/<uuid:account_id>/", views.PublicProfileView.as_view(), name="account-profile"),
]
