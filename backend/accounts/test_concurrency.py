import secrets
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections
from django.test import TransactionTestCase, override_settings
from django.utils import timezone

from .models import Account, EmailChallenge, LoginCredential
from .services import keyed_digest, rate_allowed, redeem, request_email, token_digest


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
)
class ConcurrencyTests(TransactionTestCase):
    def parallel(self, function):
        barrier = Barrier(2)

        def worker(index):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return function(index)
            finally:
                # Persistent healthy connections must also close before test DB teardown.
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(worker, index) for index in range(2)]
            return [future.result(timeout=15) for future in futures]

    def test_concurrent_code_and_link_redemption_issue_one_credential(self):
        user = get_user_model().objects.create_user(username="parallel", password=None)
        account = Account.objects.create(user=user, name="Parallel", email="parallel@example.com")
        challenge = EmailChallenge(account=account, purpose="verify")
        code, token = "123456", secrets.token_urlsafe(32)
        challenge.code_digest = keyed_digest(f"{challenge.pk}:{code}")
        challenge.link_digest = token_digest(token)
        challenge.expires_at = timezone.now() + timedelta(minutes=10)
        challenge.save()

        def attempt(index):
            data = {"challenge_id": challenge.pk, "purpose": "verify", "client": "mobile"}
            data.update({"code": code} if index == 0 else {"token": token})
            return redeem(data)[2]

        errors = self.parallel(attempt)
        self.assertEqual(errors.count(None), 1)
        self.assertEqual(errors.count("invalid_challenge"), 1)
        self.assertEqual(LoginCredential.objects.count(), 1)

    def test_concurrent_registration_creates_one_account_and_user(self):
        self.parallel(lambda _: request_email("same@example.com", {"name": "Same"}))
        self.assertEqual(Account.objects.count(), 1)
        self.assertEqual(get_user_model().objects.count(), 1)

    def test_rate_limit_is_shared_and_atomic(self):
        results = self.parallel(lambda _: rate_allowed("race", "same", 1))
        self.assertCountEqual(results, [True, False])
