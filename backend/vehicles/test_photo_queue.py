from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.test import Client, TestCase, override_settings
from django.urls import reverse

from accounts.services import issue_credential

from . import photo_services, services
from .models import ListingEvent, VehicleListing, VehiclePhoto
from .tests import account_for, photo_fixture, vehicle_data


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class PhotoQueueTests(TestCase):
    def setUp(self):
        self.owner = account_for("queue-owner")
        issue_credential(self.owner, "mobile")
        self.credential = self.owner.logincredential_set.get()
        self.car = services.create_listing(
            self.credential, vehicle_data(price_without_driver="1200")
        )
        self.photo = photo_fixture(self.car)
        self.admin = get_user_model().objects.create_superuser(
            username="queue-admin", password="test-only"
        )
        self.client.force_login(self.admin)
        self.queue = reverse("admin:vehicles_vehiclephoto_changelist")

    def action_url(self, action="review", photo=None):
        return reverse("admin:vehicle-photo-queue-action", args=[(photo or self.photo).pk, action])

    def ids(self, response):
        self.assertEqual(response.status_code, 200)
        return {photo.pk for photo in response.context["cl"].result_list}

    def test_default_queue_cross_listing_filter_search_attribution_and_pagination(self):
        other = account_for("another-uploader")
        issue_credential(other, "mobile")
        second_car = services.create_listing(
            other.logincredential_set.get(), vehicle_data(make="Honda")
        )
        second = photo_fixture(second_car)
        reviewed = photo_fixture(self.car)
        photo_services.admin_action(
            self.admin, self.car.pk, reviewed.pk, self.car.revision, "review"
        )
        response = self.client.get(self.queue)
        self.assertEqual(self.ids(response), {self.photo.pk, second.pk})
        self.assertContains(response, "queue-owner")
        self.assertContains(response, "another-uploader")
        self.assertContains(response, "No — awaiting review")
        self.assertContains(response, "Honda")
        self.assertContains(response, 'loading="lazy"')
        self.assertContains(response, "Uploaded at")
        self.assertEqual(self.ids(self.client.get(self.queue, {"reviewed": "yes"})), {reviewed.pk})
        self.assertEqual(len(self.ids(self.client.get(self.queue, {"reviewed": "all"}))), 3)
        self.assertEqual(self.ids(self.client.get(self.queue, {"q": "Honda"})), {second.pk})
        self.assertEqual(
            self.ids(self.client.get(self.queue, {"q": "another-uploader"})), {second.pk}
        )
        self.assertEqual(
            self.ids(self.client.get(self.queue, {"reviewed": "invalid"})),
            {self.photo.pk, second.pk},
        )
        # Fixtures exercise pagination without S3 writes or changing development data.
        for _ in range(24):
            photo_fixture(second_car)
        response = self.client.get(self.queue)
        self.assertEqual(len(self.ids(response)), 25)
        self.assertEqual(len(self.ids(self.client.get(self.queue, {"p": 2}))), 1)
        self.assertNotContains(response, 'name="action"')

    def test_review_requires_confirmation_records_actor_and_returns_to_queue(self):
        response = self.client.get(self.action_url())
        self.assertContains(response, "Back to photo queue")
        self.photo.refresh_from_db()
        self.assertIsNone(self.photo.reviewed_at)
        response = self.client.post(self.action_url(), {"revision": self.car.revision})
        self.assertRedirects(response, self.queue)
        self.photo.refresh_from_db()
        self.assertEqual(self.photo.reviewed_by, self.admin)
        self.assertIsNotNone(self.photo.reviewed_at)
        self.assertEqual(self.ids(self.client.get(self.queue)), set())
        self.assertEqual(
            self.ids(self.client.get(self.queue, {"reviewed": "yes"})), {self.photo.pk}
        )
        self.assertTrue(
            ListingEvent.objects.filter(action="admin_photo_reviewed", actor=self.admin).exists()
        )
        reviewed_at = self.photo.reviewed_at
        self.car.refresh_from_db()
        self.client.post(self.action_url(), {"revision": self.car.revision})
        self.photo.refresh_from_db()
        self.assertEqual(self.photo.reviewed_at, reviewed_at)
        self.assertEqual(ListingEvent.objects.filter(action="admin_photo_reviewed").count(), 1)

    def test_stale_revision_and_invalid_form_do_not_mutate(self):
        stale = self.car.revision
        self.car = services.edit_listing(
            self.credential, self.car.pk, self.car.revision, {"neighborhood": "Updated"}
        )
        for data in ({"revision": stale}, {}, {"revision": "invalid"}):
            response = self.client.post(self.action_url(), data)
            self.assertEqual(response.status_code, 200)
            self.assertTrue(response.context["form"].errors)
            self.photo.refresh_from_db()
            self.assertIsNone(self.photo.reviewed_at)
        self.assertEqual(self.client.get(self.action_url("unknown")).status_code, 403)

    def test_delete_last_photo_hides_listing_preserves_state_and_queues_cleanup(self):
        self.car = services.owner_transition(
            self.credential, self.car.pk, self.car.revision, "submit"
        )
        self.car = services.admin_change(
            self.admin, self.car.pk, self.car.revision, {}, "approve", available_for_rental=True
        )
        self.assertTrue(VehicleListing.objects.public().filter(pk=self.car.pk).exists())
        response = self.client.get(self.action_url("delete"))
        self.assertContains(response, "approval and pause settings will be preserved")
        self.assertTrue(VehiclePhoto.objects.filter(pk=self.photo.pk).exists())
        with patch("vehicles.photo_storage.cleanup_object") as cleanup:
            with self.captureOnCommitCallbacks(execute=True):
                response = self.client.post(
                    self.action_url("delete"), {"revision": self.car.revision}
                )
            cleanup.assert_called_once_with(self.photo.stored_object_id)
        self.assertRedirects(response, self.queue)
        self.assertFalse(VehiclePhoto.objects.filter(pk=self.photo.pk).exists())
        self.assertFalse(VehicleListing.objects.public().filter(pk=self.car.pk).exists())
        self.car.refresh_from_db()
        self.assertEqual(self.car.status, "approved")
        self.assertFalse(self.car.is_paused)
        self.assertTrue(
            ListingEvent.objects.filter(action="admin_photo_deleted", actor=self.admin).exists()
        )
        self.assertEqual(self.client.get(self.action_url()).status_code, 404)

    def test_permissions_read_only_and_no_generic_admin_mutations(self):
        staff = get_user_model().objects.create_user(username="queue-viewer", is_staff=True)
        self.client.force_login(staff)
        self.assertEqual(self.client.get(self.queue).status_code, 403)
        staff.user_permissions.add(Permission.objects.get(codename="view_vehiclelisting"))
        response = self.client.get(self.queue)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Mark reviewed")
        self.assertNotContains(response, "Delete photo")
        self.assertContains(self.client.get(reverse("admin:index")), self.queue)
        self.assertEqual(self.client.get(self.action_url()).status_code, 403)
        self.assertEqual(self.client.post(self.action_url(), {"revision": 1}).status_code, 403)
        staff.user_permissions.add(Permission.objects.get(codename="change_vehiclelisting"))
        self.assertEqual(self.client.post(self.action_url(), {"revision": 1}).status_code, 403)
        staff.user_permissions.add(Permission.objects.get(codename="manage_listings"))
        self.assertContains(self.client.get(self.queue), "Mark reviewed")
        self.assertEqual(self.client.get(self.action_url()).status_code, 200)
        self.client.force_login(self.admin)
        self.assertEqual(
            self.client.get(reverse("admin:vehicles_vehiclephoto_add")).status_code, 403
        )
        self.assertEqual(
            self.client.post(
                reverse("admin:vehicles_vehiclephoto_change", args=[self.photo.pk]), {}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                reverse("admin:vehicles_vehiclephoto_delete", args=[self.photo.pk]), {}
            ).status_code,
            403,
        )
        self.client.logout()
        self.assertEqual(self.client.get(self.queue).status_code, 302)
        self.client.force_login(self.owner.user)
        self.assertEqual(self.client.get(self.queue).status_code, 302)

    def test_csrf_required_for_review(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.admin)
        self.assertEqual(client.post(self.action_url(), {"revision": 1}).status_code, 403)
        self.assertEqual(client.get(self.action_url()).status_code, 200)
        csrf = client.cookies["csrftoken"].value
        response = client.post(self.action_url(), {"revision": 1, "csrfmiddlewaretoken": csrf})
        self.assertEqual(response.status_code, 302)
        self.photo.refresh_from_db()
        self.assertEqual(self.photo.reviewed_by, self.admin)
