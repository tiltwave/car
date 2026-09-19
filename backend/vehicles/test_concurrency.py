from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.db import close_old_connections, connections, transaction
from django.test import TransactionTestCase, override_settings
from rest_framework.exceptions import AuthenticationFailed

from accounts.models import Account
from accounts.services import issue_credential, set_state

from . import availability, photo_services, services
from .models import VehicleListing
from .test_photos import image_upload
from .tests import account_for, photo_fixture, vehicle_data


@override_settings(PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"])
class VehicleConcurrencyTests(TransactionTestCase):
    def setUp(self):
        self.owner = account_for("concurrent-owner")
        issue_credential(self.owner, "mobile")
        self.credential = self.owner.logincredential_set.get()
        self.listing = services.create_listing(
            self.credential, vehicle_data(price_without_driver="1000")
        )
        photo_fixture(self.listing)
        self.admin_user = get_user_model().objects.create_superuser(
            username="reviewer", password="test-only"
        )

    def parallel(self, function):
        barrier = Barrier(2)

        def worker(index):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return function(index)
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(worker, index) for index in range(2)]
            return [future.result(timeout=20) for future in futures]

    def test_two_owner_edits_with_same_revision_only_one_succeeds(self):
        def attempt(index):
            try:
                services.edit_listing(
                    self.credential, self.listing.pk, 1, {"city": f"City {index}"}
                )
                return "saved"
            except services.RevisionConflict:
                return "conflict"

        self.assertCountEqual(self.parallel(attempt), ["saved", "conflict"])
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.revision, 2)
        self.assertEqual(self.listing.events.count(), 2)

    def test_two_schedule_saves_with_same_revision_only_one_succeeds(self):
        def attempt(index):
            try:
                availability.save_schedule(
                    self.credential, self.listing.pk, 1, "selected_days", [index], []
                )
                return "saved"
            except services.RevisionConflict:
                return "conflict"

        self.assertCountEqual(self.parallel(attempt), ["saved", "conflict"])
        self.listing.refresh_from_db()
        self.assertEqual(self.listing.revision, 2)
        self.assertEqual(len(availability.load_schedule(self.listing).weekdays), 1)

    def test_schedule_and_car_edit_share_revision_lock(self):
        def attempt(index):
            try:
                if index:
                    availability.save_schedule(
                        self.credential, self.listing.pk, 1, "weekends", [], []
                    )
                else:
                    services.edit_listing(self.credential, self.listing.pk, 1, {"city": "Changed"})
                return "saved"
            except services.RevisionConflict:
                return "conflict"

        self.assertCountEqual(self.parallel(attempt), ["saved", "conflict"])

    def test_simultaneous_uploads_cannot_exceed_photo_limit(self):
        for _ in range(3):
            photo_fixture(self.listing)

        def attempt(index):
            try:
                photo_services.upload_photo(self.credential, self.listing.pk, 1, image_upload())
                return "uploaded"
            except services.RevisionConflict:
                return "conflict"

        with patch("vehicles.photo_storage.put"), patch("vehicles.photo_storage.delete_bytes"):
            self.assertCountEqual(self.parallel(attempt), ["uploaded", "conflict"])
        self.assertEqual(self.listing.photos.count(), 5)

    def test_simultaneous_deletes_cannot_remove_last_required_photo(self):
        second = photo_fixture(self.listing)
        listing = services.owner_transition(self.credential, self.listing.pk, 1, "submit")
        listing = services.admin_change(
            self.admin_user, listing.pk, listing.revision, {}, "approve"
        )
        ids = [listing.photos.exclude(pk=second.pk).get().pk, second.pk]

        def attempt(index):
            try:
                photo_services.owner_action(
                    self.credential, listing.pk, ids[index], listing.revision, "delete"
                )
                return "deleted"
            except services.RevisionConflict:
                return "conflict"

        with patch("vehicles.photo_storage.delete_bytes"):
            self.assertCountEqual(self.parallel(attempt), ["deleted", "conflict"])
        self.assertEqual(listing.photos.count(), 1)

    def test_approval_cannot_approve_concurrent_unseen_edit(self):
        listing = services.owner_transition(self.credential, self.listing.pk, 1, "submit")

        def attempt(index):
            try:
                if index:
                    services.admin_change(
                        self.admin_user, listing.pk, listing.revision, {}, "approve"
                    )
                    return "approved"
                services.edit_listing(
                    self.credential, listing.pk, listing.revision, {"model": "Changed"}
                )
                return "edited"
            except services.RevisionConflict:
                return "conflict"

        outcomes = self.parallel(attempt)
        self.assertEqual(outcomes.count("conflict"), 1)
        listing.refresh_from_db()
        if listing.status == "approved":
            self.assertEqual(listing.model, "Corolla")
        else:
            self.assertEqual(listing.status, "pending")
            self.assertEqual(listing.model, "Changed")
        self.assertEqual(listing.revision, 3)

    def test_account_suspension_and_vehicle_edit_share_owner_lock(self):
        def attempt(index):
            if index:
                with transaction.atomic():
                    owner = (
                        Account.objects.select_for_update()
                        .select_related("user")
                        .get(pk=self.owner.pk)
                    )
                    set_state(owner, "suspended", self.admin_user, "admin_suspended")
                return "suspended"
            try:
                services.edit_listing(self.credential, self.listing.pk, 1, {"city": "Changed"})
                return "saved_before_suspension"
            except AuthenticationFailed:
                return "denied"

        outcomes = self.parallel(attempt)
        self.assertIn("suspended", outcomes)
        self.owner.refresh_from_db()
        self.assertEqual(self.owner.state, "suspended")
        self.assertFalse(VehicleListing.objects.public().exists())
        self.listing.refresh_from_db()
        with self.assertRaises(AuthenticationFailed):
            services.edit_listing(
                self.credential, self.listing.pk, self.listing.revision, {"city": "Late edit"}
            )
