from datetime import date, datetime
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import TestCase, override_settings
from django.urls import reverse
from rest_framework.exceptions import ValidationError
from rest_framework.test import APIClient

from accounts.services import issue_credential

from . import availability as av
from . import services
from .models import AvailabilityPolicy, AvailabilitySchedule, VehicleListing
from .tests import account_for, photo_fixture, vehicle_data


def at(day, hour=12, minute=0):
    # 2030-01-04 is Friday. Explicit Ethiopia timezone, independent of test host.
    return datetime(2030, 1, day, hour, minute, tzinfo=av.ETHIOPIA)


def check(schedule=None, pickup=None, days=1, with_driver=True, gap=12, **kwargs):
    return av.evaluate(
        schedule or av.Schedule(), pickup or at(4), days, with_driver, gap, now=at(1), **kwargs
    )


class AvailabilityRulesTests(TestCase):
    def codes(self, result):
        return {item["code"] for item in result["reasons"]}

    def test_every_day_and_exact_duration(self):
        result = check(days=3)
        self.assertTrue(result["available"])
        self.assertEqual(result["return_at"], at(7))
        self.assertEqual(result["gap_ends_at"], at(8, 0))
        self.assertFalse(result["reservation_checks_integrated"])
        for days in (0, 1.5, 367, True):
            with self.assertRaises(ValidationError):
                check(days=days)
        with self.assertRaises(ValidationError):
            check(pickup=at(4).replace(tzinfo=None))

    def test_selected_weekdays_checks_entire_interval_and_midnight_boundary(self):
        weekend_days = av.Schedule("selected_days", (5, 6))
        self.assertTrue(check(weekend_days, pickup=at(5, 0), days=2)["available"])
        self.assertIn("outside_schedule", self.codes(check(weekend_days, pickup=at(5, 1), days=2)))
        self.assertIn("outside_schedule", self.codes(check(weekend_days, pickup=at(4, 23))))

    def test_weekend_friday_evening_and_end_of_sunday(self):
        schedule = av.Schedule("weekends")
        self.assertTrue(check(schedule, pickup=at(4, 18), days=2)["available"])
        self.assertFalse(check(schedule, pickup=at(4, 17, 59), days=2)["available"])
        self.assertTrue(check(schedule, pickup=at(5, 0), days=2)["available"])
        self.assertFalse(check(schedule, pickup=at(5, 0, 1), days=2)["available"])
        self.assertTrue(check(schedule, pickup=at(4, 21), days=2, with_driver=False)["available"])
        self.assertIn(
            "weekend_return_hours",
            self.codes(check(schedule, pickup=at(4, 22), days=2, with_driver=False)),
        )

    def test_return_hours_and_warning_boundaries(self):
        for hour, minute, allowed, warning in (
            (5, 59, False, True),
            (6, 0, True, False),
            (20, 0, True, False),
            (20, 1, True, True),
            (22, 0, True, True),
            (22, 1, False, True),
        ):
            with self.subTest(hour=hour, minute=minute):
                result = check(pickup=at(4, hour, minute), with_driver=False)
                self.assertEqual(result["available"], allowed)
                self.assertEqual(bool(result["warnings"]), warning)
                self.assertTrue(check(pickup=at(4, hour, minute))["available"])

    def test_dates_are_in_ethiopia_not_request_offset(self):
        # 15:00 UTC Friday = 18:00 Ethiopia; 14:59 UTC is outside weekend window.
        self.assertTrue(
            check(
                av.Schedule("weekends"), pickup=datetime.fromisoformat("2030-01-04T15:00:00+00:00")
            )["available"]
        )
        self.assertFalse(
            check(
                av.Schedule("weekends"), pickup=datetime.fromisoformat("2030-01-04T14:59:00+00:00")
            )["available"]
        )

    def test_date_blocks_and_gap_can_extend_outside_schedule(self):
        schedule = av.Schedule("selected_days", (5, 6), frozenset({date(2030, 1, 7)}))
        self.assertTrue(check(schedule, pickup=at(5, 0), days=2)["available"])
        self.assertIn("date_blocked", self.codes(check(schedule, pickup=at(5, 1), days=2)))
        blocked_middle = av.Schedule(blocked_dates=frozenset({date(2030, 1, 5)}))
        self.assertFalse(check(blocked_middle, pickup=at(4), days=3)["available"])

    def test_gap_overlap_in_both_directions_and_exact_touch(self):
        prior = av.OccupiedPeriod(at(3), at(4), 12)
        commitments = av.Commitments((prior,), integrated=True)
        self.assertTrue(check(pickup=at(5, 0), commitments=commitments)["available"])
        self.assertFalse(check(pickup=at(4, 23, 59), commitments=commitments)["available"])
        future = av.Commitments((av.OccupiedPeriod(at(6, 0), at(7, 0), 24),), integrated=True)
        self.assertTrue(check(pickup=at(4), commitments=future)["available"])
        self.assertFalse(check(pickup=at(4, 12, 1), commitments=future)["available"])
        # Existing period keeps 12h even when the new candidate uses a larger policy gap.
        self.assertTrue(check(pickup=at(5, 0), gap=24, commitments=commitments)["available"])

    def test_nonreturn_and_schedule_protection_hooks(self):
        self.assertIn(
            "not_returned", self.codes(check(commitments=av.Commitments(not_returned=True)))
        )
        period = av.OccupiedPeriod(at(4, 18), at(6, 18), 12)
        av.protect_commitments(av.Schedule("weekends"), av.Commitments((period,)))
        with self.assertRaises(ValidationError):
            av.protect_commitments(av.Schedule("selected_days", (5, 6)), av.Commitments((period,)))
        with self.assertRaises(ValueError):
            av.OccupiedPeriod(at(5), at(4), 12)

    def test_weekend_edit_preserves_existing_driver_return_rules(self):
        period = av.OccupiedPeriod(at(5, 22), at(6, 22), 12, with_driver=False)
        av.protect_commitments(av.Schedule(), av.Commitments((period,)))
        with self.assertRaises(ValidationError):
            av.protect_commitments(av.Schedule("weekends"), av.Commitments((period,)))
        with_driver = av.OccupiedPeriod(at(5, 22), at(6, 22), 12, with_driver=True)
        av.protect_commitments(av.Schedule("weekends"), av.Commitments((with_driver,)))


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class AvailabilityAPITests(TestCase):
    def setUp(self):
        self.owner = account_for("availability-owner")
        self.token = issue_credential(self.owner, "mobile")
        self.credential = self.owner.logincredential_set.get()
        self.car = services.create_listing(
            self.credential, vehicle_data(price_without_driver="1200")
        )
        self.api = APIClient()
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        self.url = reverse("vehicle-availability", args=[self.car.pk])
        self.check_url = reverse("vehicle-availability-check", args=[self.car.pk])
        self.admin_user = get_user_model().objects.create_superuser(
            username="gap-admin", password="test-only"
        )

    def payload(self, **kwargs):
        return {
            "revision": self.car.revision,
            "mode": "selected_days",
            "weekdays": [0, 1],
            "blocked_dates": ["2030-01-07"],
            **kwargs,
        }

    def test_default_save_read_audit_and_revision_no_reapproval(self):
        photo_fixture(self.car)
        self.car = services.owner_transition(self.credential, self.car.pk, 1, "submit")
        self.car = services.admin_change(
            self.admin_user, self.car.pk, self.car.revision, {}, "approve"
        )
        response = self.api.get(self.url)
        self.assertEqual(response.data["mode"], "every_day")
        self.assertEqual(response.data["gap_hours"], 12)
        self.assertFalse(AvailabilitySchedule.objects.filter(listing=self.car).exists())
        self.assertEqual(response["Cache-Control"], "no-store")
        saved = self.api.put(self.url, self.payload(), format="json")
        self.assertEqual(saved.status_code, 200)
        self.assertEqual(saved.data["revision"], self.car.revision + 1)
        self.car.refresh_from_db()
        self.assertEqual(self.car.status, "approved")
        self.assertTrue(VehicleListing.objects.public().filter(pk=self.car.pk).exists())
        self.assertEqual(self.car.events.latest("created_at").action, "availability_updated")
        no_op = self.api.put(self.url, self.payload(), format="json")
        self.assertEqual(no_op.data["revision"], self.car.revision)
        cleared = self.api.put(
            self.url, self.payload(mode="every_day", weekdays=[], blocked_dates=[]), format="json"
        )
        self.assertEqual(cleared.status_code, 200)
        self.assertFalse(self.car.date_blocks.exists())

    def test_missing_invalid_extra_fields_and_stale_save_preserve_data(self):
        for changes in (
            {"mode": "unknown"},
            {"weekdays": []},
            {"weekdays": [0, 0]},
            {"weekdays": [7]},
            {"blocked_dates": ["invalid"]},
            {"mode": "every_day"},
            {"is_paused": True},
        ):
            self.assertEqual(
                self.api.put(self.url, self.payload(**changes), format="json").status_code, 400
            )
        for missing in ("revision", "weekdays", "mode", "blocked_dates"):
            data = self.payload()
            data.pop(missing)
            self.assertEqual(self.api.put(self.url, data, format="json").status_code, 400)
        self.assertEqual(self.api.put(self.url, self.payload(), format="json").status_code, 200)
        self.assertEqual(
            self.api.put(self.url, self.payload(blocked_dates=[]), format="json").status_code, 409
        )
        self.assertEqual(self.car.date_blocks.count(), 1)

    def test_owner_isolation_suspension_and_cookie_csrf(self):
        other = account_for("availability-other")
        token = issue_credential(other, "mobile")
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(self.api.get(self.url).status_code, 404)
        self.assertEqual(self.api.put(self.url, self.payload(), format="json").status_code, 404)
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        self.car = services.admin_change(
            self.admin_user, self.car.pk, self.car.revision, {}, "suspend", "test"
        )
        self.assertEqual(self.api.put(self.url, self.payload(), format="json").status_code, 403)
        web = APIClient(enforce_csrf_checks=True)
        from django.conf import settings

        web.cookies[settings.ACCOUNT_COOKIE_NAME] = issue_credential(self.owner, "web")
        self.assertEqual(web.put(self.url, self.payload(), format="json").status_code, 403)
        self.api.credentials()
        self.assertEqual(self.api.get(self.url).status_code, 401)

    def test_preview_rules_private_and_no_writes(self):
        payload = {"pickup_at": "2030-01-04T18:00:00+03:00", "days": 2, "with_driver": False}
        response = self.api.post(self.check_url, payload, format="json")
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["available"])
        photo_fixture(self.car)
        self.car = services.owner_transition(self.credential, self.car.pk, 1, "submit")
        self.car = services.admin_change(
            self.admin_user, self.car.pk, self.car.revision, {}, "approve"
        )
        events = self.car.events.count()
        response = self.api.post(self.check_url, payload, format="json")
        self.assertTrue(response.data["available"])
        self.assertEqual(response.data["return_at"], "2030-01-06T18:00:00+03:00")
        self.assertEqual(response.data["gap_ends_at"], "2030-01-07T06:00:00+03:00")
        self.assertFalse(response.data["reservation_checks_integrated"])
        self.assertEqual(self.car.events.count(), events)
        for value in ("2030-01-04T18:00:00", "invalid"):
            self.assertEqual(
                self.api.post(
                    self.check_url, {**payload, "pickup_at": value}, format="json"
                ).status_code,
                400,
            )

    def test_future_commitment_adapter_protects_schedule(self):
        commitments = av.Commitments((av.OccupiedPeriod(at(4), at(5), 12),), integrated=True)
        with patch("vehicles.availability.get_commitments", return_value=commitments):
            self.assertEqual(self.api.put(self.url, self.payload(), format="json").status_code, 400)
        self.assertFalse(AvailabilitySchedule.objects.filter(listing=self.car).exists())

    def test_admin_gap_setting_permissions_validation_and_stale_protection(self):
        policy, _ = AvailabilityPolicy.objects.get_or_create(pk=1)
        url = reverse("admin:vehicles_availabilitypolicy_change", args=[1])
        self.client.force_login(self.admin_user)
        self.assertContains(self.client.get(url), "Gap hours")
        response = self.client.post(
            url, {"gap_hours": 24, "expected_revision": policy.revision, "_save": "Save"}
        )
        self.assertEqual(response.status_code, 302)
        policy.refresh_from_db()
        self.assertEqual(policy.gap_hours, 24)
        response = self.client.post(url, {"gap_hours": 48, "expected_revision": 1, "_save": "Save"})
        self.assertContains(response, "changed in another session")
        policy.refresh_from_db()
        self.assertEqual(policy.gap_hours, 24)
        self.assertEqual(self.api.get(self.url).data["gap_hours"], 24)
        viewer = get_user_model().objects.create_user(username="gap-viewer", is_staff=True)
        viewer.user_permissions.add(Permission.objects.get(codename="view_availabilitypolicy"))
        self.client.force_login(viewer)
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(
            self.client.post(url, {"gap_hours": 0, "expected_revision": 2}).status_code, 403
        )
