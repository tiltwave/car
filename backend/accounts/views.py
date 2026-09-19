from django.conf import settings
from django.contrib.auth.password_validation import get_password_validators, validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.middleware.csrf import get_token, rotate_token
from django.shortcuts import get_object_or_404
from django.utils import timezone
from drf_spectacular.utils import OpenApiParameter, extend_schema
from rest_framework.authentication import SessionAuthentication
from rest_framework.exceptions import AuthenticationFailed, Throttled, ValidationError
from rest_framework.generics import GenericAPIView
from rest_framework.parsers import JSONParser
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response

from . import services
from .authentication import AccountAuthentication, set_login_cookie
from .models import Account, AccountEvent, LoginCredential
from .serializers import (
    ChallengeResponseSerializer,
    ConfirmationSerializer,
    CsrfSerializer,
    EmailRequestSerializer,
    LoginResponseSerializer,
    MessageSerializer,
    PasswordLoginSerializer,
    PasswordSetupSerializer,
    ProfileSerializer,
    ProfileUpdateSerializer,
    PublicProfileSerializer,
    RedeemSerializer,
    RegistrationSerializer,
)


class AccountAPIView(GenericAPIView):
    authentication_classes = [AccountAuthentication]
    permission_classes = [IsAuthenticated]
    parser_classes = [JSONParser]

    def finalize_response(self, request, response, *args, **kwargs):
        response = super().finalize_response(request, response, *args, **kwargs)
        response["Cache-Control"] = "no-store"
        response["Referrer-Policy"] = "no-referrer"
        credential = getattr(request, "auth", None)
        if (
            isinstance(credential, LoginCredential)
            and credential.kind == "web"
            and response.status_code < 400
            and not getattr(self, "clear_cookie", False)
        ):
            set_login_cookie(response, request.COOKIES[settings.ACCOUNT_COOKIE_NAME])
        return response

    def validated(self, request, **kwargs):
        serializer = self.get_serializer(data=request.data, **kwargs)
        serializer.is_valid(raise_exception=True)
        return serializer.validated_data

    def locked_account(self, request):
        account = (
            Account.objects.select_for_update()
            .select_related("user")
            .get(pk=request.auth.account_id)
        )
        if (
            not account.can_authenticate
            or not LoginCredential.objects.filter(pk=request.auth.pk, revoked_at=None).exists()
        ):
            raise AuthenticationFailed("Sign-in required.")
        return account


@extend_schema(
    parameters=[
        OpenApiParameter(
            "X-Client-Type",
            str,
            OpenApiParameter.HEADER,
            description="Native/API testing: mobile. Browsers use CSRF instead.",
        ),
        OpenApiParameter(
            "X-CSRFToken",
            str,
            OpenApiParameter.HEADER,
            description="Browser POSTs: token obtained from GET /accounts/csrf/.",
        ),
    ]
)
class PublicAuthView(AccountAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]

    def initial(self, request, *args, **kwargs):
        super().initial(request, *args, **kwargs)
        # Login itself requires CSRF protection. Native clients never receive browser cookies.
        mobile = request.headers.get("X-Client-Type") == "mobile"
        if request.method == "POST" and not isinstance(request.data, dict):
            raise ValidationError("Expected a JSON object.")
        if mobile:
            if request.headers.get("Origin") or request.COOKIES.get(settings.ACCOUNT_COOKIE_NAME):
                raise ValidationError(
                    "Mobile authentication cannot use a browser origin or cookie."
                )
            if request.method == "POST" and request.data.get("client", "mobile") != "mobile":
                raise ValidationError("Mobile requests must select the mobile client.")
        else:
            SessionAuthentication().enforce_csrf(request)
        if request.method == "POST" and not services.rate_allowed(
            "auth-ip", request.META.get("REMOTE_ADDR", "unknown"), settings.ACCOUNT_AUTH_IP_LIMIT
        ):
            raise Throttled(detail="Too many authentication attempts. Try again later.")

    def client_data(self, request, data):
        if request.headers.get("X-Client-Type") == "mobile":
            data["client"] = "mobile"
        elif data.get("client") == "mobile":
            raise ValidationError("Mobile login requires X-Client-Type: mobile.")
        return data


def login_response(request, account, raw, kind):
    payload = {"account": ProfileSerializer(account).data}
    if kind == "mobile":
        payload["token"] = raw
    else:
        rotate_token(request)
        payload["csrf_token"] = get_token(request)
    response = Response(payload)
    if kind == "web":
        set_login_cookie(response, raw)
    return response


class CsrfView(PublicAuthView):
    serializer_class = CsrfSerializer

    @extend_schema(responses=CsrfSerializer)
    def get(self, request):
        return Response({"csrf_token": get_token(request)})


class EmailLinkView(PublicAuthView):
    serializer_class = MessageSerializer

    def get(self, request):
        # Frontend clients consume the URL fragment and explicitly POST to redeem.
        # A mail scanner or GET request must never consume a login credential.
        return Response(
            {
                "detail": (
                    "Email link received. The client must read challenge_id, purpose, and token "
                    "from the URL fragment and POST them to /api/v1/accounts/email/redeem/. "
                    "Use the configured web confirmation screen or enter the emailed code "
                    "on the website. This API GET never redeems a credential."
                )
            }
        )


class RegistrationView(PublicAuthView):
    serializer_class = RegistrationSerializer

    @extend_schema(responses={202: ChallengeResponseSerializer})
    def post(self, request):
        data = self.validated(request)
        if not settings.ACCOUNT_EMAIL_ENABLED:
            return Response({"detail": "Email sign-in is not configured."}, status=503)
        challenge_id = services.request_email(data["email"], registration=data)
        return Response(
            {"detail": "If eligible, an email has been sent.", "challenge_id": challenge_id},
            status=202,
        )


class EmailRequestView(PublicAuthView):
    serializer_class = EmailRequestSerializer

    @extend_schema(responses={202: ChallengeResponseSerializer})
    def post(self, request):
        data = self.validated(request)
        if not settings.ACCOUNT_EMAIL_ENABLED:
            return Response({"detail": "Email sign-in is not configured."}, status=503)
        challenge_id = services.request_email(data["email"])
        return Response(
            {"detail": "If eligible, an email has been sent.", "challenge_id": challenge_id},
            status=202,
        )


class RedeemView(PublicAuthView):
    serializer_class = RedeemSerializer

    @extend_schema(
        responses={200: LoginResponseSerializer, 400: MessageSerializer, 409: MessageSerializer}
    )
    def post(self, request):
        data = self.client_data(request, self.validated(request))
        account, raw, error = services.redeem(data)
        if error:
            return Response(
                {"detail": error}, status=409 if error.startswith("reactivation") else 400
            )
        return login_response(request, account, raw, data["client"])


class PasswordLoginView(PublicAuthView):
    serializer_class = PasswordLoginSerializer

    @extend_schema(responses={200: LoginResponseSerializer, 401: MessageSerializer})
    def post(self, request):
        data = self.client_data(request, self.validated(request))
        if not services.rate_allowed("password", data["email"], settings.ACCOUNT_PASSWORD_LIMIT):
            return Response({"detail": "Unable to sign in."}, status=401)
        account, raw = services.password_login(data)
        if not account:
            return Response({"detail": "Unable to sign in."}, status=401)
        return login_response(request, account, raw, data["client"])


class MeView(AccountAPIView):
    serializer_class = ProfileUpdateSerializer

    @extend_schema(responses=ProfileSerializer)
    def get(self, request):
        return Response(ProfileSerializer(request.auth.account).data)

    @extend_schema(responses=ProfileSerializer)
    @transaction.atomic
    def patch(self, request):
        data = self.validated(request, partial=True)
        account = self.locked_account(request)
        for field, value in data.items():
            setattr(account, field, value)
        account.save()
        return Response(ProfileSerializer(account).data)


class PasswordSetupView(AccountAPIView):
    serializer_class = PasswordSetupSerializer

    @extend_schema(responses=MessageSerializer)
    @transaction.atomic
    def post(self, request):
        data = self.validated(request)
        account = self.locked_account(request)
        if account.user.has_usable_password() and not account.user.check_password(
            data.get("current_password", "")
        ):
            raise ValidationError(
                "The current password is required to change an existing password."
            )
        try:
            validate_password(
                data["password"],
                account.user,
                password_validators=get_password_validators(settings.ACCOUNT_PASSWORD_VALIDATORS),
            )
        except DjangoValidationError as exc:
            raise ValidationError({"password": exc.messages}) from None
        account.user.set_password(data["password"])
        account.user.save(update_fields=["password"])
        AccountEvent.objects.create(account=account, actor=account.user, action="password_set")
        return Response({"detail": "Password saved."})


class LogoutView(AccountAPIView):
    serializer_class = MessageSerializer

    @extend_schema(request=None, responses=MessageSerializer)
    @transaction.atomic
    def post(self, request):
        self.locked_account(request)
        LoginCredential.objects.filter(pk=request.auth.pk).update(revoked_at=timezone.now())
        self.clear_cookie = True
        response = Response({"detail": "Signed out on this device."})
        response.delete_cookie(settings.ACCOUNT_COOKIE_NAME, path="/api/v1/", samesite="Lax")
        return response


class DeactivateView(AccountAPIView):
    serializer_class = ConfirmationSerializer

    @extend_schema(responses=MessageSerializer)
    @transaction.atomic
    def post(self, request):
        self.validated(request)
        account = self.locked_account(request)
        if account.user.is_staff:
            raise ValidationError("Staff accounts must be managed by another administrator.")
        services.set_state(account, Account.State.DEACTIVATED, account.user, "self_deactivated")
        self.clear_cookie = True
        response = Response({"detail": "Account deactivated."})
        response.delete_cookie(settings.ACCOUNT_COOKIE_NAME, path="/api/v1/", samesite="Lax")
        return response


class PublicProfileView(AccountAPIView):
    authentication_classes = []
    permission_classes = [AllowAny]
    serializer_class = PublicProfileSerializer

    def get(self, request, account_id):
        account = get_object_or_404(
            Account,
            pk=account_id,
            state=Account.State.ACTIVE,
            email_verified=True,
            user__is_active=True,
        )
        return Response(PublicProfileSerializer(account).data)
