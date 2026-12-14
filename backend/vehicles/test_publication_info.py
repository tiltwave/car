from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from rest_framework.test import APIClient

from accounts.services import issue_credential

from . import services
from .models import VehicleListing
from .serializers import OwnerListingSerializer, PublicListingSerializer
from .tests import account_for, photo_fixture, vehicle_data


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class PublicationInformationTests(TestCase):
    def setUp(self):
        self.owner = account_for("publication-owner")
        self.token = issue_credential(self.owner, "mobile")
        self.credential = self.owner.logincredential_set.get()
        self.car = services.create_listing(self.credential, vehicle_data())
        self.api = APIClient()
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {self.token}")
        self.url = f"/api/v1/vehicles/mine/{self.car.pk}/"

    def info(self):
        listing = VehicleListing.objects.get(pk=self.car.pk)
        return OwnerListingSerializer(listing).data["publication"]

    def approve(self):
        photo_fixture(self.car)
        self.car = services.owner_transition(
            self.credential, self.car.pk, self.car.revision, "submit"
        )
        admin = get_user_model().objects.create_superuser(username="publication-admin")
        self.car = services.admin_change(
            admin, self.car.pk, self.car.revision, {"price_without_driver": "1500"}, "approve"
        )

    def test_draft_has_useful_requirements_without_exposing_private_fields(self):
        response = self.api.get(self.url)
        self.assertEqual(response.status_code, 200)
        info = response.data["publication"]
        self.assertFalse(info["is_public"])
        self.assertEqual(len(info["requirements"]), 3)
        self.assertIn("Admin approval is required.", info["requirements"])
        self.assertTrue(any("photo" in item for item in info["requirements"]))
        self.assertTrue(any("price" in item for item in info["requirements"]))
        self.assertNotIn("publication", PublicListingSerializer(self.car).data)

    def test_visibility_tracks_public_queryset_through_pause_and_resume(self):
        self.approve()
        self.assertEqual(self.info(), {"is_public": True, "requirements": []})
        for action in ("pause", "resume"):
            response = self.api.post(
                f"{self.url}{action}/", {"revision": self.car.revision}, format="json"
            )
            self.assertEqual(response.status_code, 200)
            self.car.refresh_from_db()
            self.assertEqual(response.data["publication"]["is_public"], action == "resume")
            self.assertEqual(
                response.data["publication"]["is_public"],
                VehicleListing.objects.public().filter(pk=self.car.pk).exists(),
            )

    def test_account_requirements_are_reported_without_claiming_publication(self):
        self.approve()
        self.owner.email_verified = False
        self.owner.save(update_fields=["email_verified"])
        info = self.info()
        self.assertFalse(info["is_public"])
        self.assertIn("Verify your email address.", info["requirements"])
        self.owner.user.is_active = False
        self.owner.user.save(update_fields=["is_active"])
        self.assertIn("An active owner account is required.", self.info()["requirements"])

    def test_publication_metadata_cannot_be_written_or_read_by_another_owner(self):
        response = self.api.patch(
            self.url,
            {"revision": self.car.revision, "publication": {"is_public": True}},
            format="json",
        )
        self.assertEqual(response.status_code, 400)
        stranger = account_for("publication-stranger")
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {issue_credential(stranger, 'mobile')}")
        self.assertEqual(self.api.get(self.url).status_code, 404)
