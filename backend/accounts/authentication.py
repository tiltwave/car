from django.conf import settings
from drf_spectacular.extensions import OpenApiAuthenticationExtension
from rest_framework.authentication import BaseAuthentication, SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed

from .models import LoginCredential
from .services import token_digest


class AccountAuthentication(BaseAuthentication):
    def authenticate(self, request):
        header = request.headers.get("Authorization", "")
        if header:
            parts = header.split()
            if len(parts) != 2 or parts[0] != "Bearer":
                raise AuthenticationFailed("Invalid authentication.")
            raw, kind = parts[1], LoginCredential.Kind.MOBILE
        else:
            raw, kind = request.COOKIES.get(settings.ACCOUNT_COOKIE_NAME), LoginCredential.Kind.WEB
        if not raw:
            return None
        if len(raw) > 128:
            raise AuthenticationFailed("Invalid authentication.")
        credential = (
            LoginCredential.objects.select_related("account__user")
            .filter(digest=token_digest(raw), kind=kind, revoked_at=None)
            .first()
        )
        if not credential or not credential.account.can_authenticate:
            raise AuthenticationFailed("Sign-in required.")
        if kind == LoginCredential.Kind.WEB:
            SessionAuthentication().enforce_csrf(request)
        return credential.account.user, credential

    def authenticate_header(self, request):
        return "Bearer"


class AccountAuthenticationScheme(OpenApiAuthenticationExtension):
    target_class = "accounts.authentication.AccountAuthentication"
    name = ["mobileBearer", "accountCookie"]

    def get_security_definition(self, auto_schema):
        return [
            {"type": "http", "scheme": "bearer"},
            {"type": "apiKey", "in": "cookie", "name": settings.ACCOUNT_COOKIE_NAME},
        ]

    def get_security_requirement(self, auto_schema):
        return [{"mobileBearer": []}, {"accountCookie": []}]


def set_login_cookie(response, raw):
    response.set_cookie(
        settings.ACCOUNT_COOKIE_NAME,
        raw,
        max_age=settings.ACCOUNT_COOKIE_AGE,
        secure=settings.SESSION_COOKIE_SECURE,
        httponly=True,
        samesite="Lax",
        path="/api/v1/",
    )
