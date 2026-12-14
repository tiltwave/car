import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import connections
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import APIException
from rest_framework.test import APIClient

from accounts.services import issue_credential
from vehicles import availability
from vehicles.models import VehicleListing
from vehicles.tests import account_for, photo_fixture, vehicle_data

from . import services
from .models import CancellationReason, Reservation, ReservationEmail, ReservationSettings


class Fixtures:
    def setUp(self):
        self.owner, self.renter = account_for("booking-owner"), account_for("booking-renter")
        self.renter.phone_number = ""
        self.renter.save()
        self.raw = issue_credential(self.renter, "mobile")
        self.credential = self.renter.logincredential_set.get()
        self.admin = get_user_model().objects.create_superuser(
            username="booking-admin", email="office@example.test", password="test-only"
        )
        self.car = VehicleListing.objects.create(
            owner=self.owner,
            **vehicle_data(
                status="approved",
                price_without_driver=100,
                offers_with_driver=True,
                price_with_driver=150,
            ),
        )
        photo_fixture(self.car)
        self.reason = CancellationReason.objects.create(
            text="Other", renter=True, owner=True, admin=True
        )
        self.pickup = (
            timezone.now().astimezone(availability.ETHIOPIA) + timedelta(days=10)
        ).replace(hour=9, minute=0, second=0, microsecond=0)
        self.api = APIClient()
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {self.raw}")

    def data(self, **overrides):
        return {
            "account_id": self.renter.pk,
            "listing_id": self.car.pk,
            "request_key": uuid.uuid4(),
            "pickup_date": self.pickup.date(),
            "pickup_time": self.pickup.timetz().replace(tzinfo=None),
            "return_date": (self.pickup + timedelta(days=7)).date(),
            "with_driver": False,
            "expected_total": Decimal("700.00"),
            **overrides,
        }

    def reserve(self, **overrides):
        return services.create(self.credential, self.data(**overrides))

    def act(self, row, action, **data):
        return services.admin_action(self.admin, row.id, row.revision, action, **data)

    def approve(self, row):
        return self.act(
            row,
            "approve",
            pickup_instructions="Meet at hotel",
            return_instructions="Return to hotel",
        )


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class ReservationTests(Fixtures, TestCase):
    def test_request_phone_optional_price_snapshot_duplicate_and_overlap(self):
        data = self.data()
        row = services.create(self.credential, data)
        self.assertTrue(self.renter.rental_eligibility["eligible"])
        self.assertEqual(services.create(self.credential, data).pk, row.pk)
        self.assertFalse(ReservationEmail.objects.exists())
        self.car.price_without_driver = 200
        self.car.save()
        self.assertEqual(services.create(self.credential, data).total, 700)
        with self.assertRaises(APIException):
            self.reserve(expected_total=1400)
        with self.assertRaises(APIException):
            services.create(self.credential, {**data, "with_driver": True})
        self.assertTrue(availability.get_commitments(self.car).integrated)

    def test_request_api_and_privacy_and_csrf(self):
        data = self.data(pickup_time="09:00")
        response = self.api.post("/api/v1/reservations/", data, format="json")
        self.assertEqual(response.status_code, 201, response.data)
        self.assertNotIn("email", str(response.data))
        self.assertNotIn("gap_hours", response.data)
        self.assertEqual(response.data["role"], "renter")
        stranger = account_for("stranger")
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {issue_credential(stranger, 'mobile')}")
        self.assertEqual(
            self.api.get(f"/api/v1/reservations/{response.data['id']}/").status_code, 404
        )
        self.assertEqual(self.api.get("/api/v1/reservations/").data["count"], 0)
        browser = APIClient(enforce_csrf_checks=True)
        from django.conf import settings

        browser.cookies[settings.ACCOUNT_COOKIE_NAME] = issue_credential(self.renter, "web")
        self.assertEqual(
            browser.post("/api/v1/reservations/", data, format="json").status_code, 403
        )

    def test_approval_instructions_and_confirmation_email(self):
        row = self.reserve()
        with self.assertRaises(APIException):
            self.act(row, "approve")
        row = self.approve(row)
        self.assertEqual(row.status, "approved")
        self.assertEqual(ReservationEmail.objects.get().recipient, self.renter.email)
        with self.assertRaises(APIException):
            self.act(row, "approve", pickup_instructions="x", return_instructions="x")

    def test_cancel_immediate_reason_snapshot_seen_and_role_deadlines(self):
        row = self.reserve()
        row = services.cancel(self.credential, row.id, row.revision, self.reason.pk)
        self.assertEqual(row.status, "canceled")
        self.assertFalse(availability.get_commitments(self.car).periods)
        self.assertIsNone(row.seen_at)
        self.reason.text = "Changed label"
        self.reason.save()
        row = self.act(row, "seen")
        self.assertIsNotNone(row.seen_at)
        self.assertEqual(row.cancellation_reason, "Other")
        row = self.reserve()
        issue_credential(self.owner, "mobile")
        owner_credential = self.owner.logincredential_set.get()
        with patch("django.utils.timezone.now", return_value=row.pickup_at - timedelta(hours=2)):
            with self.assertRaises(APIException):
                services.cancel(owner_credential, row.id, row.revision, self.reason.pk)
        with patch("django.utils.timezone.now", return_value=row.pickup_at):
            with self.assertRaises(APIException):
                services.cancel(self.credential, row.id, row.revision, self.reason.pk)

    def test_collected_cancellation_retains_block_and_return_uses_actual_gap(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(hours=1)):
            row = self.act(row, "collected")
            row = self.act(row, "cancel", reason_id=self.reason.pk)
            self.assertTrue(availability.get_commitments(self.car).not_returned)
            row = self.act(row, "return", actual_return_at=row.pickup_at + timedelta(minutes=30))
            self.assertEqual(row.status, "canceled")
            self.assertFalse(availability.get_commitments(self.car).not_returned)
            self.assertEqual(row.total, 700)
            self.assertEqual(row.gap_ends_at, row.actual_return_at + timedelta(hours=12))

    def test_overdue_block_unknown_pickup_and_no_pickup_resolution(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.return_at + timedelta(minutes=1)):
            self.assertTrue(availability.get_commitments(self.car).not_returned)
            row = self.act(row, "not_collected")
            row = self.act(row, "cancel", reason_id=self.reason.pk)
            self.assertFalse(availability.get_commitments(self.car).not_returned)
            self.assertFalse(availability.get_commitments(self.car).periods)

    def test_extension_recalculates_from_current_total_and_no_overlap(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(hours=1)):
            row = self.act(row, "collected")
            row = self.act(row, "extend", days=8, total=Decimal("750"))
            row = self.act(row, "extend", days=9)
            self.assertEqual(row.total, Decimal("843.75"))
            self.assertEqual(row.original_total, 700)
        self.pickup = row.return_at + timedelta(days=1)
        following = self.reserve()
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(hours=1)):
            with self.assertRaises(APIException):
                self.act(row, "extend", days=11)
            following = self.act(following, "cancel", reason_id=self.reason.pk)
            row = self.act(row, "extend", days=11)
            self.assertEqual(row.days, 11)

    def test_email_off_failed_retry_and_stale_revision(self):
        config, _ = ReservationSettings.objects.get_or_create(pk=1)
        config.email_approved = False
        config.save()
        row = self.approve(self.reserve())
        self.assertFalse(ReservationEmail.objects.exists())
        with self.assertRaises(services.Conflict):
            services.admin_action(
                self.admin, row.id, row.revision - 1, "cancel", reason_id=self.reason.pk
            )
        self.act(row, "cancel", reason_id=self.reason.pk)
        item = ReservationEmail.objects.get()
        from .notifications import deliver

        with patch(
            "reservations.notifications.send_mail",
            side_effect=RuntimeError("private provider error"),
        ):
            deliver(item.pk)
        item.refresh_from_db()
        self.assertEqual(item.state, "failed")
        deliver(item.pk)
        deliver(item.pk)
        item.refresh_from_db()
        self.assertEqual((item.state, item.attempts), ("sent", 2))

    def test_admin_queues_and_permissions(self):
        row = self.reserve()
        self.client.force_login(self.admin)
        response = self.client.get(f"/admin/reservations/reservation/{row.id}/manage/")
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Total:")
        self.assertContains(response, "Scheduled return:")
        self.assertNotContains(response, 'name="actual_return_at"')
        self.assertEqual(
            self.client.get("/admin/reservations/reservation/?queue=pending").status_code, 200
        )
        staff = get_user_model().objects.create_user(username="unprivileged", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(
            self.client.get(f"/admin/reservations/reservation/{row.id}/manage/").status_code, 403
        )

    def test_roles_inactive_reasons_and_empty_other_explanation(self):
        row = self.reserve()
        reason = CancellationReason.objects.create(text="Admin only", renter=False, owner=False)
        response = self.api.get(f"/api/v1/reservations/{row.id}/")
        self.assertNotIn(reason.pk, [item["id"] for item in response.data["cancellation_reasons"]])
        payload = {
            "account_id": str(self.renter.pk),
            "revision": row.revision,
            "reason_id": reason.pk,
        }
        self.assertEqual(
            self.api.post(
                f"/api/v1/reservations/{row.id}/cancel/", payload, format="json"
            ).status_code,
            404,
        )
        self.assertEqual(
            self.api.post(
                f"/api/v1/reservations/{row.id}/cancel/", {"revision": 1}, format="json"
            ).status_code,
            400,
        )
        self.reason.active = False
        self.reason.save()
        payload["reason_id"] = self.reason.pk
        self.assertEqual(
            self.api.post(
                f"/api/v1/reservations/{row.id}/cancel/", payload, format="json"
            ).status_code,
            404,
        )

    def test_gap_snapshot_live_grace_and_schedule_protection(self):
        row = self.reserve()
        gap = availability.get_policy()
        gap.gap_hours = 36
        gap.save()
        row.refresh_from_db()
        self.assertEqual(row.gap_hours, 12)
        issue_credential(self.owner, "mobile")
        with self.assertRaises(APIException):
            availability.save_schedule(
                self.owner.logincredential_set.get(),
                self.car.pk,
                self.car.revision,
                "every_day",
                [],
                [row.pickup_at.date()],
            )
        self.car.refresh_from_db()
        self.assertEqual(self.car.revision, 1)
        config, _ = ReservationSettings.objects.get_or_create(pk=1)
        row = self.approve(row)
        with patch("django.utils.timezone.now", return_value=row.return_at + timedelta(hours=7)):
            self.assertTrue(any("cutoff" in flag for flag in services.review_flags(row)))
            config.return_grace_hours = 10
            config.save()
            self.assertFalse(any("cutoff" in flag for flag in services.review_flags(row)))
            self.assertTrue(row.blocks_car)

    def test_owner_exact_cutoff_and_admin_collected_cancel(self):
        row = self.approve(self.reserve())
        issue_credential(self.owner, "mobile")
        with patch("django.utils.timezone.now", return_value=row.pickup_at - timedelta(hours=3)):
            row = services.cancel(
                self.owner.logincredential_set.get(), row.id, row.revision, self.reason.pk
            )
            self.assertEqual(row.canceled_role, "owner")
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(minutes=1)):
            row = self.act(row, "collected")
            with self.assertRaises(APIException):
                services.cancel(self.credential, row.id, row.revision, self.reason.pk)
            row = self.act(row, "cancel", reason_id=self.reason.pk)
            self.assertTrue(row.return_outstanding)

    def test_price_change_self_booking_paused_and_account_switch(self):
        with self.assertRaises(services.Conflict):
            self.reserve(expected_total=Decimal("699"))
        with self.assertRaises(APIException):
            self.reserve(account_id=self.owner.pk)
        issue_credential(self.owner, "mobile")
        with self.assertRaises(APIException):
            services.create(
                self.owner.logincredential_set.get(), self.data(account_id=self.owner.pk)
            )
        self.car.is_paused = True
        self.car.save()
        with self.assertRaises(services.Conflict):
            self.reserve()

    def test_overdue_pending_no_expiry_and_inactive_account_flag(self):
        row = self.reserve()
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(minutes=1)):
            with self.assertRaises(APIException):
                self.approve(row)
            self.assertEqual(len(services.commitments(self.car).periods), 1)
            self.assertTrue(any("Overdue" in flag for flag in services.review_flags(row)))
        self.renter.state = "inactive"
        self.renter.save()
        with self.assertRaises(APIException):
            self.approve(row)
        row = Reservation.objects.select_related("renter__user", "listing__owner__user").get(
            pk=row.pk
        )
        self.assertTrue(any("inactive" in flag for flag in services.review_flags(row)))
        self.assertEqual(row.status, "pending")

    def test_late_return_no_auto_charge_and_future_conflict_flag(self):
        row = self.approve(self.reserve())
        self.pickup = row.return_at + timedelta(hours=24)
        following = self.reserve()
        with patch("django.utils.timezone.now", return_value=row.return_at + timedelta(hours=30)):
            row = self.act(row, "return", actual_return_at=row.return_at + timedelta(hours=25))
            self.assertEqual(row.total, 700)
            self.assertTrue(any("affects" in flag for flag in services.review_flags(following)))
            with self.assertRaises(APIException):
                self.act(row, "cancel", reason_id=self.reason.pk)
        following.refresh_from_db()
        self.assertEqual(following.status, "pending")

    def test_admin_form_return_local_time_and_total_adjustment(self):
        row = self.approve(self.reserve())
        actual = row.return_at + timedelta(hours=1)
        with patch("django.utils.timezone.now", return_value=actual):
            self.client.force_login(self.admin)
            response = self.client.post(
                f"/admin/reservations/reservation/{row.id}/manage/",
                {
                    "revision": row.revision,
                    "action": "return",
                    "total": "750.00",
                    "actual_return_at": actual.astimezone(availability.ETHIOPIA).strftime(
                        "%Y-%m-%dT%H:%M"
                    ),
                },
            )
            self.assertEqual(response.status_code, 302)
            self.assertEqual(response.url, f"/admin/reservations/reservation/{row.id}/manage/")
        row.refresh_from_db()
        self.assertEqual(row.actual_return_at, actual)
        self.assertEqual(row.total, 750)
        self.assertEqual(row.status, "completed")

    @override_settings(ACCOUNT_EMAIL_ENABLED=False)
    def test_deployment_disabled_mail_remains_pending(self):
        self.approve(self.reserve())
        from .notifications import deliver

        item = ReservationEmail.objects.get()
        deliver(item.pk)
        item.refresh_from_db()
        self.assertEqual((item.state, item.attempts), ("pending", 0))


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class ConcurrentReservationTests(Fixtures, TransactionTestCase):
    def test_identical_concurrent_request_is_created_once(self):
        data = self.data()
        barrier = Barrier(2)

        def worker(_):
            try:
                barrier.wait(timeout=10)
                return services.create(self.credential, data).pk
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            ids = list(pool.map(worker, range(2)))
        self.assertEqual(ids[0], ids[1])
        self.assertEqual(Reservation.objects.count(), 1)

    def test_extension_racing_new_request_never_overlaps(self):
        row = self.approve(self.reserve())
        with patch("django.utils.timezone.now", return_value=row.pickup_at + timedelta(hours=1)):
            row = self.act(row, "collected")
            self.pickup = row.return_at + timedelta(hours=12)
            data = self.data()
            barrier = Barrier(2)

            def worker(action):
                try:
                    barrier.wait(timeout=10)
                    if action == "extend":
                        services.admin_action(self.admin, row.id, row.revision, "extend", days=8)
                    else:
                        services.create(self.credential, data)
                    return "success"
                except services.Conflict:
                    return "conflict"
                finally:
                    connections.close_all()

            with ThreadPoolExecutor(max_workers=2) as pool:
                outcomes = list(pool.map(worker, ["extend", "request"]))
            self.assertCountEqual(outcomes, ["success", "conflict"])

    def test_two_renters_only_one_wins(self):
        other = account_for("concurrent-renter")
        issue_credential(other, "mobile")
        barrier = Barrier(2)

        def worker(credential):
            try:
                barrier.wait(timeout=10)
                services.create(credential, self.data(account_id=credential.account_id))
                return "created"
            except services.Conflict:
                return "conflict"
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as pool:
            outcomes = list(pool.map(worker, [self.credential, other.logincredential_set.get()]))
        self.assertCountEqual(outcomes, ["created", "conflict"])
        self.assertEqual(Reservation.objects.count(), 1)
