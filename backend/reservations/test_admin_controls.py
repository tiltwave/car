from datetime import timedelta
from html.parser import HTMLParser
from unittest.mock import patch

from django.test import TestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import APIException

from vehicles.availability import ETHIOPIA

from . import services
from .models import ReservationEmail
from .tests import Fixtures


class ElementIds(HTMLParser):
    def __init__(self, html):
        super().__init__()
        self.ids = []
        self.feed(html)

    def handle_starttag(self, tag, attrs):
        self.ids.extend(value for name, value in attrs if name == "id")


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class AdminControlsTests(Fixtures, TestCase):
    def page(self, row):
        self.client.force_login(self.admin)
        return self.client.get(f"/admin/reservations/reservation/{row.id}/manage/")

    def post(self, row, action, **values):
        self.client.force_login(self.admin)
        if action == "collected":
            values.setdefault(
                "actual_pickup_at", timezone.now().astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M")
            )
        return self.client.post(
            f"/admin/reservations/reservation/{row.id}/manage/",
            {
                "revision": row.revision,
                "action": action,
                **values,
            },
        )

    def test_pending_has_status_price_and_cancel_not_handover_actions(self):
        row = self.reserve()
        response = self.page(row)
        self.assertNotContains(response, '<select name="action"')
        for label in ("Update status", "Edit total", "Cancel reservation", "Awaiting confirmation"):
            self.assertContains(response, label)
        self.assertNotContains(response, 'aria-label="Edit pickup status"')
        self.assertNotContains(response, "<summary>Record return</summary>")
        self.assertNotContains(response, "Return status:")
        self.assertNotContains(response, '<summary aria-label="Edit scheduled return date">')
        row.refresh_from_db()
        self.assertEqual(row.revision, 1)
        self.assertFalse(ReservationEmail.objects.exists())
        ids = ElementIds(response.content.decode()).ids
        self.assertEqual(len(ids), len(set(ids)))

    def test_status_form_approval_validation_and_early_pickup(self):
        row = self.reserve()
        response = self.post(row, "approve")
        self.assertContains(response, "Nothing was saved")
        self.assertContains(response, "data-editor open")
        self.assertEqual(row.events.count(), 1)
        response = self.post(
            row, "approve", pickup_instructions="Hotel", return_instructions="Hotel"
        )
        self.assertEqual(response.status_code, 302)
        row.refresh_from_db()
        self.assertEqual(row.status, "approved")
        self.assertNotContains(self.page(row), "<summary>Update status</summary>")
        response = self.post(row, "collected")
        self.assertEqual(response.status_code, 302)
        row.refresh_from_db()
        self.assertEqual(row.pickup_state, "collected")

    def test_handover_and_return_section_controls_follow_lifecycle(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(minutes=1)):
            response = self.page(row)
            self.assertContains(response, 'data-handover="collected"')
            self.assertContains(response, "Confirm return update")
            self.assertContains(response, 'name="actual_return_at"')
            self.assertContains(response, "Return status:")
            self.assertEqual(self.post(row, "collected").status_code, 302)
            row.refresh_from_db()
            response = self.page(row)
            self.assertContains(response, "Edit scheduled return")
            self.assertContains(response, "Car picked up")
            self.assertNotContains(response, 'aria-label="Edit pickup status"')
            ids = ElementIds(response.content.decode()).ids
            self.assertEqual(len(ids), len(set(ids)))
            self.assertContains(response, 'name="scheduled_return_at"')
            self.assertContains(response, 'name="actual_return_at"')
        actual = row.return_at + timedelta(hours=1)
        with patch("django.utils.timezone.now", return_value=actual):
            self.assertContains(self.page(row), "Return verification outstanding")
            response = self.post(
                row,
                "return",
                actual_return_at=actual.astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M"),
            )
            self.assertEqual(response.status_code, 302)
        row.refresh_from_db()
        response = self.page(row)
        self.assertContains(response, "Return status:")
        self.assertNotContains(response, "Actual return: <strong>Not recorded</strong>")
        self.assertEqual(response.context_data["row"].actual_return_at, actual)
        self.assertNotContains(response, "<summary>Record return</summary>")
        self.assertNotContains(response, "<summary>Cancel reservation</summary>")
        self.assertEqual(row.total, 700)

    def test_cancellation_requires_explicit_post_reason_and_retains_optional_explanation(self):
        row = self.reserve()
        response = self.post(row, "cancel")
        self.assertContains(response, "Select a cancellation reason")
        row.refresh_from_db()
        self.assertEqual(row.status, "pending")
        self.assertEqual(
            self.post(row, "cancel", reason=self.reason.pk, explanation="").status_code, 302
        )
        row.refresh_from_db()
        response = self.page(row)
        self.assertContains(response, "Mark cancellation seen")
        self.assertNotContains(response, "Return status:")
        self.assertNotContains(response, "<summary>Record return</summary>")
        self.assertEqual(self.post(row, "seen").status_code, 302)
        row.refresh_from_db()
        self.assertIsNotNone(row.seen_at)
        self.assertNotContains(self.page(row), "Mark cancellation seen</button>")

    def test_pickup_pencil_allows_both_choices_before_scheduled_time(self):
        row = self.approve(self.reserve())
        original = (row.pickup_at, row.return_at, row.days, row.total, row.original_total)
        now = row.pickup_at - timedelta(days=2)
        with patch("django.utils.timezone.now", return_value=now):
            response = self.page(row)
            html = response.content.decode()
            pickup_section = html.split('data-handover="collected"', 1)[1].split("</form>", 1)[0]
            self.assertIn("data-handover-status", pickup_section)
            self.assertIn('value="collected"', pickup_section)
            self.assertIn('value="not_collected"', pickup_section)
            self.assertNotContains(response, "Pickup confirmation is available from")
            self.assertNotContains(response, "Early pickup is not supported yet")
            self.assertNotContains(response, 'value="collected" disabled')
            self.assertNotContains(response, 'value="not_collected" disabled')
            row.refresh_from_db()
            self.assertEqual(row.pickup_state, "unknown")
            self.assertIsNone(row.pickup_verified_at)
            for action in ("not_collected", "collected"):
                response = self.post(row, action)
                self.assertEqual(response.status_code, 302)
                row.refresh_from_db()
                self.assertEqual(row.pickup_state, action)
                self.assertEqual(row.pickup_verified_at, now)
                self.assertEqual(
                    (row.pickup_at, row.return_at, row.days, row.total, row.original_total),
                    original,
                )
                self.assertEqual(row.events.get(action=action).actor, self.admin)
            self.assertNotContains(self.page(row), 'aria-label="Edit pickup status"')
            self.assertContains(self.page(row), "Edit scheduled return")

    def test_early_pickup_retains_revision_permissions_and_lifecycle_protection(self):
        row = self.reserve()
        with self.assertRaises(APIException):
            self.act(row, "collected")
        row = self.approve(row)
        with self.assertRaises(APIException):
            services.admin_action(self.renter.user, row.id, row.revision, "collected")
        with self.assertRaises(services.Conflict):
            services.admin_action(self.admin, row.id, row.revision - 1, "collected")
        row = self.act(row, "collected")
        with self.assertRaises(APIException):
            self.act(row, "not_collected")
        row = self.act(row, "cancel", reason_id=self.reason.pk)
        self.assertTrue(row.return_outstanding)
        self.assertTrue(services.commitments(self.car).not_returned)
        with patch("django.utils.timezone.now", return_value=row.return_at):
            row = self.act(row, "return")
        row = self.act(row, "collected", actual_pickup_at=row.pickup_at)
        self.assertEqual(row.actual_pickup_at, row.pickup_at)
        with self.assertRaises(APIException):
            self.act(row, "not_collected")

    def test_stale_price_edit_keeps_input_and_opens_only_its_section(self):
        row = self.approve(self.reserve())
        self.act(row, "adjust_total", total=750)
        response = self.post(row, "adjust_total", total="800")
        self.assertContains(response, "Nothing was saved")
        self.assertContains(response, 'value="800"')
        self.assertEqual(response.content.decode().count("data-editor open"), 1)
        row.refresh_from_db()
        self.assertEqual(row.total, 750)

    def test_record_early_return_is_inline_and_requires_explicit_confirmation(self):
        row = self.approve(self.reserve())
        actual = row.pickup_at + timedelta(days=2, hours=1)
        with patch("django.utils.timezone.now", return_value=actual):
            row = self.act(row, "collected", actual_pickup_at=row.pickup_at)
            response = self.page(row)
            html = response.content.decode()
            self.assertLess(
                html.index("Scheduled return:"), html.index("Actual return date and time:")
            )
            self.assertContains(response, "Confirm return update")
            self.assertContains(response, ">7 days</output>")
            self.assertEqual(
                response.context_data["forms"]["return"].initial["actual_return_at"], actual
            )
            row.refresh_from_db()
            self.assertIsNone(row.actual_return_at)
            self.assertIsNone(row.return_verified_at)
            # Invalid input retains the form without saving.
            response = self.post(
                row,
                "return",
                actual_return_at="not a date",
            )
            self.assertContains(response, "Nothing was saved")
            self.assertContains(response, "Enter a valid date/time")
            row.refresh_from_db()
            self.assertIsNone(row.return_verified_at)
            response = self.post(
                row,
                "return",
                actual_return_at=actual.astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M"),
            )
            self.assertEqual(response.status_code, 302)
            row.refresh_from_db()
            response = self.page(row)
            self.assertContains(response, ">2 days, 1 hour</output>")
            self.assertNotContains(response, "<summary>Record return</summary>")
            self.assertContains(response, "Return status:")
            self.assertEqual((row.actual_return_at, row.return_verified_at), (actual, actual))
            self.assertEqual((row.total, row.days, row.status), (700, 7, "completed"))
