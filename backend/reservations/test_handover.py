from datetime import timedelta
from unittest.mock import patch

from django.test import Client, TestCase, override_settings
from rest_framework.exceptions import APIException

from vehicles.availability import ETHIOPIA

from . import services
from .models import ReservationEmail
from .tests import Fixtures


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class HandoverTests(Fixtures, TestCase):
    def test_backdated_pickup_and_return_preserve_schedule_price_and_audit(self):
        row = self.approve(self.reserve())
        schedule = (row.pickup_at, row.return_at, row.days, row.total, row.original_total)
        picked = row.pickup_at - timedelta(hours=2)
        returned = picked + timedelta(days=3)
        recorded = returned + timedelta(days=1)
        emails = ReservationEmail.objects.count()
        with patch("django.utils.timezone.now", return_value=recorded):
            row = self.act(row, "collected", actual_pickup_at=picked)
            row = self.act(row, "return", actual_return_at=returned)
        self.assertEqual((row.actual_pickup_at, row.actual_return_at), (picked, returned))
        self.assertEqual((row.pickup_verified_at, row.return_verified_at), (recorded, recorded))
        self.assertEqual(
            (row.pickup_at, row.return_at, row.days, row.total, row.original_total), schedule
        )
        self.assertEqual(services.handover_duration(row), "3 days")
        self.assertEqual(ReservationEmail.objects.count(), emails)
        event = row.events.get(action="collected")
        self.assertEqual(event.actor, self.admin)
        self.assertEqual(event.changes["before"]["actual_pickup_at"], "None")
        self.assertEqual(event.changes["after"]["actual_pickup_at"], str(picked))

    def test_corrections_keep_first_verification_and_recalculate_preparation_gap(self):
        row = self.approve(self.reserve())
        now = row.pickup_at + timedelta(days=2)
        with patch("django.utils.timezone.now", return_value=now):
            row = self.act(row, "collected", actual_pickup_at=row.pickup_at)
            row = self.act(row, "return", actual_return_at=now - timedelta(hours=1))
            revision = row.revision
            row = self.act(row, "return", actual_return_at=now - timedelta(hours=2))
            self.assertEqual(row.return_verified_at, now)
            self.assertEqual(row.gap_ends_at, now + timedelta(hours=row.gap_hours - 2))
            period = services.commitments(self.car).periods[0]
            self.assertEqual(period.returned, row.actual_return_at)
            with self.assertRaises(services.Conflict):
                services.admin_action(self.admin, row.id, revision, "return", actual_return_at=now)
            row = self.act(row, "collected", actual_pickup_at=row.pickup_at - timedelta(hours=1))
            self.assertEqual(row.status, "completed")
            self.assertEqual(row.pickup_verified_at, now)
            self.assertEqual(row.total, 700)

    def test_unusual_dates_warn_instead_of_blocking_admin(self):
        row = self.approve(self.reserve())
        row = self.act(row, "collected", actual_pickup_at=row.pickup_at)
        row = self.act(row, "return", actual_return_at=row.pickup_at - timedelta(hours=1))
        flags = " ".join(services.review_flags(row))
        self.assertIn("Actual pickup is in the future", flags)
        self.assertIn("Actual return is in the future", flags)
        self.assertIn("Return is before pickup", flags)
        self.assertEqual(services.handover_duration(row), "Check actual pickup and return dates")
        self.assertTrue(services.commitments(self.car).periods)
        for invalid in (None, "yesterday", row.pickup_at.replace(tzinfo=None)):
            with self.subTest(invalid=invalid), self.assertRaises(APIException):
                self.act(row, "collected", actual_pickup_at=invalid)

    def test_actual_early_pickup_is_occupied_without_rewriting_schedule(self):
        row = self.approve(self.reserve())
        actual = row.pickup_at - timedelta(days=1)
        row = self.act(row, "collected", actual_pickup_at=actual)
        period = services.commitments(self.car).periods[0]
        self.assertEqual(period.pickup, actual)
        self.assertEqual(row.pickup_at, self.pickup)

    def test_admin_form_requires_dates_preserves_errors_and_applies_local_timezone(self):
        row = self.approve(self.reserve())
        self.client.force_login(self.admin)
        url = f"/admin/reservations/reservation/{row.id}/manage/"
        for action, field in (("collected", "actual_pickup_at"), ("return", "actual_return_at")):
            response = self.client.post(url, {"revision": row.revision, "action": action})
            self.assertContains(response, "Nothing was saved")
            self.assertTrue(
                response.context_data["forms"][
                    "pickup" if action == "collected" else "return"
                ].errors.get(field)
            )
            row.refresh_from_db()
            self.assertEqual(row.status, "approved")
        actual = row.pickup_at - timedelta(days=1)
        response = self.client.post(
            url,
            {
                "revision": row.revision,
                "action": "collected",
                "actual_pickup_at": actual.astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M"),
            },
        )
        self.assertEqual(response.status_code, 302)
        row.refresh_from_db()
        self.assertEqual(row.actual_pickup_at, actual)
        response = self.client.get(
            f"/admin/reservations/reservation/{row.id}/duration/",
            {
                "mode": "actual",
                "return_at": row.pickup_at.astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M"),
            },
        )
        self.assertEqual(response.json()["duration"], "1 day")
        csrf = Client(enforce_csrf_checks=True)
        csrf.force_login(self.admin)
        self.assertEqual(
            csrf.post(
                url,
                {
                    "revision": row.revision,
                    "action": "collected",
                    "actual_pickup_at": actual.isoformat(),
                },
            ).status_code,
            403,
        )

    def test_unknown_actual_pickup_not_invented_when_return_recorded(self):
        row = self.approve(self.reserve())
        self.assertIsNone(row.actual_pickup_at)
        row = self.act(row, "return", actual_return_at=row.return_at)
        self.assertIsNone(row.actual_pickup_at)
        self.assertTrue(
            any("Actual pickup time is not recorded" in flag for flag in services.review_flags(row))
        )
        self.assertEqual(services.handover_duration(row), "7 days")
