from decimal import Decimal
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import IntegrityError, transaction
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.test import APIClient

from accounts.models import Account
from accounts.services import issue_credential, set_state

from . import services
from .models import ListingEvent, PhotoObject, SuggestedRate, VehicleListing, VehiclePhoto

ROOT = "/api/v1/vehicles/"


def account_for(username):
    user = get_user_model().objects.create_user(username=username)
    return Account.objects.create(
        user=user,
        name=username,
        email=f"{username}@example.test",
        email_verified=True,
        phone_number="+251912345678",
        whatsapp_number="+12025550123",
    )


def vehicle_data(**extra):
    return {
        "make": "Toyota",
        "model": "Corolla",
        "model_year": 2020,
        "category": "sedan",
        "condition": "good",
        "seats": 5,
        "transmission": "automatic",
        "fuel_type": "petrol",
        "city": "Addis Ababa",
        "neighborhood": "ቦሌ / Bole",
        "offers_without_driver": True,
        "offers_with_driver": False,
        **extra,
    }


def photo_fixture(listing):
    """Metadata fixture for lifecycle-only tests; no external storage writes."""
    return VehiclePhoto.objects.create(
        listing=listing,
        stored_object=PhotoObject.objects.create(state="live"),
        uploaded_by=listing.owner.user,
        width=1200,
        height=800,
        byte_size=100,
        is_cover=not listing.photos.exists(),
    )


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class VehicleTests(TestCase):
    def setUp(self):
        self.owner = account_for("owner")
        self.other = account_for("other")
        self.raw = issue_credential(self.owner, "mobile")
        self.credential = self.owner.logincredential_set.get()
        self.api = APIClient()
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {self.raw}")
        self.public = APIClient()
        self.admin_user = get_user_model().objects.create_superuser(
            username="vehicle-admin", email="admin@example.test", password="test-only"
        )

    def create(self, **extra):
        response = self.api.post(ROOT + "mine/", vehicle_data(**extra), format="json")
        self.assertEqual(response.status_code, 201, response.data)
        listing = VehicleListing.objects.get(pk=response.data["id"])
        photo_fixture(listing)
        return listing

    def owner_url(self, listing):
        return f"{ROOT}mine/{listing.pk}/"

    def action(self, listing, action, **extra):
        response = self.api.post(
            f"{self.owner_url(listing)}{action}/",
            {"revision": listing.revision, **extra},
            format="json",
        )
        listing.refresh_from_db()
        return response

    def approved(self, **extra):
        listing = self.create(price_without_driver="1200.00", **extra)
        self.assertEqual(self.action(listing, "submit").status_code, 200)
        return services.admin_change(self.admin_user, listing.pk, listing.revision, {}, "approve")

    def assert_hidden(self, listing):
        self.assertEqual(self.public.get(f"{ROOT}{listing.pk}/").status_code, 404)
        self.assertEqual(self.public.get(ROOT).data["count"], 0)
        self.assertEqual(self.public.get(f"{ROOT}owners/{self.owner.pk}/").data["count"], 0)

    def test_create_draft_without_prices_or_phone(self):
        self.owner.phone_number = ""
        self.owner.save(update_fields=["phone_number"])
        listing = self.create()
        self.assertEqual(listing.owner, self.owner)
        self.assertEqual(listing.status, "draft")
        self.assertEqual(listing.currency, "ETB")
        self.assertIsNone(listing.price_without_driver)
        self.assertEqual(listing.neighborhood, "ቦሌ / Bole")
        self.assert_hidden(listing)
        self.assertEqual(ListingEvent.objects.get().action, "owner_created")

    def test_driver_only_and_both_options(self):
        for options in (
            {"offers_without_driver": False, "offers_with_driver": True},
            {"offers_without_driver": True, "offers_with_driver": True},
        ):
            listing = self.create(**options)
            self.assertTrue(listing.offers_with_driver)
            self.assertIsNone(listing.price_with_driver)

    def test_reject_invalid_listing_inputs(self):
        invalid = [
            {"make": " "},
            {"city": ""},
            {"neighborhood": ""},
            {"seats": 0},
            {"seats": 100},
            {"model_year": 1885},
            {"model_year": timezone.now().year + 2},
            {"category": "truck"},
            {"condition": "unsafe"},
            {"transmission": "unknown"},
            {"fuel_type": "unknown"},
            {"offers_without_driver": False},
            {"price_without_driver": "0"},
            {"price_without_driver": "-1"},
            {"price_without_driver": "12.345"},
            {"price_without_driver": "NaN"},
            {"price_without_driver": "100000000"},
            {"price_with_driver": "100"},
            {"owner": str(self.other.pk)},
            {"status": "approved"},
            {"currency": "USD"},
            {"is_paused": False},
            {"review_note": "approved"},
            {"revision": 2},
        ]
        for extra in invalid:
            with self.subTest(extra=extra):
                response = self.api.post(ROOT + "mine/", vehicle_data(**extra), format="json")
                self.assertEqual(response.status_code, 400, response.data)
        self.assertEqual(VehicleListing.objects.count(), 0)

    def test_invalid_json_shape_and_missing_fields(self):
        for data in ([], "invalid", {}):
            self.assertEqual(self.api.post(ROOT + "mine/", data, format="json").status_code, 400)

    def test_anonymous_and_unverified_or_inactive_owner_cannot_write(self):
        self.assertEqual(
            self.public.post(ROOT + "mine/", vehicle_data(), format="json").status_code, 401
        )
        for field, value in (("email_verified", False), ("state", "suspended")):
            setattr(self.owner, field, value)
            self.owner.save(update_fields=[field])
            self.assertEqual(
                self.api.post(ROOT + "mine/", vehicle_data(), format="json").status_code, 401
            )

    def test_cross_owner_isolation_and_no_delete(self):
        listing = self.create()
        raw = issue_credential(self.other, "mobile")
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {raw}")
        self.assertEqual(self.api.get(ROOT + "mine/").data["count"], 0)
        self.assertEqual(self.api.get(self.owner_url(listing)).status_code, 404)
        self.assertEqual(
            self.api.patch(
                self.owner_url(listing), {"revision": 1, "city": "Other"}, format="json"
            ).status_code,
            404,
        )
        self.assertEqual(self.action(listing, "submit").status_code, 404)
        self.assertEqual(self.api.delete(self.owner_url(listing)).status_code, 405)

    def test_submit_blank_prices_then_admin_fills_and_approves(self):
        listing = self.create(offers_with_driver=True)
        self.assertEqual(self.action(listing, "submit").status_code, 200)
        self.assertEqual(listing.status, "pending")
        with self.assertRaises(ValidationError):
            services.admin_change(self.admin_user, listing.pk, listing.revision, {}, "approve")
        listing.refresh_from_db()
        self.assertEqual(listing.status, "pending")
        with self.assertRaises(ValidationError):
            services.admin_change(
                self.admin_user,
                listing.pk,
                listing.revision,
                {"price_without_driver": Decimal("1200")},
                "approve",
            )
        listing = services.admin_change(
            self.admin_user,
            listing.pk,
            listing.revision,
            {"price_without_driver": Decimal("1200"), "price_with_driver": Decimal("1700")},
            "approve",
        )
        self.assertEqual(self.public.get(f"{ROOT}{listing.pk}/").status_code, 200)

    def test_public_profile_and_listing_do_not_leak_private_fields(self):
        listing = self.approved()
        response = self.public.get(f"{ROOT}{listing.pk}/")
        self.assertEqual(response.data["owner"], {"id": str(self.owner.pk), "name": "owner"})
        for field in (
            "email",
            "phone_number",
            "whatsapp_number",
            "review_note",
            "revision",
            "events",
        ):
            self.assertNotIn(field, response.data)
        self.assertEqual(self.public.get(f"{ROOT}owners/{self.owner.pk}/").data["count"], 1)
        self.assertNotContains(response, self.owner.email)
        self.assertNotContains(response, self.owner.phone_number)

    def test_owner_edits_hide_entire_listing_until_reapproved(self):
        listing = self.approved()
        for extra in (
            {"price_without_driver": "1300.00"},
            {"city": "Adama"},
            {"condition": "excellent"},
        ):
            response = self.api.patch(
                self.owner_url(listing), {"revision": listing.revision, **extra}, format="json"
            )
            self.assertEqual(response.status_code, 200, response.data)
            listing.refresh_from_db()
            self.assertEqual(listing.status, "pending")
            self.assert_hidden(listing)
            listing = services.admin_change(
                self.admin_user, listing.pk, listing.revision, {}, "approve"
            )

    def test_noop_patch_does_not_revoke_approval(self):
        listing = self.approved()
        response = self.api.patch(
            self.owner_url(listing), {"revision": listing.revision, "make": "Toyota"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["status"], "approved")
        self.assertEqual(response.data["revision"], listing.revision)

    def test_clearing_owner_price_requires_review_not_free_publication(self):
        listing = self.approved()
        response = self.api.patch(
            self.owner_url(listing),
            {"revision": listing.revision, "price_without_driver": None},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        listing.refresh_from_db()
        self.assertEqual(listing.status, "pending")
        self.assert_hidden(listing)

    def test_partial_patch_preserves_driver_options_and_price(self):
        listing = self.create(
            offers_without_driver=False, offers_with_driver=True, price_with_driver="1800"
        )
        response = self.api.patch(
            self.owner_url(listing), {"revision": 1, "model": "Hiace"}, format="json"
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.data["offers_without_driver"])
        self.assertTrue(response.data["offers_with_driver"])
        self.assertEqual(response.data["price_with_driver"], "1800.00")

    def test_disabling_option_requires_clearing_old_price(self):
        listing = self.create(price_without_driver="1200")
        data = {"revision": 1, "offers_without_driver": False, "offers_with_driver": True}
        self.assertEqual(
            self.api.patch(self.owner_url(listing), data, format="json").status_code, 400
        )
        data["price_without_driver"] = None
        self.assertEqual(
            self.api.patch(self.owner_url(listing), data, format="json").status_code, 200
        )

    def test_pause_and_resume_do_not_require_reapproval(self):
        listing = self.approved()
        self.assertEqual(self.action(listing, "pause").status_code, 200)
        self.assertEqual(listing.status, "approved")
        self.assert_hidden(listing)
        self.assertEqual(self.action(listing, "resume").status_code, 200)
        self.assertEqual(self.public.get(f"{ROOT}{listing.pk}/").status_code, 200)

    def test_reapproval_preserves_owner_pause(self):
        listing = self.approved()
        self.action(listing, "pause")
        services.edit_listing(self.credential, listing.pk, listing.revision, {"city": "Adama"})
        listing.refresh_from_db()
        listing = services.admin_change(
            self.admin_user, listing.pk, listing.revision, {}, "approve"
        )
        self.assertTrue(listing.is_paused)
        self.assert_hidden(listing)

    def test_reject_edit_resubmit_and_private_reason(self):
        listing = self.create()
        self.action(listing, "submit")
        with self.assertRaises(ValidationError):
            services.admin_change(self.admin_user, listing.pk, listing.revision, {}, "reject")
        listing = services.admin_change(
            self.admin_user, listing.pk, listing.revision, {}, "reject", "Check the car details"
        )
        self.assertEqual(
            self.api.get(self.owner_url(listing)).data["review_note"], "Check the car details"
        )
        self.assert_hidden(listing)
        services.edit_listing(self.credential, listing.pk, listing.revision, {"model": "Yaris"})
        listing.refresh_from_db()
        self.assertEqual(self.action(listing, "submit").status_code, 200)
        self.assertEqual(listing.review_note, "")

    def test_suspended_listing_cannot_be_bypassed_by_owner(self):
        listing = self.approved()
        listing = services.admin_change(
            self.admin_user, listing.pk, listing.revision, {}, "suspend", "Inspection required"
        )
        self.assert_hidden(listing)
        self.assertEqual(self.action(listing, "resume").status_code, 400)
        self.assertEqual(self.action(listing, "submit").status_code, 400)
        self.assertEqual(
            self.api.patch(
                self.owner_url(listing),
                {"revision": listing.revision, "city": "Adama"},
                format="json",
            ).status_code,
            403,
        )
        listing = services.admin_change(
            self.admin_user, listing.pk, listing.revision, {}, "restore"
        )
        self.assertEqual(listing.status, "pending")
        self.assert_hidden(listing)

    def test_admin_can_change_approved_price_and_event_records_old_new(self):
        listing = self.approved()
        listing = services.admin_change(
            self.admin_user,
            listing.pk,
            listing.revision,
            {"price_without_driver": Decimal("1500.00")},
        )
        self.assertEqual(listing.status, "approved")
        event = listing.events.first()
        self.assertEqual(event.actor, self.admin_user)
        self.assertEqual(
            event.changes["price_without_driver"], {"from": "1200.00", "to": "1500.00"}
        )
        self.assertEqual(
            self.public.get(f"{ROOT}{listing.pk}/").data["price_without_driver"], "1500.00"
        )

    def test_missing_or_stale_revision_is_rejected(self):
        listing = self.create()
        url = self.owner_url(listing)
        self.assertEqual(self.api.patch(url, {"city": "Adama"}, format="json").status_code, 400)
        self.assertEqual(
            self.api.patch(url, {"revision": 1, "city": "Adama"}, format="json").status_code, 200
        )
        self.assertEqual(
            self.api.patch(url, {"revision": 1, "city": "Old tab"}, format="json").status_code, 409
        )
        with self.assertRaises(services.RevisionConflict):
            services.admin_change(self.admin_user, listing.pk, 1, {})

    def test_patch_cannot_write_protected_fields(self):
        listing = self.create()
        for field, value in (
            ("owner", str(self.other.pk)),
            ("status", "approved"),
            ("currency", "USD"),
            ("is_paused", False),
        ):
            self.assertEqual(
                self.api.patch(
                    self.owner_url(listing), {"revision": 1, field: value}, format="json"
                ).status_code,
                400,
            )

    def test_inactive_or_unverified_owner_is_hidden_and_not_approvable(self):
        listing = self.approved()
        self.owner.email_verified = False
        self.owner.save(update_fields=["email_verified"])
        self.assertEqual(self.public.get(f"{ROOT}{listing.pk}/").status_code, 404)
        self.assertEqual(self.public.get(ROOT).data["count"], 0)
        self.assertEqual(self.public.get(f"{ROOT}owners/{self.owner.pk}/").status_code, 404)
        listing.status = "pending"
        listing.save(update_fields=["status"])
        with self.assertRaises(ValidationError):
            services.admin_change(self.admin_user, listing.pk, listing.revision, {}, "approve")

    def test_account_deactivation_revokes_listing_writes_and_visibility(self):
        listing = self.approved()
        with transaction.atomic():
            owner = Account.objects.select_for_update().get(pk=self.owner.pk)
            set_state(owner, "deactivated", owner.user, "self_deactivated")
        self.assertEqual(self.api.get(self.owner_url(listing)).status_code, 401)
        self.assertEqual(self.public.get(f"{ROOT}{listing.pk}/").status_code, 404)
        self.assertEqual(self.public.get(ROOT).data["count"], 0)

    def test_customer_and_staff_without_permission_cannot_administer(self):
        listing = self.create()
        for actor in (
            self.owner.user,
            get_user_model().objects.create_user(username="staff", is_staff=True),
        ):
            with self.assertRaises(PermissionDenied):
                services.admin_change(
                    actor, listing.pk, listing.revision, {"price_without_driver": Decimal("1000")}
                )

    def test_price_editor_cannot_approve(self):
        listing = self.create()
        self.action(listing, "submit")
        editor = get_user_model().objects.create_user(username="editor", is_staff=True)
        editor.user_permissions.add(Permission.objects.get(codename="change_vehiclelisting"))
        listing = services.admin_change(
            editor, listing.pk, listing.revision, {"price_without_driver": Decimal("900")}
        )
        with self.assertRaises(PermissionDenied):
            services.admin_change(editor, listing.pk, listing.revision, {}, "approve")

    def test_database_rejects_unpriced_approval(self):
        listing = self.create()
        with self.assertRaises(IntegrityError), transaction.atomic():
            VehicleListing.objects.filter(pk=listing.pk).update(status="approved")

    def test_options_are_english_and_etb_only(self):
        response = self.public.get(ROOT + "options/", HTTP_ACCEPT_LANGUAGE="am")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.data["currency"], "ETB")
        self.assertEqual(response.data["newer_max_age_years"], 10)
        self.assertEqual(
            [item["value"] for item in response.data["categories"]],
            ["economy", "sedan", "suv", "van"],
        )
        self.assertEqual(
            response.data["conditions"],
            [
                {"value": "excellent", "label": "Excellent"},
                {"value": "good", "label": "Good"},
                {"value": "fair", "label": "Fair"},
            ],
        )

    def test_fair_condition_creation_and_edit_preserve_review_rules(self):
        fair = self.create(condition="fair")
        self.assertEqual(self.api.get(self.owner_url(fair)).data["condition"], "fair")
        listing = self.approved()
        self.assertEqual(listing.condition, "good")
        self.assertEqual(listing.get_condition_display(), "Good")
        response = self.api.patch(
            self.owner_url(listing),
            {"condition": "fair", "revision": listing.revision},
            format="json",
        )
        self.assertEqual(response.status_code, 200, response.data)
        listing.refresh_from_db()
        self.assertEqual(listing.condition, "fair")
        self.assertEqual(listing.status, "pending")
        self.assertEqual(listing.price_without_driver, Decimal("1200.00"))
        self.assertEqual(self.public.get(f"{ROOT}{listing.pk}/").status_code, 404)

    def test_unrecognized_condition_is_rejected(self):
        for condition in ("bad", "serviceable"):
            response = self.api.post(
                ROOT + "mine/", vehicle_data(condition=condition), format="json"
            )
            self.assertEqual(response.status_code, 400)
            self.assertIn("condition", response.data)

    def test_model_forms_offer_all_three_conditions(self):
        expected = [("excellent", "Excellent"), ("good", "Good"), ("fair", "Fair")]
        for model in (VehicleListing, SuggestedRate):
            choices = list(model._meta.get_field("condition").formfield().choices)
            self.assertEqual([choice for choice in choices if choice[0]], expected)

    def suggestion(self, **extra):
        return self.api.post(
            ROOT + "suggested-prices/",
            {
                "category": "sedan",
                "condition": "good",
                "model_year": timezone.now().year - 10,
                "offers_without_driver": True,
                "offers_with_driver": True,
                **extra,
            },
            format="json",
        )

    def test_missing_suggestion_is_null_not_zero(self):
        response = self.suggestion()
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["price_without_driver"])
        self.assertIsNone(response.data["price_with_driver"])
        self.assertIsNone(response.data["rate_id"])
        self.assertEqual(VehicleListing.objects.count(), 0)

    def test_suggestions_use_all_six_bands_and_driver_allowance(self):
        for band, condition, amount in (
            ("newer", "good", 1200),
            ("newer", "excellent", 1400),
            ("older", "good", 800),
            ("older", "excellent", 1000),
            ("newer", "fair", 900),
            ("older", "fair", 600),
        ):
            SuggestedRate.objects.create(
                category="sedan",
                age_band=band,
                condition=condition,
                daily_rate=amount,
                driver_allowance=500,
            )
            year = timezone.now().year - (10 if band == "newer" else 11)
            response = self.suggestion(model_year=year, condition=condition)
            self.assertEqual(response.data["age_band"], band)
            self.assertEqual(Decimal(response.data["price_without_driver"]), Decimal(amount))
            self.assertEqual(Decimal(response.data["price_with_driver"]), Decimal(amount + 500))

    def test_missing_fair_rate_does_not_fall_back_to_good(self):
        rate = SuggestedRate.objects.create(
            category="sedan", age_band="newer", condition="good", daily_rate=1000
        )
        response = self.suggestion(condition="fair")
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(response.data["rate_id"])
        self.assertIsNone(response.data["price_without_driver"])
        self.assertIsNone(response.data["price_with_driver"])
        rate.refresh_from_db()
        self.assertEqual(rate.condition, "good")
        self.assertEqual(rate.daily_rate, Decimal("1000"))

    def test_suggestion_never_applies_or_overwrites_owner_price(self):
        listing = self.create(price_without_driver="1234.56")
        SuggestedRate.objects.create(
            category="sedan", age_band="newer", condition="good", daily_rate=1000
        )
        response = self.suggestion(offers_without_driver=False)
        self.assertIsNone(response.data["price_without_driver"])
        self.assertIsNone(response.data["price_with_driver"])
        listing.refresh_from_db()
        self.assertEqual(listing.price_without_driver, Decimal("1234.56"))

    def test_age_boundary_rolls_forward_without_editing_listing(self):
        from datetime import UTC, datetime

        with patch("vehicles.models.timezone.now", return_value=datetime(2026, 12, 31, tzinfo=UTC)):
            self.assertEqual(self.suggestion(model_year=2016).data["age_band"], "newer")
        with patch("vehicles.models.timezone.now", return_value=datetime(2027, 1, 1, tzinfo=UTC)):
            self.assertEqual(self.suggestion(model_year=2016).data["age_band"], "older")

    def test_suggested_rate_validation_and_uniqueness(self):
        data = {
            "category": "sedan",
            "age_band": "newer",
            "condition": "good",
            "daily_rate": Decimal("1000"),
        }
        SuggestedRate.objects.create(**data)
        with self.assertRaises(IntegrityError), transaction.atomic():
            SuggestedRate.objects.create(**data)
        for extra in (
            {"daily_rate": Decimal("0")},
            {"driver_allowance": Decimal("-1")},
            {"daily_rate": Decimal("99999999.99"), "driver_allowance": Decimal("1")},
        ):
            with self.assertRaises(DjangoValidationError):
                SuggestedRate(**{**data, "category": "suv", **extra}).full_clean()

    def test_cookie_writes_require_csrf_and_renew_persistence(self):
        raw = issue_credential(self.owner, "web")
        browser = APIClient(enforce_csrf_checks=True)
        browser.cookies[settings.ACCOUNT_COOKIE_NAME] = raw
        response = browser.post(ROOT + "mine/", vehicle_data(), format="json")
        self.assertEqual(response.status_code, 403)
        csrf = browser.get("/api/v1/accounts/csrf/").data["csrf_token"]
        response = browser.post(
            ROOT + "mine/", vehicle_data(), format="json", HTTP_X_CSRFTOKEN=csrf
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(
            response.cookies[settings.ACCOUNT_COOKIE_NAME]["max-age"], settings.ACCOUNT_COOKIE_AGE
        )

    def admin_payload(self, listing, **extra):
        return {
            **{
                key: getattr(listing, key) if getattr(listing, key) is not None else ""
                for key in services.EDITABLE_FIELDS
            },
            "expected_revision": listing.revision,
            "decision": "save",
            "decision_note": "",
            "available_for_rental": (
                "yes"
                if extra.get("decision") == "approve"
                or (
                    extra.get("decision", "save") == "save"
                    and VehicleListing.objects.public().filter(pk=listing.pk).exists()
                )
                else "no"
            ),
            "_save": "Save",
            **extra,
        }

    def test_admin_form_approve_pricing_and_stale_tab(self):
        listing = self.create()
        self.action(listing, "submit")
        self.client.force_login(self.admin_user)
        url = reverse("admin:vehicles_vehiclelisting_change", args=[listing.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        data = self.admin_payload(listing, price_without_driver="1500.00", decision="approve")
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 302, getattr(response, "context", None))
        listing.refresh_from_db()
        self.assertEqual(listing.status, "approved")
        self.assertEqual(listing.price_without_driver, Decimal("1500.00"))
        self.assertFalse(listing.is_paused)
        self.assertTrue(VehicleListing.objects.public().filter(pk=listing.pk).exists())
        response = self.client.post(url, data)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "This listing has changed")

    def test_admin_availability_yes_no_publication_audit_and_filter(self):
        listing = self.approved()
        self.client.force_login(self.admin_user)
        url = reverse("admin:vehicles_vehiclelisting_change", args=[listing.pk])
        changelist = reverse("admin:vehicles_vehiclelisting_changelist")
        response = self.client.get(url)
        self.assertContains(response, 'name="available_for_rental"')
        self.assertContains(response, '<option value="yes" selected>Yes</option>', html=True)
        self.assertNotContains(response, "Is paused")
        stale = self.admin_payload(listing, available_for_rental="yes")
        response = self.client.post(url, self.admin_payload(listing, available_for_rental="no"))
        self.assertEqual(response.status_code, 302)
        listing.refresh_from_db()
        self.assertTrue(listing.is_paused)
        self.assertEqual(listing.status, "approved")
        self.assert_hidden(listing)
        self.assertEqual(listing.events.first().changes["is_paused"], {"from": False, "to": True})
        self.assertEqual(listing.events.first().actor_id, self.admin_user.pk)
        self.assertContains(self.client.post(url, stale), "This listing has changed")
        listing.refresh_from_db()
        self.assertTrue(listing.is_paused)
        response = self.client.get(changelist, {"available_for_rental": "no"})
        self.assertEqual([car.pk for car in response.context["cl"].result_list], [listing.pk])
        response = self.client.get(changelist, {"available_for_rental": "yes"})
        self.assertEqual(response.context["cl"].result_count, 0)
        response = self.client.post(url, self.admin_payload(listing, available_for_rental="yes"))
        self.assertEqual(response.status_code, 302)
        listing.refresh_from_db()
        self.assertFalse(listing.is_paused)
        self.assertEqual(self.public.get(f"{ROOT}{listing.pk}/").status_code, 200)
        self.assertEqual(listing.events.first().changes["is_paused"], {"from": True, "to": False})
        response = self.client.get(changelist, {"available_for_rental": "yes"})
        self.assertEqual(response.context["cl"].result_count, 1)

    def test_admin_availability_cannot_bypass_review_prices_or_owner_state(self):
        listing = self.create()
        self.client.force_login(self.admin_user)
        url = reverse("admin:vehicles_vehiclelisting_change", args=[listing.pk])
        response = self.client.post(url, self.admin_payload(listing, available_for_rental="yes"))
        self.assertContains(response, "Yes requires an approved listing")
        listing.refresh_from_db()
        self.assertEqual(listing.status, "draft")
        self.assertEqual(listing.revision, 1)
        self.action(listing, "submit")
        response = self.client.post(url, self.admin_payload(listing, decision="approve"))
        self.assertContains(response, "A price is required before approval")
        listing.refresh_from_db()
        self.assertEqual(listing.status, "pending")
        response = self.client.post(
            url,
            self.admin_payload(
                listing,
                decision="approve",
                price_without_driver="1500.00",
                available_for_rental="no",
            ),
        )
        self.assertEqual(response.status_code, 302)
        listing.refresh_from_db()
        self.assertEqual(listing.status, "approved")
        self.assertTrue(listing.is_paused)
        self.owner.email_verified = False
        self.owner.save(update_fields=["email_verified"])
        response = self.client.post(url, self.admin_payload(listing, available_for_rental="yes"))
        self.assertContains(response, "active, verified owner")
        listing.refresh_from_db()
        self.assertTrue(listing.is_paused)
        self.assertEqual(self.public.get(f"{ROOT}{listing.pk}/").status_code, 404)
        self.assertEqual(self.public.get(ROOT).data["count"], 0)
        self.assertEqual(self.public.get(f"{ROOT}owners/{self.owner.pk}/").status_code, 404)

    def test_admin_price_editor_cannot_change_availability(self):
        listing = self.approved()
        editor = get_user_model().objects.create_user(username="availability-editor", is_staff=True)
        editor.user_permissions.add(Permission.objects.get(codename="change_vehiclelisting"))
        with self.assertRaises(PermissionDenied):
            services.admin_change(
                editor, listing.pk, listing.revision, {}, available_for_rental=False
            )
        self.client.force_login(editor)
        url = reverse("admin:vehicles_vehiclelisting_change", args=[listing.pk])
        response = self.client.get(url)
        self.assertTrue(response.context["adminform"].form.fields["available_for_rental"].disabled)
        response = self.client.post(
            url,
            self.admin_payload(
                listing,
                price_without_driver="1600.00",
                available_for_rental="no",
            ),
        )
        self.assertEqual(response.status_code, 302)
        listing.refresh_from_db()
        self.assertFalse(listing.is_paused)
        self.assertEqual(listing.price_without_driver, Decimal("1600.00"))

    def test_admin_form_cannot_approve_without_price_or_forge_owner(self):
        listing = self.create()
        self.action(listing, "submit")
        self.client.force_login(self.admin_user)
        url = reverse("admin:vehicles_vehiclelisting_change", args=[listing.pk])
        response = self.client.post(
            url, self.admin_payload(listing, decision="approve", owner=self.other.pk)
        )
        self.assertEqual(response.status_code, 200)
        listing.refresh_from_db()
        self.assertEqual(listing.status, "pending")
        self.assertEqual(listing.owner_id, self.owner.pk)

    def test_admin_reject_suspend_restore_and_audit_ui(self):
        listing = self.approved()
        self.client.force_login(self.admin_user)
        url = reverse("admin:vehicles_vehiclelisting_change", args=[listing.pk])
        for decision, state in (
            ("suspend", "suspended"),
            ("restore", "pending"),
            ("reject", "rejected"),
        ):
            response = self.client.post(
                url, self.admin_payload(listing, decision=decision, decision_note="Review reason")
            )
            self.assertEqual(response.status_code, 302)
            listing.refresh_from_db()
            self.assertEqual(listing.status, state)
        self.assertEqual(
            self.client.get(reverse("admin:vehicles_listingevent_changelist")).status_code, 200
        )
        self.assertEqual(
            self.client.get(reverse("admin:vehicles_suggestedrate_add")).status_code, 200
        )

    def test_admin_view_only_user_cannot_post_decisions(self):
        listing = self.create()
        viewer = get_user_model().objects.create_user(username="viewer", is_staff=True)
        viewer.user_permissions.add(Permission.objects.get(codename="view_vehiclelisting"))
        self.client.force_login(viewer)
        url = reverse("admin:vehicles_vehiclelisting_change", args=[listing.pk])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(self.client.post(url, self.admin_payload(listing)).status_code, 403)

    def test_admin_price_editor_cannot_forge_lifecycle_decision(self):
        listing = self.create()
        self.action(listing, "submit")
        editor = get_user_model().objects.create_user(username="price-editor", is_staff=True)
        editor.user_permissions.add(Permission.objects.get(codename="change_vehiclelisting"))
        self.client.force_login(editor)
        url = reverse("admin:vehicles_vehiclelisting_change", args=[listing.pk])
        response = self.client.post(url, self.admin_payload(listing, decision="approve"))
        self.assertEqual(response.status_code, 200)
        listing.refresh_from_db()
        self.assertEqual(listing.status, "pending")

    def test_public_collection_paginates_and_excludes_pending(self):
        listings = VehicleListing.objects.bulk_create(
            [
                VehicleListing(
                    owner=self.owner, status="approved", **vehicle_data(price_without_driver="1000")
                )
                for _ in range(21)
            ]
        )
        for listing in listings:
            photo_fixture(listing)
        self.create()
        page = self.public.get(ROOT)
        self.assertEqual(page.data["count"], 21)
        self.assertEqual(len(page.data["results"]), 20)
        self.assertIsNotNone(page.data["next"])
        self.assertEqual(len(self.public.get(ROOT + "?page=2").data["results"]), 1)
        self.assertEqual(page["Cache-Control"], "no-store")

    def test_openapi_patch_requires_revision_and_has_conflict_response(self):
        from drf_spectacular.generators import SchemaGenerator

        schema = SchemaGenerator().get_schema(request=None, public=True)
        operation = schema["paths"]["/api/v1/vehicles/mine/{listing_id}/"]["patch"]
        self.assertTrue(operation["requestBody"]["required"])
        component = operation["requestBody"]["content"]["application/json"]["schema"]["$ref"].split(
            "/"
        )[-1]
        self.assertEqual(schema["components"]["schemas"][component]["required"], ["revision"])
        self.assertIn("409", operation["responses"])
