"""Local-only HTTP test through Next.js. Never print credentials or email contents."""

import json
import re
import secrets
import uuid
from email import policy
from email.parser import BytesParser
from http.cookiejar import CookieJar
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import parse_qs, urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener

from django.conf import settings
from django.db import transaction

from accounts.models import Account, AccountEvent, EmailChallenge, LoginCredential, RateBucket
from accounts.services import keyed_digest


@transaction.atomic
def cleanup_account(account_id, email):
    account = Account.objects.select_for_update().filter(pk=account_id, email=email).first()
    if account:
        user = account.user
        # PROTECT deliberately prevents ordinary account deletion. This helper is
        # only for the uniquely identified smoke fixture, never customer accounts.
        if not re.fullmatch(r"web-smoke-[0-9a-f]{32}@example\.test", email):
            raise RuntimeError("Refusing to remove anything other than a smoke fixture")
        LoginCredential.objects.filter(account=account).delete()
        EmailChallenge.objects.filter(account=account).delete()
        AccountEvent.objects.filter(account=account).delete()
        account.delete()
        user.delete()


def run(origin="http://127.0.0.1:3000"):
    target = urlsplit(origin)
    if (
        not settings.DEBUG
        or target.scheme != "http"
        or target.hostname not in {"localhost", "127.0.0.1"}
        or target.path
        or target.query
        or target.fragment
        or target.username
    ):
        raise RuntimeError("Only a local development origin is permitted.")
    email = f"web-smoke-{uuid.uuid4().hex}@example.test"
    password = secrets.token_urlsafe(24)
    mailbox = Path(settings.EMAIL_FILE_PATH)
    old_files = set(mailbox.glob("*.log"))
    owned_files = set()
    account_id = None
    jar = CookieJar()
    browser = build_opener(HTTPCookieProcessor(jar))

    def call(path, data=None, expected=200, csrf=True, request_origin=origin):
        headers = {"Origin": request_origin}
        if data is not None:
            headers["Content-Type"] = "application/json"
            if csrf:
                headers["X-CSRFToken"] = call("csrf")["csrf_token"]
        request = Request(
            f"{origin}/api/v1/accounts/{path}",
            data=json.dumps(data).encode() if data is not None else None,
            headers=headers,
        )
        try:
            response = browser.open(request, timeout=20)
        except HTTPError as error:
            response = error
        with response:
            if response.status != expected:
                raise AssertionError(f"{path}: expected HTTP {expected}, got {response.status}")
            if response.headers.get("Cache-Control") != "no-store":
                raise AssertionError("Account response must not be cached")
            return json.loads(response.read())

    def proof(challenge_id):
        for path in set(mailbox.glob("*.log")) - old_files:
            message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
            if message["To"] != email:
                continue
            owned_files.add(path)
            part = message.get_body(preferencelist=("plain",))
            body = part.get_content()
            link = re.search(r"https?://\S+#\S+", body)
            if not link:
                continue
            parsed = urlsplit(link.group())
            params = {key: value[0] for key, value in parse_qs(parsed.fragment).items()}
            if params.get("challenge_id") != challenge_id:
                continue
            if parsed.path != "/sign-in/email":
                raise AssertionError("Email link must point to the new confirmation UI")
            code = re.search(r"(?m)^([0-9]{6})$", body) or re.search(r"code is: ([0-9]{6})", body)
            return params, code.group(1)
        raise AssertionError("Probe email not found; check email delivery/rate limits locally")

    try:
        data = {"name": "Web smoke test", "email": email}
        call("register", data, expected=403, csrf=False)
        call("register", data, expected=403, request_origin="https://evil.example")
        challenge = call("register", data, expected=202)["challenge_id"]
        account = Account.objects.get(email=email)
        account_id = account.pk
        assert not account.email_verified and not account.phone_number
        link, code = proof(challenge)
        result = call(
            "email/redeem",
            {
                "challenge_id": challenge,
                "code": code,
                "client": "web",
            },
        )
        assert "token" not in result
        assert result["account"]["email_verified"]
        assert result["account"]["rental_eligibility"]["reasons"] == ["phone_required"]
        session = next(cookie for cookie in jar if cookie.name == settings.ACCOUNT_COOKIE_NAME)
        assert session.has_nonstandard_attr("HttpOnly")
        assert session.path == "/api/v1/" and session.expires
        assert session.get_nonstandard_attr("SameSite") == "Lax"
        assert call("me")["id"] == str(account_id)
        call("email/redeem", {**link, "client": "web"}, expected=400)
        print(
            "PASS: registration, optional phone, code verification, HttpOnly cookie and single use"
        )

        call("me/password", {"password": password}, expected=403, csrf=False)
        call("me/password", {"password": "123"}, expected=400)
        call("me/password", {"password": password})
        assert call("me")["has_password"]
        call("logout", {})
        call("me", expected=401)
        call("login", {"email": email, "password": "wrong", "client": "web"}, expected=401)
        call("login", {"email": email, "password": password, "client": "web"})
        assert call("me")["id"] == str(account_id)
        call("logout", {})
        print("PASS: password validation/setup, password sign-in, CSRF enforcement and logout")

        challenge = call("email/request", {"email": email}, expected=202)["challenge_id"]
        link, code = proof(challenge)
        with browser.open(origin + "/sign-in/email", timeout=20) as response:
            assert response.status == 200  # Visiting the page must not redeem proof.
        call("email/redeem", {**link, "client": "web"})
        assert call("me")["id"] == str(account_id)
        call(
            "email/redeem", {"challenge_id": challenge, "code": code, "client": "web"}, expected=400
        )
        call("logout", {})
        print("PASS: email link sign-in and shared single-use code/link")
    finally:
        # Delete only this run's unique account and its own private email files.
        if account_id is not None:
            cleanup_account(account_id, email)
        for scope in ("email-send", "email-lock", "password"):
            RateBucket.objects.filter(key=keyed_digest(f"{scope}:{email}")).delete()
        for path in set(mailbox.glob("*.log")) - old_files:
            message = BytesParser(policy=policy.default).parsebytes(path.read_bytes())
            if message["To"] == email:
                owned_files.add(path)
        for path in owned_files:
            path.unlink()
        print(
            "Cleaned only this run's test account and private test emails; existing data preserved."
        )
