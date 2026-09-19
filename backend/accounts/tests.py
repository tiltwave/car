import re
import tempfile
import uuid
from datetime import timedelta
from pathlib import Path
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from django.conf import settings
from django.contrib import admin
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core import mail
from django.db import IntegrityError, transaction
from django.test import RequestFactory, TestCase, override_settings
from django.utils import timezone
from rest_framework.test import APIClient

from .admin import AccountAdmin
from .models import Account, AccountEvent, EmailChallenge, LoginCredential
from .services import issue_credential, rate_allowed, token_digest

ROOT = "/api/v1/accounts/"
PASSWORD = "A-long-distinct-passphrase-9284!"


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    ACCOUNT_EMAIL_ENABLED=True,
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class AccountTests(TestCase):
    def setUp(self):
        self.api = APIClient()
        self.api.credentials(HTTP_X_CLIENT_TYPE="mobile")

    def post(self, path, data=None, client=None):
        with self.captureOnCommitCallbacks(execute=True):
            return (client or self.api).post(ROOT + path, data or {}, format="json")

    def signup(self, email="person@example.com", **extra):
        response = self.post("register/", {"name": "Test Person", "email": email, **extra})
        self.assertEqual(response.status_code, 202, response.data)
        return response

    def emailed_data(self, client="mobile"):
        body = mail.outbox[-1].body
        link = re.search(r"https?://\S+#\S+", body).group()
        params = {key: values[0] for key, values in parse_qs(urlsplit(link).fragment).items()}
        code = re.search(r"(?m)^([0-9]{6})$", body) or re.search(r"code is: ([0-9]{6})", body)
        params["code"] = code.group(1)
        params["client"] = client
        return params

    def redeem_email(self, use_link=False, client=None, **extra):
        data = self.emailed_data("web" if client else "mobile")
        data.pop("code" if use_link else "token")
        return self.post("email/redeem/", {**data, **extra}, client=client)

    def signin(self, email="person@example.com"):
        self.signup(email)
        response = self.redeem_email()
        self.assertEqual(response.status_code, 200, response.data)
        self.api.credentials(
            HTTP_AUTHORIZATION=f"Bearer {response.data['token']}", HTTP_X_CLIENT_TYPE="mobile"
        )
        return Account.objects.get(email=email), response.data["token"]

    def test_registration_creates_unverified_account_without_password_or_role(self):
        self.signup("Person@Example.com")
        account = Account.objects.get(email="person@example.com")
        self.assertFalse(account.email_verified)
        self.assertFalse(account.user.has_usable_password())
        self.assertEqual(account.phone_number, "")
        self.assertFalse(account.user.is_staff)
        self.assertFalse(account.rental_eligibility["eligible"])
        self.assertNotIn("role", [field.name for field in Account._meta.fields])

    def test_confirmation_email_has_simple_copy_and_html_link(self):
        self.signup()
        message = mail.outbox[-1]
        self.assertEqual(message.subject, "Confirm your email address")
        self.assertIn("Welcome to Car Sharing!", message.body)
        self.assertIn("signup screen where you entered your name and email", message.body)
        self.assertIn("This link and code expire in 30 minutes.", message.body)
        self.assertNotIn("Purpose:", message.body)
        self.assertNotIn("Request:", message.body)
        self.assertNotIn("invalidates both", message.body)
        self.assertEqual(len(message.alternatives), 1)
        html, mimetype = message.alternatives[0]
        self.assertEqual(mimetype, "text/html")
        self.assertIn(">Confirm your email address</a>", html)
        self.assertIn(f"<strong>{self.emailed_data()['code']}</strong>", html)

    def test_code_entry_can_resolve_purpose_without_disclosing_it_before_proof(self):
        for purpose in ("verify", "login", "reactivate"):
            with self.subTest(purpose=purpose):
                email = f"resolve-{purpose}@example.com"
                self.signup(email)
                account = Account.objects.get(email=email)
                if purpose != "verify":
                    self.assertEqual(self.redeem_email().status_code, 200)
                    if purpose == "reactivate":
                        from .services import set_state

                        with transaction.atomic():
                            locked = Account.objects.select_for_update().get(pk=account.pk)
                            set_state(locked, Account.State.DEACTIVATED, account.user, "test")
                    self.post("email/request/", {"email": email})
                data = self.emailed_data()
                data.pop("purpose")
                data.pop("token")
                wrong = {**data, "code": "000000" if data["code"] != "000000" else "000001"}
                self.assertEqual(self.post("email/redeem/", wrong).status_code, 400)
                if purpose == "reactivate":
                    self.assertEqual(self.post("email/redeem/", data).status_code, 409)
                    account.refresh_from_db()
                    self.assertEqual(account.state, Account.State.DEACTIVATED)
                    data["confirm_reactivation"] = True
                response = self.post("email/redeem/", data)
                self.assertEqual(response.status_code, 200, response.data)
                self.assertTrue(response.data["account"]["email_verified"])
                self.assertEqual(self.post("email/redeem/", data).status_code, 400)

    @override_settings(CSRF_TRUSTED_ORIGINS=["http://127.0.0.1:3000"])
    def test_web_origin_requires_csrf_and_rejects_other_origins(self):
        browser = APIClient(enforce_csrf_checks=True)
        token = browser.get(ROOT + "csrf/").data["csrf_token"]
        browser.credentials(HTTP_ORIGIN="http://127.0.0.1:3000")
        data = {"email": "origin@example.com", "name": "Origin Test"}
        self.assertEqual(self.post("register/", data, client=browser).status_code, 403)
        browser.credentials(HTTP_ORIGIN="https://evil.example", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(self.post("register/", data, client=browser).status_code, 403)
        browser.credentials(HTTP_ORIGIN="http://127.0.0.1:3000", HTTP_X_CSRFTOKEN=token)
        self.assertEqual(self.post("register/", data, client=browser).status_code, 202)

    def test_new_challenges_expire_at_thirty_minutes_for_code_and_link(self):
        for use_link in (False, True):
            for elapsed, expected in ((1799, 200), (1800, 400)):
                with self.subTest(use_link=use_link, elapsed=elapsed):
                    issued = timezone.now()
                    with patch("accounts.services.timezone.now", return_value=issued):
                        self.signup(f"expiry-{use_link}-{elapsed}@example.com")
                    challenge = EmailChallenge.objects.get(pk=self.emailed_data()["challenge_id"])
                    self.assertEqual(challenge.expires_at, issued + timedelta(minutes=30))
                    with patch(
                        "accounts.services.timezone.now",
                        return_value=issued + timedelta(seconds=elapsed),
                    ):
                        self.assertEqual(self.redeem_email(use_link=use_link).status_code, expected)

    def test_required_fields_and_forbidden_registration_fields(self):
        for data in (
            {"name": "Name"},
            {"email": "a@example.com"},
            {"name": "N", "email": "x@example.com", "is_staff": True},
        ):
            self.assertEqual(self.post("register/", data).status_code, 400)
        self.assertEqual(Account.objects.count(), 0)

    def test_repeated_signup_never_overwrites_existing_profile(self):
        self.signup()
        self.signup(name="Attacker", phone_number="+12025550123")
        self.assertEqual(Account.objects.count(), 1)
        account = Account.objects.get()
        self.assertEqual(account.name, "Test Person")
        self.assertEqual(account.phone_number, "")
        self.assertEqual(self.redeem_email().status_code, 200)

    def test_case_insensitive_database_uniqueness(self):
        self.signup()
        other = get_user_model().objects.create_user(username="other")
        with self.assertRaises(IntegrityError), transaction.atomic():
            Account.objects.create(user=other, name="Other", email="PERSON@EXAMPLE.COM")

    def test_legacy_django_user_not_claimed_or_overwritten(self):
        user = get_user_model().objects.create_user(
            username="legacy", email="person@example.com", password=PASSWORD
        )
        self.signup()
        self.assertFalse(Account.objects.exists())
        user.refresh_from_db()
        self.assertTrue(user.check_password(PASSWORD))

    def test_code_verifies_and_signs_in_then_cannot_be_replayed_as_link(self):
        self.signup()
        data = self.emailed_data()
        response = self.redeem_email()
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.data["account"]["email_verified"])
        self.assertFalse(response.data["account"]["has_password"])
        data.pop("code")
        self.assertEqual(self.post("email/redeem/", data).status_code, 400)
        self.assertEqual(LoginCredential.objects.count(), 1)

    def test_link_token_login_and_cross_device_code_share_same_account(self):
        account, _ = self.signin()
        self.post("email/request/", {"email": account.email})
        challenge = self.emailed_data()
        response = self.redeem_email(use_link=True)
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["account"]["id"], str(account.pk))
        challenge.pop("token")
        self.assertEqual(self.post("email/redeem/", challenge).status_code, 400)

    def test_no_server_idle_or_age_expiry_and_logout_revokes_only_this_device(self):
        account, token = self.signin()
        other = issue_credential(account, "mobile")
        LoginCredential.objects.update(created_at=timezone.now() - timedelta(days=2000))
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 200)
        self.assertEqual(self.post("logout/").status_code, 200)
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 401)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {other}")
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 200)
        self.assertTrue(LoginCredential.objects.get(digest=token_digest(token)).revoked_at)

    def test_credentials_are_hashed_and_private_responses_not_cached(self):
        _, token = self.signin()
        self.assertFalse(LoginCredential.objects.filter(digest=token).exists())
        response = self.api.get(ROOT + "me/")
        self.assertEqual(response["Cache-Control"], "no-store")
        self.assertNotIn("password", response.data)
        self.assertNotIn("token", response.data)

    def test_wrong_expired_and_wrong_purpose_challenges(self):
        self.signup()
        data = self.emailed_data()
        data.pop("token")
        self.assertEqual(self.post("email/redeem/", {**data, "purpose": "login"}).status_code, 400)
        bad = "999999" if data["code"] != "999999" else "000000"
        self.assertEqual(self.post("email/redeem/", {**data, "code": bad}).status_code, 400)
        EmailChallenge.objects.update(expires_at=timezone.now() - timedelta(seconds=1))
        self.assertEqual(self.post("email/redeem/", data).status_code, 400)
        self.assertFalse(LoginCredential.objects.exists())

    def test_challenge_attempt_limit_is_persistent(self):
        self.signup()
        data = self.emailed_data()
        data.pop("token")
        bad = "999999" if data["code"] != "999999" else "000000"
        for _ in range(5):
            self.assertEqual(self.post("email/redeem/", {**data, "code": bad}).status_code, 400)
        self.assertEqual(self.post("email/redeem/", data).status_code, 400)
        self.assertEqual(EmailChallenge.objects.get().attempts, 5)

    def test_request_resend_limit_does_not_disclose_account(self):
        self.signup()
        for _ in range(7):
            existing = self.post("email/request/", {"email": "person@example.com"})
            missing = self.post("email/request/", {"email": "missing@example.com"})
            self.assertEqual(existing.status_code, missing.status_code)
            self.assertEqual(existing.data["detail"], missing.data["detail"])
            self.assertEqual(set(existing.data), set(missing.data))
        self.assertEqual(len(mail.outbox), 5)

    @override_settings(ACCOUNT_AUTH_IP_LIMIT=2)
    def test_global_ip_limit(self):
        self.post("email/request/", {"email": "a@example.com"})
        self.post("email/request/", {"email": "b@example.com"})
        self.assertEqual(self.post("email/request/", {"email": "c@example.com"}).status_code, 429)

    def test_rate_window_resets(self):
        now = timezone.now()
        with patch("accounts.services.timezone.now", return_value=now):
            self.assertTrue(rate_allowed("test", "key", 1))
            self.assertFalse(rate_allowed("test", "key", 1))
        with patch("accounts.services.timezone.now", return_value=now + timedelta(hours=2)):
            self.assertTrue(rate_allowed("test", "key", 1))

    def test_optional_password_setup_and_login(self):
        account, _ = self.signin()
        self.assertEqual(self.post("me/password/", {"password": PASSWORD}).status_code, 200)
        account.user.refresh_from_db()
        self.assertTrue(account.user.check_password(PASSWORD))
        self.assertEqual(
            self.post(
                "login/", {"email": account.email, "password": PASSWORD, "client": "mobile"}
            ).status_code,
            200,
        )
        self.assertEqual(self.post("me/password/", {"password": PASSWORD + "new"}).status_code, 400)
        self.assertEqual(
            self.post(
                "me/password/", {"password": PASSWORD + "new", "current_password": PASSWORD}
            ).status_code,
            200,
        )

    def test_weak_password_rejected(self):
        self.signin()
        self.assertEqual(self.post("me/password/", {"password": "123"}).status_code, 400)

    def test_customer_password_minimum_is_four_and_four_character_login_works(self):
        account, _ = self.signin()
        response = self.post("me/password/", {"password": "v#Q"})
        self.assertEqual(response.status_code, 400)
        self.assertIn("at least 4 characters", str(response.data))
        self.assertEqual(self.post("me/password/", {"password": "v#Q7"}).status_code, 200)
        response = self.post(
            "login/",
            {
                "email": account.email,
                "password": "v#Q7",
                "client": "mobile",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["account"]["id"], str(account.pk))

    def test_four_character_policy_keeps_other_checks_and_staff_minimum(self):
        from django.contrib.auth.password_validation import validate_password
        from django.core.exceptions import ValidationError

        account, _ = self.signin()
        for password in ("test", "9274", account.email):
            with self.subTest(password=password):
                self.assertEqual(self.post("me/password/", {"password": password}).status_code, 400)
        with self.assertRaises(ValidationError) as raised:
            validate_password("v#Q7", account.user)
        self.assertIn("at least 8 characters", str(raised.exception))

    def test_password_errors_do_not_disclose_missing_or_unverified_accounts(self):
        self.signup()
        account = Account.objects.get()
        account.user.set_password(PASSWORD)
        account.user.save()
        existing = self.post(
            "login/", {"email": account.email, "password": PASSWORD, "client": "mobile"}
        )
        missing = self.post(
            "login/", {"email": "none@example.com", "password": PASSWORD, "client": "mobile"}
        )
        self.assertEqual(existing.status_code, 401)
        self.assertEqual(existing.data, missing.data)

    @override_settings(ACCOUNT_PASSWORD_LIMIT=1)
    def test_password_attempt_limit(self):
        account, _ = self.signin()
        self.post("me/password/", {"password": PASSWORD})
        self.post("login/", {"email": account.email, "password": "wrong", "client": "mobile"})
        self.assertEqual(
            self.post(
                "login/", {"email": account.email, "password": PASSWORD, "client": "mobile"}
            ).status_code,
            401,
        )

    def test_phone_optional_until_renting_and_whatsapp_editable(self):
        account, _ = self.signin()
        self.assertEqual(account.rental_eligibility["reasons"], ["phone_required"])
        response = self.api.patch(ROOT + "me/", {"phone_number": "+251 912 345 678"}, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["phone_number"], "+251 912 345 678")
        self.assertEqual(response.data["whatsapp_number"], "")
        self.assertTrue(response.data["rental_eligibility"]["eligible"])
        response = self.api.patch(
            ROOT + "me/",
            {"phone_number": "+1 202 555 0123", "whatsapp_number": "+44 20 7946 0018"},
            format="json",
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["whatsapp_number"], "+44 20 7946 0018")
        response = self.api.patch(ROOT + "me/", {"whatsapp_number": ""}, format="json")
        self.assertEqual(response.status_code, 200)

    def test_bad_phones_and_unsupported_profile_changes_rejected(self):
        self.signin()
        for value in ("1", "+1", "abc", "---", "number 1", "1" * 65):
            self.assertEqual(
                self.api.patch(ROOT + "me/", {"phone_number": value}, format="json").status_code,
                400,
            )
        for field, value in (
            ("email", "other@example.com"),
            ("state", "active"),
            ("email_verified", True),
            ("is_staff", True),
            ("user", 1),
        ):
            self.assertEqual(
                self.api.patch(ROOT + "me/", {field: value}, format="json").status_code, 400
            )

    def test_relaxed_contact_numbers_preserve_format_on_registration_and_profile(self):
        self.signup(phone_number="  09 12-34  ", whatsapp_number="12")
        account = Account.objects.get(email="person@example.com")
        self.assertEqual(account.phone_number, "09 12-34")
        self.assertEqual(account.whatsapp_number, "12")
        response = self.redeem_email()
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {response.data['token']}")
        for value in ("12", "0912345678", "+999123", "+12025550123 ext 42", "number 12", "1" * 64):
            with self.subTest(value=value):
                response = self.api.patch(
                    ROOT + "me/", {"phone_number": value, "whatsapp_number": value}, format="json"
                )
                self.assertEqual(response.status_code, 200, response.data)
                self.assertEqual(response.data["phone_number"], value)
                self.assertEqual(response.data["whatsapp_number"], value)
        for field in ("phone_number", "whatsapp_number"):
            for value in ("1", "no digits", "+", "1" * 65):
                response = self.post(
                    "register/",
                    {
                        "name": "Test",
                        "email": "invalid@example.test",
                        field: value,
                    },
                )
                self.assertEqual(response.status_code, 400)
                self.assertIn(field, response.data)
        response = self.api.patch(
            ROOT + "me/", {"phone_number": "", "whatsapp_number": ""}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["rental_eligibility"]["reasons"], ["phone_required"])

    def test_public_profile_only_exposes_id_and_name(self):
        account, _ = self.signin()
        response = APIClient().get(ROOT + f"profiles/{account.pk}/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(set(response.data), {"id", "name"})
        self.assertEqual(APIClient().get(ROOT + "me/").status_code, 401)
        self.assertEqual(
            self.api.patch(
                ROOT + f"profiles/{account.pk}/", {"name": "X"}, format="json"
            ).status_code,
            405,
        )

    def test_deactivation_and_confirmed_reactivation_preserve_identity_revoke_old_tokens(self):
        account, old_token = self.signin()
        browser_token = issue_credential(account, "web")
        self.post("email/request/", {"email": account.email})
        old_challenge = self.emailed_data()
        old_challenge.pop("token")
        self.assertEqual(self.post("me/deactivate/", {"confirm": False}).status_code, 400)
        self.assertEqual(self.post("me/deactivate/", {"confirm": True}).status_code, 200)
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 401)
        browser = APIClient()
        browser.cookies[settings.ACCOUNT_COOKIE_NAME] = browser_token
        self.assertEqual(browser.get(ROOT + "me/").status_code, 401)
        self.assertEqual(self.post("email/redeem/", old_challenge).status_code, 400)
        self.signup()
        self.assertEqual(self.redeem_email().status_code, 409)
        restored = self.redeem_email(confirm_reactivation=True)
        self.assertEqual(restored.status_code, 200)
        self.assertEqual(restored.data["account"]["id"], str(account.pk))
        self.assertEqual(Account.objects.count(), 1)
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 401)
        self.assertEqual(browser.get(ROOT + "me/").status_code, 401)
        self.assertTrue(LoginCredential.objects.get(digest=token_digest(old_token)).revoked_at)

    def test_admin_suspend_restore_audit_and_no_self_bypass(self):
        account, _ = self.signin()
        actor = get_user_model().objects.create_superuser("admin", "admin@example.com", PASSWORD)
        request = RequestFactory().post("/admin/")
        request.user = actor
        model_admin = AccountAdmin(Account, admin.site)
        model_admin.suspend(request, Account.objects.filter(pk=account.pk))
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 401)
        self.assertEqual(APIClient().get(ROOT + f"profiles/{account.pk}/").status_code, 404)
        before = len(mail.outbox)
        self.signup()
        self.assertEqual(len(mail.outbox), before)
        model_admin.restore(request, Account.objects.filter(pk=account.pk))
        account.refresh_from_db()
        self.assertEqual(account.state, Account.State.ACTIVE)
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 401)
        self.assertTrue(
            AccountEvent.objects.filter(
                account=account, actor=actor, action="admin_suspended"
            ).exists()
        )

    def test_disabling_django_user_revokes_sessions(self):
        account, _ = self.signin()
        account.user.is_active = False
        account.user.save(update_fields=["is_active"])
        account.refresh_from_db()
        self.assertEqual(account.state, Account.State.SUSPENDED)
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 401)
        account.user.is_active = True
        account.user.save(update_fields=["is_active"])
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 401)

    def test_browser_cookie_is_http_only_persistent_and_csrf_protected(self):
        browser = APIClient(enforce_csrf_checks=True)
        data = {"name": "Browser", "email": "browser@example.com"}
        self.assertEqual(self.post("register/", data, client=browser).status_code, 403)
        csrf = browser.get(ROOT + "csrf/").data["csrf_token"]
        browser.credentials(HTTP_X_CSRFTOKEN=csrf)
        self.assertEqual(self.post("register/", data, client=browser).status_code, 202)
        response = self.redeem_email(client=browser)
        self.assertEqual(response.status_code, 200, response.data)
        self.assertNotIn("token", response.data)
        cookie = response.cookies[settings.ACCOUNT_COOKIE_NAME]
        self.assertTrue(cookie["httponly"])
        self.assertEqual(cookie["samesite"], "Lax")
        self.assertEqual(cookie["max-age"], settings.ACCOUNT_COOKIE_AGE)
        browser.credentials()
        self.assertEqual(browser.get(ROOT + "me/").status_code, 200)
        self.assertEqual(
            self.post("me/password/", {"password": PASSWORD}, client=browser).status_code, 403
        )
        browser.credentials(HTTP_X_CSRFTOKEN=response.data["csrf_token"])
        self.assertEqual(
            self.post("me/password/", {"password": PASSWORD}, client=browser).status_code, 200
        )
        self.assertEqual(self.post("logout/", client=browser).status_code, 200)
        self.assertEqual(browser.get(ROOT + "me/").status_code, 401)

    def test_mobile_header_cannot_create_browser_cookie_without_csrf(self):
        self.signup()
        data = self.emailed_data(client="web")
        data.pop("token")
        self.assertEqual(self.post("email/redeem/", data).status_code, 400)
        self.api.credentials(HTTP_X_CLIENT_TYPE="mobile", HTTP_ORIGIN="https://evil.example")
        self.assertEqual(
            self.post("email/request/", {"email": "person@example.com"}).status_code, 400
        )

    def test_bearer_cannot_reuse_browser_credential(self):
        account, _ = self.signin()
        raw = issue_credential(account, "web")
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {raw}")
        self.assertEqual(self.api.get(ROOT + "me/").status_code, 401)

    def test_get_link_does_not_consume_challenge(self):
        self.signup()
        self.assertEqual(self.api.get(ROOT + "email/confirm/").status_code, 200)
        self.assertFalse(EmailChallenge.objects.get().consumed_at)
        self.assertEqual(self.api.get(ROOT + "email/redeem/").status_code, 405)

    def test_invalid_json_shape_and_unknown_challenge(self):
        self.assertEqual(self.api.post(ROOT + "register/", [], format="json").status_code, 400)
        self.assertEqual(
            self.post(
                "email/redeem/",
                {
                    "challenge_id": str(uuid.uuid4()),
                    "purpose": "login",
                    "code": "123456",
                    "client": "mobile",
                },
            ).status_code,
            400,
        )

    @override_settings(ACCOUNT_EMAIL_ENABLED=False)
    def test_unconfigured_email_fails_before_creating_account(self):
        self.assertEqual(
            self.post("register/", {"name": "N", "email": "n@example.com"}).status_code, 503
        )
        self.assertEqual(Account.objects.count(), 0)

    def test_local_email_files_are_private_and_never_sent_externally(self):
        with (
            tempfile.TemporaryDirectory() as directory,
            override_settings(
                EMAIL_BACKEND="accounts.email_backend.EmailBackend", EMAIL_FILE_PATH=directory
            ),
        ):
            self.signup()
            files = list(Path(directory).glob("*.log"))
            self.assertEqual(len(files), 1)
            self.assertEqual(files[0].stat().st_mode & 0o777, 0o600)
            self.assertEqual(Path(directory).stat().st_mode & 0o777, 0o700)
            self.assertIn("Confirm your email address", files[0].read_text())

    def test_staff_permissions_do_not_grant_lifecycle_or_privilege_escalation(self):
        staff = get_user_model().objects.create_user("staff", is_staff=True)
        staff.user_permissions.add(Permission.objects.get(codename="change_account"))
        request = RequestFactory().get("/admin/")
        request.user = staff
        model_admin = admin.site._registry[Account]
        self.assertNotIn("suspend", model_admin.get_actions(request))
        self.assertFalse(model_admin.has_delete_permission(request))
        self.assertFalse(admin.site._registry[get_user_model()].has_change_permission(request))

    def test_admin_profile_edit_cannot_undo_concurrent_suspension(self):
        account, _ = self.signin()
        stale = Account.objects.get(pk=account.pk)
        actor = get_user_model().objects.create_superuser("admin2", "admin2@example.com", PASSWORD)
        request = RequestFactory().post("/admin/")
        request.user = actor
        model_admin = AccountAdmin(Account, admin.site)
        model_admin.suspend(request, Account.objects.filter(pk=account.pk))
        stale.name = "Updated name"
        model_admin.save_model(request, stale, None, True)
        account.refresh_from_db()
        self.assertEqual(account.state, Account.State.SUSPENDED)
        self.assertEqual(account.name, "Updated name")

    def test_suspended_account_cannot_password_login_or_redeem_pending_code(self):
        account, _ = self.signin()
        self.post("me/password/", {"password": PASSWORD})
        self.post("email/request/", {"email": account.email})
        data = self.emailed_data()
        data.pop("token")
        with transaction.atomic():
            locked = Account.objects.select_for_update().get(pk=account.pk)
            from .services import set_state

            set_state(locked, Account.State.SUSPENDED, None, "admin_suspended")
        self.assertEqual(self.post("email/redeem/", data).status_code, 400)
        self.assertEqual(
            self.post(
                "login/", {"email": account.email, "password": PASSWORD, "client": "mobile"}
            ).status_code,
            401,
        )

    @override_settings(SESSION_COOKIE_SECURE=True)
    def test_production_browser_cookie_has_secure_flag(self):
        browser = APIClient()
        self.post("register/", {"name": "Browser", "email": "browser@example.com"}, client=browser)
        response = self.redeem_email(client=browser)
        self.assertTrue(response.cookies[settings.ACCOUNT_COOKIE_NAME]["secure"])
