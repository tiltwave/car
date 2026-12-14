from datetime import datetime, timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib import admin
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models.deletion import ProtectedError
from django.test import RequestFactory, TestCase, override_settings
from django.urls import reverse
from rest_framework.test import APIClient

from . import availability, discovery
from .discovery_admin import NeighborhoodAdmin, ZoneForm
from .models import (
    AvailabilityDateBlock,
    AvailabilitySchedule,
    ListingPromotion,
    Neighborhood,
    SearchPolicy,
    VehicleListing,
    Zone,
)
from .tests import account_for, photo_fixture, vehicle_data

ROOT = "/api/v1/vehicles/search/"


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class DiscoveryTests(TestCase):
    def setUp(self):
        self.owner = account_for("search-owner")
        self.staff = get_user_model().objects.create_superuser(
            username="search-admin", password="test-only"
        )
        self.api = APIClient()
        self.zone = Zone.objects.first() or Zone.objects.create()
        self.other_zone = Zone.objects.create()
        self.bole = Neighborhood.objects.create(name="Bole", zone=self.zone)
        self.atlas = Neighborhood.objects.create(name="Atlas", zone=self.zone)
        self.other = Neighborhood.objects.create(name="Other", zone=self.other_zone)
        SearchPolicy.objects.update_or_create(pk=1, defaults={"default_neighborhood": self.bole})
        self.pickup = (
            availability.timezone.now().astimezone(availability.ETHIOPIA) + timedelta(days=10)
        ).date()
        self.params = {
            "pickup_date": self.pickup.isoformat(),
            "return_date": (self.pickup + timedelta(days=2)).isoformat(),
        }

    def car(self, **overrides):
        data = vehicle_data(
            **{
                "neighborhood": "Bole",
                "price_without_driver": 1000,
                "status": "approved",
                **overrides,
            }
        )
        car = VehicleListing.objects.create(owner=self.owner, **data)
        photo_fixture(car)
        return car

    def results(self, **params):
        response = self.api.get(ROOT, {**self.params, **params})
        self.assertEqual(response.status_code, 200, response.data)
        return response.data

    def test_details_summary_matches_search_and_is_read_only(self):
        car = self.car(offers_with_driver=True, price_with_driver=1500)
        url = f"/api/v1/vehicles/{car.pk}/rental-summary/"
        for driver in ("any", "with_driver", "without_driver"):
            response = self.api.get(url, {**self.params, "driver": driver})
            self.assertEqual(response.status_code, 200, response.data)
            row = self.results(driver=driver)["results"][0]
            for key in ("total_with_driver", "total_without_driver"):
                self.assertEqual(response.data[key], row[key])
            self.assertTrue(response.data["available"])
            self.assertEqual(response.data["rental"]["return_time"], "09:00")
            self.assertEqual(response.data["rental"]["days"], 2)
            self.assertTrue(response.data["reservation_checks_integrated"])
            self.assertEqual(response["Cache-Control"], "no-store")
        self.assertEqual(self.api.post(url, {}).status_code, 405)
        car.refresh_from_db()
        self.assertEqual(car.revision, 1)

    def test_details_unavailable_dates_and_driver_do_not_hide_public_car(self):
        car = self.car(offers_with_driver=True, price_with_driver=1500)
        url = f"/api/v1/vehicles/{car.pk}/rental-summary/"
        late = self.api.get(url, {**self.params, "pickup_time": "23:00"})
        self.assertIsNone(late.data["total_without_driver"])
        self.assertEqual(late.data["total_with_driver"], "3000.00")
        AvailabilityDateBlock.objects.create(listing=car, date=self.pickup)
        response = self.api.get(url, self.params)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["available"])
        self.assertIsNone(response.data["total_with_driver"])
        self.assertIsNone(response.data["total_without_driver"])
        self.assertEqual(self.api.get(f"/api/v1/vehicles/{car.pk}/").status_code, 200)

    def test_details_visibility_and_validation(self):
        for data in ({"status": "pending"}, {"is_paused": True}, {"status": "suspended"}):
            car = self.car(**data)
            self.assertEqual(
                self.api.get(f"/api/v1/vehicles/{car.pk}/rental-summary/", self.params).status_code,
                404,
            )
        car = self.car()
        url = f"/api/v1/vehicles/{car.pk}/rental-summary/"
        for invalid in (
            {"return_date": self.params["pickup_date"]},
            {"pickup_date": "2000-01-01"},
            {"pickup_time": "09:00:01"},
            {"driver": "invalid"},
            {"price": "1"},
        ):
            self.assertEqual(self.api.get(url, {**self.params, **invalid}).status_code, 400)
        default = self.api.get(url)
        self.assertEqual(default.status_code, 200)
        self.assertEqual(default.data["rental"]["days"], 1)
        self.owner.state = "inactive"
        self.owner.save()
        self.assertEqual(self.api.get(url, self.params).status_code, 404)

    def test_defaults_ethiopia_and_public_choices_hide_zones(self):
        now = datetime(2030, 1, 1, 22, tzinfo=availability.timezone.get_fixed_timezone(0))
        with patch("vehicles.discovery.timezone.now", return_value=now):
            response = self.api.get(ROOT + "options/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["defaults"]["pickup_date"], "2030-01-04")
        self.assertEqual(response.data["defaults"]["return_date"], "2030-01-05")
        self.assertEqual(response.data["defaults"]["pickup_time"], "09:00")
        self.assertEqual(response.data["defaults"]["neighborhood"], self.bole.pk)
        self.assertEqual(set(response.data["neighborhoods"][0]), {"id", "name"})
        self.assertNotIn("zone", str(response.data["neighborhoods"]).lower())

    def test_publication_privacy_and_no_booking_claim(self):
        visible = self.car()
        self.car(status="pending")
        self.car(is_paused=True)
        hidden = self.car()
        hidden.photos.update(listing=visible, is_cover=False)  # Metadata fixture, preserve rows.
        data = self.results()
        self.assertEqual(data["count"], 1)
        self.assertEqual(data["results"][0]["car"]["id"], str(visible.pk))
        public = str(data)
        for private in (
            "promotion",
            "zone_id",
            "email",
            "phone_number",
            "review_note",
            "revision",
            "price_score",
        ):
            self.assertNotIn(private, public)
        self.assertTrue(data["reservation_checks_integrated"])
        self.assertEqual(self.api.get(ROOT)["Cache-Control"], "no-store")

    def test_block_and_driver_specific_availability(self):
        self.car(offers_with_driver=True, price_with_driver=1500)
        blocked = self.car()
        AvailabilityDateBlock.objects.create(listing=blocked, date=self.pickup)
        data = self.results(pickup_time="23:00")
        self.assertEqual(data["count"], 1)
        row = data["results"][0]
        self.assertIsNone(row["total_without_driver"])
        self.assertEqual(row["total_with_driver"], "3000.00")
        self.assertEqual(self.results(pickup_time="23:00", driver="without_driver")["count"], 0)

    def test_weekdays_cover_entire_rental(self):
        car = self.car()
        AvailabilitySchedule.objects.create(
            listing=car, mode="selected_days", weekday_mask=1 << self.pickup.weekday()
        )
        self.assertEqual(self.results()["count"], 0)

    def test_any_totals_price_bounds_and_option_selection(self):
        self.car(offers_with_driver=True, price_with_driver=1500)
        row = self.results()["results"][0]
        self.assertEqual(row["ranking_total"], "2000.00")
        self.assertEqual(row["total_with_driver"], "3000.00")
        self.assertEqual(self.results(max_total="1999")["count"], 0)
        self.assertEqual(self.results(max_total="2500", driver="with_driver")["count"], 0)
        self.assertEqual(
            self.results(driver="with_driver")["results"][0]["ranking_total"], "3000.00"
        )
        self.assertEqual(self.results(min_total="2000", max_total="2000")["count"], 1)

    def test_weighted_rank_cheaper_same_zone_can_win(self):
        expensive = self.car(price_without_driver=3000)
        cheap = self.car(neighborhood="Atlas", price_without_driver=1000)
        data = self.results()
        self.assertEqual(data["results"][0]["car"]["id"], str(cheap.pk))
        self.assertEqual(data["results"][0]["location_match"], "same_area")
        ListingPromotion.objects.create(listing=expensive, bonus=30)
        self.assertEqual(self.results()["results"][0]["car"]["id"], str(expensive.pk))
        self.assertEqual(self.results(sort="price")["results"][0]["car"]["id"], str(cheap.pk))
        expensive.refresh_from_db()
        self.assertEqual(expensive.price_without_driver, Decimal("3000"))

    def test_promotion_never_bypasses_filters_or_publication(self):
        car = self.car(category="van", is_paused=True)
        ListingPromotion.objects.create(listing=car, bonus=30)
        self.assertEqual(self.results()["count"], 0)
        car.is_paused = False
        car.save()
        self.assertEqual(self.results(categories="sedan")["count"], 0)

    def test_each_vehicle_filter_and_newest_sort(self):
        old = self.car(model_year=2005)
        new = self.car(
            model_year=2025,
            category="suv",
            condition="fair",
            seats=7,
            transmission="manual",
            fuel_type="diesel",
        )
        for key, value in (
            ("categories", "suv,van"),
            ("conditions", "fair"),
            ("min_seats", 6),
            ("transmission", "manual"),
            ("fuel_types", "diesel"),
            ("min_year", 2020),
        ):
            with self.subTest(key=key):
                self.assertEqual(
                    [r["car"]["id"] for r in self.results(**{key: value})["results"]], [str(new.pk)]
                )
        ListingPromotion.objects.create(listing=old, bonus=30)
        self.assertEqual(self.results(sort="newest")["results"][0]["car"]["id"], str(new.pk))

    def test_location_matching_does_not_exclude_or_rewrite(self):
        exact = self.car(neighborhood=" bole ")
        self.car(neighborhood="Unknown name")
        self.car(neighborhood="Other")
        data = self.results()
        self.assertEqual(data["count"], 3)
        self.assertEqual(data["results"][0]["location_match"], "same_neighborhood")
        exact.refresh_from_db()
        self.assertEqual(exact.neighborhood, " bole ")
        self.assertIsNone(exact.managed_neighborhood_id)

    def test_inactive_hidden_from_new_choices_but_existing_cars_retained(self):
        self.car(neighborhood="Atlas", managed_neighborhood=self.atlas)
        self.atlas.is_active = False
        self.atlas.full_clean()
        self.atlas.save()
        self.assertEqual(self.results()["count"], 1)
        self.assertEqual(self.api.get(ROOT, {"neighborhood": self.atlas.pk}).status_code, 400)
        choices = self.api.get(ROOT + "options/").data["neighborhoods"]
        self.assertNotIn(self.atlas.pk, [n["id"] for n in choices])
        with self.assertRaises(ProtectedError):
            self.atlas.delete()

    def test_default_cannot_be_disabled_and_zone_requires_move(self):
        self.bole.is_active = False
        with self.assertRaises(ValidationError):
            self.bole.full_clean()
        form = ZoneForm(data={"is_active": False}, instance=self.zone)
        self.assertFalse(form.is_valid())
        with self.assertRaises(ProtectedError):
            self.zone.delete()
        self.bole.is_active = True
        self.bole.zone = Zone.objects.create(is_active=False)
        with self.assertRaises(ValidationError):
            self.bole.full_clean()

    def test_unused_delete_legacy_use_prevents_admin_delete(self):
        request = RequestFactory().get("/")
        request.user = self.staff
        model_admin = NeighborhoodAdmin(Neighborhood, admin.site)
        self.assertTrue(model_admin.has_delete_permission(request, self.atlas))
        self.car(neighborhood="Atlas")
        self.assertFalse(model_admin.has_delete_permission(request, self.atlas))
        self.other.delete()

    def test_duplicate_names_and_bonus_bounds_and_weights(self):
        with self.assertRaises(IntegrityError), transaction.atomic():
            Neighborhood.objects.create(name=" bole ", zone=self.zone)
        car = self.car()
        with self.assertRaises(ValidationError):
            ListingPromotion(listing=car, bonus=31).full_clean()
        with self.assertRaises(IntegrityError), transaction.atomic():
            ListingPromotion.objects.create(listing=car, bonus=31)
        policy = discovery.search_policy()
        policy.price_weight = 80
        with self.assertRaises(ValidationError):
            policy.full_clean()

    def test_invalid_inputs(self):
        for extra in (
            {"page": 0},
            {"driver": "yes"},
            {"categories": "boat"},
            {"min_total": "5", "max_total": "2"},
            {"pickup_date": "bad"},
            {"pickup_date": "2000-01-01"},
            {"return_date": self.pickup.isoformat()},
            {"return_date": "9999-12-31"},
            {"pickup_time": "09:00:01"},
            {"min_seats": 0},
            {"neighborhood": 999999},
        ):
            with self.subTest(extra=extra):
                self.assertEqual(self.api.get(ROOT, {**self.params, **extra}).status_code, 400)

    def test_stable_pagination(self):
        for _ in range(21):
            self.car()
        first = self.results()
        second = self.results(page=2)
        self.assertEqual(first["count"], 21)
        self.assertEqual(len(first["results"]), 20)
        self.assertEqual(len(second["results"]), 1)
        self.assertNotIn(
            second["results"][0]["car"]["id"], [r["car"]["id"] for r in first["results"]]
        )
        self.assertEqual(first, self.results())

    def test_admin_preview_is_read_only_and_permission_protected(self):
        self.car()
        url = reverse("admin:vehicle-ranking-preview")
        self.assertEqual(self.client.get(url).status_code, 302)
        self.client.force_login(self.staff)
        response = self.client.get(
            url,
            {
                **self.params,
                "driver": "any",
                "location_weight": 0,
                "price_weight": 100,
                "condition_weight": 0,
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "100.00")
        self.assertEqual(SearchPolicy.objects.get(pk=1).location_weight, 50)
        self.assertEqual(ListingPromotion.objects.count(), 0)

    def test_commitment_adapter_used_for_search(self):
        self.car()
        with patch(
            "vehicles.availability.get_commitments",
            return_value=availability.Commitments(not_returned=True, integrated=True),
        ):
            self.assertEqual(self.results()["count"], 0)

    def test_admin_promotion_save_audits_and_advances_listing_revision(self):
        car = self.car()
        before = car.revision
        self.client.force_login(self.staff)
        url = reverse("admin:vehicles_listingpromotion_add")
        response = self.client.post(url, {"listing": str(car.pk), "bonus": 30, "_save": "Save"})
        self.assertEqual(response.status_code, 302)
        car.refresh_from_db()
        self.assertEqual(car.revision, before + 1)
        self.assertEqual(car.promotion.bonus, 30)
        event = car.events.get(action="promotion_updated")
        self.assertEqual(event.changes, {"promotion_bonus": {"from": 0, "to": 30}})
        self.assertEqual(event.actor, self.staff)
        change = reverse("admin:vehicles_listingpromotion_change", args=[car.promotion.pk])
        self.assertEqual(self.client.post(change, {"bonus": 31}).status_code, 200)
        car.promotion.refresh_from_db()
        self.assertEqual(car.promotion.bonus, 30)

    def test_preview_permission_and_customer_cannot_promote(self):
        car = self.car()
        self.owner.user.is_staff = True
        self.owner.user.save(update_fields=["is_staff"])
        self.client.force_login(self.owner.user)
        self.assertEqual(self.client.get(reverse("admin:vehicle-ranking-preview")).status_code, 403)
        self.assertEqual(
            self.client.post(
                reverse("admin:vehicles_listingpromotion_add"),
                {"listing": str(car.pk), "bonus": 30},
            ).status_code,
            403,
        )
        self.assertFalse(ListingPromotion.objects.exists())
