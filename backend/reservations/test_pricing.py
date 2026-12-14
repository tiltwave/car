from datetime import timedelta
from decimal import Decimal
from io import StringIO
from unittest.mock import patch

from django.core.management import call_command
from django.test import TestCase, override_settings
from rest_framework.exceptions import APIException

from vehicles.availability import ETHIOPIA

from . import notifications, services
from .admin import ActionForm
from .models import ReservationEmail, ReservationSettings
from .tests import Fixtures


@override_settings(
    ACCOUNT_EMAIL_ENABLED=True,
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class PricingTests(Fixtures, TestCase):
    def test_admin_duration_is_read_only_after_return_and_preview_does_not_save(self):
        row = self.reserve()
        self.client.force_login(self.admin)
        response = self.client.get(f"/admin/reservations/reservation/{row.id}/manage/")
        self.assertContains(response, "Rental days:")
        self.assertNotContains(response, 'name="days"')
        html = response.content.decode()
        self.assertLess(html.index("Scheduled return:"), html.index("Rental days:"))
        self.assertLess(html.index("Actual return:"), html.index("Rental days:"))
        self.assertNotContains(response, "Return status:")
        self.assertContains(response, ">7 days</output>")
        returned = row.pickup_at + timedelta(days=6, hours=2, minutes=15)
        url = f"/admin/reservations/reservation/{row.id}/duration/"
        response = self.client.get(url, {"return_at": returned.strftime("%Y-%m-%dT%H:%M")})
        self.assertEqual(response.json()["duration"], "6 days, 2 hours, 15 minutes")
        self.assertIn("no-store", response["Cache-Control"])
        row.refresh_from_db()
        self.assertEqual((row.days, row.total, row.revision), (7, 700, 1))
        for value in ("", "bad", (row.pickup_at - timedelta(days=1)).isoformat()):
            self.assertEqual(self.client.get(url, {"return_at": value}).status_code, 400)
        self.client.force_login(self.renter.user)
        self.assertNotEqual(self.client.get(url).status_code, 200)

    def test_admin_extension_derives_days_under_lock_not_from_posted_day_count(self):
        row = self.approve(self.reserve())
        self.client.force_login(self.admin)
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(minutes=1)):
            row = self.act(row, "collected")
            response = self.client.post(
                f"/admin/reservations/reservation/{row.id}/manage/",
                {
                    "revision": row.revision,
                    "action": "extend",
                    "days": "99",
                    "scheduled_return_at": (row.pickup_at + timedelta(days=8))
                    .astimezone(ETHIOPIA)
                    .strftime("%Y-%m-%dT%H:%M"),
                },
            )
            self.assertEqual(response.status_code, 302)
        row.refresh_from_db()
        self.assertEqual((row.days, row.total, row.original_total), (8, 800, 700))

    def test_date_based_extension_keeps_whole_day_and_conflict_rules(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(minutes=1)):
            row = self.act(row, "collected")
            for returned in (
                None,
                row.return_at + timedelta(hours=2),
                row.pickup_at - timedelta(days=1),
            ):
                with self.subTest(returned=returned), self.assertRaises(APIException):
                    self.act(row, "extend", extension_return_at=returned)
        self.pickup = row.return_at + timedelta(days=1)
        self.reserve()
        with self.assertRaises(APIException):
            self.act(row, "extend", extension_return_at=row.return_at + timedelta(days=2))
        row.refresh_from_db()
        self.assertEqual((row.days, row.total), (7, 700))

    def test_admin_shortens_schedule_without_discount_or_verifying_return(self):
        row = self.approve(self.reserve())
        self.client.force_login(self.admin)
        returned = row.pickup_at + timedelta(days=5)
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(minutes=1)):
            row = self.act(row, "collected")
            response = self.client.post(
                f"/admin/reservations/reservation/{row.id}/manage/",
                {
                    "revision": row.revision,
                    "action": "extend",
                    "scheduled_return_at": returned.astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M"),
                    "total": "",
                    "days": "99",
                },
            )
            self.assertEqual(response.status_code, 302)
        row.refresh_from_db()
        self.assertEqual((row.days, row.total, row.original_total), (5, 700, 700))
        self.assertEqual(row.return_at, returned)
        self.assertEqual(row.status, "approved")
        self.assertIsNone(row.actual_return_at)
        self.assertIsNone(row.return_verified_at)
        period = services.commitments(self.car).periods[0]
        self.assertEqual((period.returned, period.gap_hours), (returned, row.gap_hours))
        event = row.events.get(action="extend")
        self.assertEqual(event.actor, self.admin)
        self.assertEqual(event.changes["before"]["days"], "7")
        self.assertEqual(event.changes["after"]["days"], "5")
        self.assertEqual(event.changes["after"]["total"], "700.00")
        self.assertEqual(ReservationEmail.objects.get(event=event).recipient, self.renter.email)
        with patch("django.utils.timezone.now", return_value=returned + timedelta(minutes=1)):
            row.refresh_from_db()
            self.assertTrue(row.blocks_car)
            self.assertTrue(services.commitments(self.car).not_returned)

    def test_shortening_override_and_later_extension_use_current_total_and_days(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(minutes=1)):
            row = self.act(row, "collected")
            row = self.act(row, "extend", extension_return_at=row.pickup_at + timedelta(days=5))
            row = self.act(row, "extend", extension_return_at=row.pickup_at + timedelta(days=6))
            self.assertEqual((row.days, row.total), (6, 840))
            row = self.act(
                row, "extend", extension_return_at=row.pickup_at + timedelta(days=4), total=500
            )
            self.assertEqual((row.days, row.total), (4, 500))
            row = self.act(row, "extend", days=5)
            self.assertEqual((row.days, row.total, row.original_total), (5, 625, 700))

    def test_shortening_rejects_invalid_dates_and_totals_without_mutation(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(days=2)):
            row = self.act(row, "collected")
            revision, events, emails = (
                row.revision,
                row.events.count(),
                ReservationEmail.objects.count(),
            )
            for returned in (
                row.pickup_at - timedelta(days=1),
                row.pickup_at,
                row.pickup_at + timedelta(days=1),
                row.pickup_at + timedelta(days=2),
                row.pickup_at + timedelta(days=4, hours=1),
                row.pickup_at + timedelta(days=367),
                row.return_at,
            ):
                with self.subTest(returned=returned), self.assertRaises(APIException):
                    self.act(row, "extend", extension_return_at=returned)
            with self.assertRaises(APIException):
                self.act(
                    row, "extend", extension_return_at=row.pickup_at + timedelta(days=4), total=-1
                )
        row.refresh_from_db()
        self.assertEqual((row.days, row.total, row.revision), (7, 700, revision))
        self.assertEqual((row.events.count(), ReservationEmail.objects.count()), (events, emails))

    def test_shortening_preserves_permissions_revision_and_lifecycle_guards(self):
        row = self.reserve()
        returned = row.pickup_at + timedelta(days=4)
        with self.assertRaises(APIException):
            self.act(row, "extend", extension_return_at=returned)
        row = self.approve(row)
        with self.assertRaises(APIException):
            self.act(row, "extend", extension_return_at=returned)
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(minutes=1)):
            row = self.act(row, "collected")
            with self.assertRaises(APIException):
                services.admin_action(
                    self.renter.user, row.id, row.revision, "extend", extension_return_at=returned
                )
            with self.assertRaises(services.Conflict):
                services.admin_action(
                    self.admin, row.id, row.revision - 1, "extend", extension_return_at=returned
                )
            row = self.act(row, "cancel", reason_id=self.reason.pk)
            with self.assertRaises(APIException):
                self.act(row, "extend", extension_return_at=returned)
            row = self.act(row, "return", actual_return_at=row.pickup_at)
            with self.assertRaises(APIException):
                self.act(row, "extend", extension_return_at=returned)
        row.refresh_from_db()
        self.assertEqual((row.days, row.total), (7, 700))

    def test_confirm_return_displays_actual_duration_without_automatic_fee(self):
        row = self.approve(self.reserve())
        actual = row.return_at + timedelta(hours=2)
        with patch("django.utils.timezone.now", return_value=actual):
            row = self.act(row, "return", actual_return_at=actual)
        self.client.force_login(self.admin)
        response = self.client.get(f"/admin/reservations/reservation/{row.id}/manage/")
        self.assertContains(response, ">7 days, 2 hours</output>")
        self.assertNotContains(response, "Actual return: <strong>Not recorded</strong>")
        self.assertEqual(response.context_data["row"].actual_return_at, actual)
        self.assertContains(response, 'name="actual_return_at"')
        self.assertEqual((row.days, row.total), (7, 700))

    def test_pending_adjustment_then_confirmation_uses_current_total(self):
        row = self.reserve()
        periods = services.commitments(self.car).periods
        row = self.act(row, "adjust_total", total=Decimal("650.50"))
        self.assertEqual(
            (row.original_total, row.total, row.status), (700, Decimal("650.50"), "pending")
        )
        self.assertEqual(services.commitments(self.car).periods, periods)
        self.assertFalse(ReservationEmail.objects.exists())
        row = self.approve(row)
        item = ReservationEmail.objects.get()
        self.assertIn("Total: 650.50 ETB", item.body)
        self.assertEqual(item.recipient, self.renter.email)
        self.car.price_without_driver = 900
        self.car.save()
        row.refresh_from_db()
        self.assertEqual(row.total, Decimal("650.50"))

    def test_approved_adjustment_audited_visible_without_acceptance(self):
        row = self.approve(self.reserve())
        old_revision = row.revision
        row = self.act(row, "adjust_total", total=Decimal("750"))
        self.assertEqual((row.status, row.pickup_state), ("approved", "unknown"))
        self.assertEqual(row.original_total, 700)
        event = row.events.get(action="adjust_total")
        self.assertEqual(event.actor, self.admin)
        self.assertEqual(event.changes["before"]["total"], "700.00")
        self.assertEqual(event.changes["after"]["total"], "750.00")
        email = ReservationEmail.objects.get(event=event)
        self.assertIn("Previous total: 700.00 ETB", email.body)
        self.assertIn("Total: 750.00 ETB", email.body)
        response = self.api.get(f"/api/v1/reservations/{row.id}/")
        self.assertEqual(response.data["total"], "750.00")
        with self.assertRaises(services.Conflict):
            services.admin_action(self.admin, row.id, old_revision, "adjust_total", total=800)
        unchanged = self.act(row, "adjust_total", total=750)
        self.assertEqual(unchanged.revision, row.revision)
        self.assertEqual(row.events.filter(action="adjust_total").count(), 1)

    def test_price_corrections_do_not_reopen_finished_or_canceled_reservations(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.return_at + timedelta(hours=1)):
            row = self.act(row, "return")
            periods = services.commitments(self.car).periods
            row = self.act(row, "adjust_total", total=600)
            self.assertEqual(row.status, "completed")
            self.assertEqual(services.commitments(self.car).periods, periods)
        self.pickup = row.return_at + timedelta(days=2)
        canceled = self.act(self.reserve(), "cancel", reason_id=self.reason.pk)
        canceled = self.act(canceled, "adjust_total", total=0)
        self.assertEqual(
            (canceled.status, canceled.total, canceled.original_total), ("canceled", 0, 700)
        )
        self.assertFalse(
            ReservationEmail.objects.filter(
                event__reservation=canceled, event__action="adjust_total"
            ).exists()
        )

    def test_money_validation_and_permission_at_service_boundary(self):
        row = self.approve(self.reserve())
        for value in (None, "-1", "NaN", "Infinity", "bad", "1.001", "1000000000000"):
            with self.subTest(value=value), self.assertRaises(APIException):
                self.act(row, "adjust_total", total=value)
        with self.assertRaises(APIException):
            services.admin_action(self.renter.user, row.id, row.revision, "adjust_total", total=1)
        row.refresh_from_db()
        self.assertEqual(row.total, 700)
        self.assertFalse(row.events.filter(action="adjust_total").exists())

    def test_extension_uses_adjusted_total_and_rounds_once(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(minutes=1)):
            row = self.act(row, "collected")
            row = self.act(row, "adjust_total", total=Decimal("700.01"))
            row = self.act(row, "extend", days=8)
            self.assertEqual(row.total, Decimal("800.01"))
            row = self.act(row, "extend", days=9, total=Decimal("750"))
            row = self.act(row, "extend", days=10)
            self.assertEqual(row.total, Decimal("833.33"))
            self.assertEqual(row.original_total, 700)

    def test_defaults_and_global_switch_do_not_change_booking_or_account_settings(self):
        config, _ = ReservationSettings.objects.get_or_create(pk=1)
        self.assertTrue(config.email_enabled)
        for name in (
            "email_approved",
            "email_updated",
            "email_renter_cancellation",
            "email_owner_cancellation",
            "email_admin_cancellation",
        ):
            self.assertTrue(getattr(config, name))
        config.email_enabled = False
        config.save()
        row = self.approve(self.reserve())
        row = self.act(row, "adjust_total", total=750)
        row = self.act(row, "cancel", reason_id=self.reason.pk)
        self.assertEqual(row.status, "canceled")
        self.assertIsNone(row.seen_at)
        self.assertFalse(ReservationEmail.objects.exists())
        from django.conf import settings

        self.assertTrue(settings.ACCOUNT_EMAIL_ENABLED)

    def test_global_and_type_switch_pause_retries_without_attempts(self):
        row = self.approve(self.reserve())
        item = ReservationEmail.objects.get()
        config = ReservationSettings.objects.get(pk=1)
        for field in ("email_enabled", "email_approved"):
            setattr(config, field, False)
            config.save()
            with patch("reservations.notifications.send_mail") as send:
                notifications.deliver(item.pk)
                send.assert_not_called()
            item.refresh_from_db()
            self.assertEqual((item.state, item.attempts), ("pending", 0))
            setattr(config, field, True)
        config.save()
        notifications.deliver(item.pk)
        notifications.deliver(item.pk)
        item.refresh_from_db()
        self.assertEqual((item.state, item.attempts), ("sent", 1))
        self.assertEqual(row.status, "approved")

    def test_disabled_update_suppresses_only_update_and_not_approval(self):
        config = ReservationSettings.objects.get(pk=1)
        config.email_updated = False
        config.save()
        row = self.approve(self.reserve())
        row = self.act(row, "adjust_total", total=800)
        self.assertEqual(ReservationEmail.objects.count(), 1)
        self.assertEqual(row.total, 800)

    def test_retry_command_skips_paused_types_before_batch_limit(self):
        row = self.approve(self.reserve())
        approved = ReservationEmail.objects.get()
        ReservationEmail.objects.bulk_create(
            [
                ReservationEmail(
                    event=approved.event,
                    recipient=f"paused{i}@example.test",
                    subject="Test",
                    body="Test",
                )
                for i in range(100)
            ]
        )
        config = ReservationSettings.objects.get(pk=1)
        config.email_approved = False
        config.save()
        self.act(row, "adjust_total", total=800)
        call_command("send_reservation_emails", stdout=StringIO())
        self.assertEqual(ReservationEmail.objects.filter(state="sent").count(), 1)
        self.assertEqual(ReservationEmail.objects.get(state="sent").event.action, "adjust_total")

    def test_admin_form_warns_and_does_not_silently_ignore_price(self):
        row = self.reserve()
        self.client.force_login(self.admin)
        url = f"/admin/reservations/reservation/{row.id}/manage/"
        summary = self.client.get(url)
        self.assertContains(summary, "Status:")
        self.assertContains(summary, "Contact details")
        self.assertContains(summary, "Admin help")
        self.assertNotContains(summary, "Original total:")
        self.assertNotContains(summary, "All handover times")
        self.assertNotContains(summary, "Used only for Adjust total")
        self.assertContains(
            summary, '<label for="id_cancellation_reason">Cancel:</label>', html=True
        )
        response = self.client.post(
            url, {"revision": row.revision, "action": "adjust_total", "total": "650.00"}
        )
        self.assertEqual(response.status_code, 302)
        row.refresh_from_db()
        self.assertEqual(row.total, 650)
        self.assertContains(self.client.get(url), "Original total:")
        form = ActionForm({"revision": row.revision, "action": "approve", "total": "600"})
        self.assertFalse(form.is_valid())
        self.assertIn("total", form.errors)
        settings_url = "/admin/reservations/reservationsettings/1/change/"
        self.assertContains(self.client.get(settings_url), "Customers cannot opt out")
        response = self.client.post(
            settings_url,
            {
                "pickup_grace_hours": 1,
                "return_grace_hours": 6,
                "email_approved": "on",
                "email_updated": "on",
                "email_renter_cancellation": "on",
                "email_owner_cancellation": "on",
                "email_admin_cancellation": "on",
                "_save": "Save",
            },
            follow=True,
        )
        self.assertContains(response, "Essential reservation emails are disabled")
        self.assertFalse(services.policy().email_enabled)
        self.client.force_login(self.renter.user)
        self.assertNotEqual(self.client.get(settings_url).status_code, 200)

    def test_failed_email_does_not_undo_price_and_rollback_does_not_enqueue(self):
        row = self.approve(self.reserve())
        with patch("reservations.notifications.send_mail", side_effect=RuntimeError("private")):
            with self.captureOnCommitCallbacks(execute=True):
                row = self.act(row, "adjust_total", total=750)
        row.refresh_from_db()
        self.assertEqual(row.total, 750)
        self.assertEqual(ReservationEmail.objects.get(event__action="adjust_total").state, "failed")
        from django.db import transaction

        with self.assertRaises(RuntimeError), transaction.atomic():
            self.act(row, "adjust_total", total=800)
            raise RuntimeError("Abort transaction")
        row.refresh_from_db()
        self.assertEqual(row.total, 750)
        self.assertEqual(row.events.filter(action="adjust_total").count(), 1)
