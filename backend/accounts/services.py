import hashlib
import logging
import secrets
import uuid
from datetime import timedelta
from urllib.parse import urlencode

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.core.mail import send_mail
from django.db import transaction
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django.utils.html import format_html

from .models import Account, AccountEvent, EmailChallenge, LoginCredential, RateBucket

logger = logging.getLogger(__name__)
DUMMY_PASSWORD = make_password(secrets.token_urlsafe(32))


def token_digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def keyed_digest(value):
    return salted_hmac("accounts", value, algorithm="sha256").hexdigest()


@transaction.atomic
def rate_allowed(scope, identifier, maximum, seconds=3600):
    key = keyed_digest(f"{scope}:{identifier}")
    window = int(timezone.now().timestamp()) // seconds
    RateBucket.objects.get_or_create(key=key, defaults={"window": window})
    bucket = RateBucket.objects.select_for_update().get(key=key)
    if bucket.window != window:
        bucket.window, bucket.count = window, 0
    bucket.count += 1
    bucket.save(update_fields=["window", "count"])
    return bucket.count <= maximum


def issue_credential(account, kind):
    # Caller holds the account row lock, including during revocation-sensitive sign-in.
    raw = secrets.token_urlsafe(32)
    LoginCredential.objects.create(account=account, kind=kind, digest=token_digest(raw))
    return raw


def revoke_account(account):
    now = timezone.now()
    LoginCredential.objects.filter(account=account, revoked_at=None).update(revoked_at=now)
    EmailChallenge.objects.filter(account=account, consumed_at=None).update(consumed_at=now)


def set_state(account, state, actor, action):
    # All callers must acquire the account lock first.
    account.state = state
    account.save(update_fields=["state", "updated_at"])
    account.user.is_active = state == Account.State.ACTIVE
    account.user.save(update_fields=["is_active"])
    revoke_account(account)
    AccountEvent.objects.create(account=account, actor=actor, action=action)


def request_email(email, registration=None):
    challenge_id = uuid.uuid4()
    # Per-address suppression always has the same external response as successful delivery.
    if not rate_allowed("email-send", email, settings.ACCOUNT_EMAIL_SEND_LIMIT):
        return challenge_id
    User = get_user_model()
    with transaction.atomic():
        # Serialize new registrations for the same email across processes/replicas.
        key = keyed_digest(f"email-lock:{email}")
        RateBucket.objects.get_or_create(key=key, defaults={"window": 0})
        RateBucket.objects.select_for_update().get(key=key)
        account = Account.objects.select_for_update().filter(email__iexact=email).first()
        if account is None and registration:
            # Never claim an existing legacy Django user through customer registration.
            if User.objects.filter(email__iexact=email).exists():
                return challenge_id
            user = User.objects.create_user(username=uuid.uuid4().hex, email=email, password=None)
            account = Account.objects.create(
                user=user,
                email=email,
                name=registration["name"],
                phone_number=registration.get("phone_number", ""),
                whatsapp_number=registration.get("whatsapp_number", ""),
            )
        if account is None or account.state == Account.State.SUSPENDED:
            return challenge_id
        if not account.user.is_active and account.state != Account.State.DEACTIVATED:
            return challenge_id
        if account.state == Account.State.DEACTIVATED:
            purpose = EmailChallenge.Purpose.REACTIVATE
        elif not account.email_verified:
            purpose = EmailChallenge.Purpose.VERIFY
        else:
            purpose = EmailChallenge.Purpose.LOGIN
        code = f"{secrets.randbelow(1_000_000):06d}"
        token = secrets.token_urlsafe(32)
        EmailChallenge.objects.create(
            id=challenge_id,
            account=account,
            purpose=purpose,
            code_digest=keyed_digest(f"{challenge_id}:{code}"),
            link_digest=token_digest(token),
            expires_at=timezone.now() + timedelta(seconds=settings.ACCOUNT_CHALLENGE_TTL),
        )
        fragment = urlencode({"challenge_id": challenge_id, "purpose": purpose, "token": token})
        link = f"{settings.ACCOUNT_EMAIL_LINK_URL}#{fragment}"
        subject = "Your Car Sharing sign-in code"
        html_body = None
        body = (
            f"Your Car Sharing code is: {code}\n\n"
            f"Purpose: {purpose}\nRequest: {challenge_id}\n"
            f"This code expires in {settings.ACCOUNT_CHALLENGE_TTL // 60} minutes.\n"
            "Enter it on the device where you want to sign in.\n\n"
            f"Alternatively, open this link and confirm:\n{link}\n\n"
            "The code and link are alternatives; using either invalidates both.\n"
            "If you did not request this email, ignore it.\n"
        )
        if purpose == EmailChallenge.Purpose.VERIFY:
            subject = "Confirm your email address"
            minutes = settings.ACCOUNT_CHALLENGE_TTL // 60
            instruction = (
                "Or enter the code below on the signup screen "
                "where you entered your name and email."
            )
            body = (
                "Welcome to Car Sharing!\n\n"
                f"Confirm your email address:\n{link}\n\n"
                f"{instruction}\n\n{code}\n\n"
                f"This link and code expire in {minutes} minutes.\n\n"
                "If you didn't request this, you can ignore this email.\n"
            )
            html_body = format_html(
                "<p>Welcome to Car Sharing!</p>"
                '<p><a href="{}">Confirm your email address</a></p>'
                "<p>{}</p><p><strong>{}</strong></p>"
                "<p>This link and code expire in {} minutes.</p>"
                "<p>If you didn't request this, you can ignore this email.</p>",
                link,
                instruction,
                code,
                minutes,
            )
        transaction.on_commit(lambda: deliver_email(email, body, subject, html_body))
    return challenge_id


def deliver_email(email, body, subject, html_body=None):
    try:
        send_mail(subject, body, settings.DEFAULT_FROM_EMAIL, [email], html_message=html_body)
    except Exception:
        # No recipient, message content, token, SMTP credentials, or exception text in logs.
        logger.error("Account email delivery failed; check email service configuration")


def redeem(data):
    account_id = (
        EmailChallenge.objects.filter(pk=data["challenge_id"])
        .values_list("account_id", flat=True)
        .first()
    )
    if not account_id:
        return None, None, "invalid_challenge"
    with transaction.atomic():
        account = Account.objects.select_for_update().select_related("user").get(pk=account_id)
        challenge = EmailChallenge.objects.select_for_update().get(pk=data["challenge_id"])
        if (
            challenge.consumed_at
            or challenge.expires_at <= timezone.now()
            or challenge.attempts >= settings.ACCOUNT_CHALLENGE_ATTEMPTS
        ):
            return None, None, "invalid_challenge"
        challenge.attempts += 1
        challenge.save(update_fields=["attempts"])
        expected = challenge.code_digest if "code" in data else challenge.link_digest
        actual = (
            keyed_digest(f"{challenge.pk}:{data['code']}")
            if "code" in data
            else token_digest(data["token"])
        )
        if not constant_time_compare(expected, actual) or (
            "purpose" in data and data["purpose"] != challenge.purpose
        ):
            return None, None, "invalid_challenge"
        if account.state == Account.State.SUSPENDED:
            return None, None, "invalid_challenge"
        if challenge.purpose == EmailChallenge.Purpose.REACTIVATE:
            if account.state != Account.State.DEACTIVATED:
                return None, None, "invalid_challenge"
            if not data.get("confirm_reactivation"):
                return None, None, "reactivation_confirmation_required"
            set_state(account, Account.State.ACTIVE, account.user, "self_reactivated")
        elif account.state != Account.State.ACTIVE or not account.user.is_active:
            return None, None, "invalid_challenge"
        if challenge.purpose == EmailChallenge.Purpose.LOGIN and not account.email_verified:
            return None, None, "invalid_challenge"
        account.email_verified = True
        account.save(update_fields=["email_verified", "updated_at"])
        challenge.consumed_at = timezone.now()
        challenge.save(update_fields=["consumed_at"])
        raw = issue_credential(account, data["client"])
        return account, raw, None


def password_login(data):
    with transaction.atomic():
        account = (
            Account.objects.select_for_update()
            .select_related("user")
            .filter(email__iexact=data["email"])
            .first()
        )
        encoded = (
            account.user.password
            if account and account.user.has_usable_password()
            else DUMMY_PASSWORD
        )
        valid = check_password(data["password"], encoded)
        if not account or not valid or not account.can_authenticate:
            return None, None
        return account, issue_credential(account, data["client"])
