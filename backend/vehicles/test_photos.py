from io import BytesIO
from unittest.mock import patch

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.models import Permission
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from PIL import Image
from rest_framework.exceptions import PermissionDenied, ValidationError
from rest_framework.test import APIClient

from accounts.services import issue_credential

from . import photo_services, photo_storage, services
from .models import PhotoObject, VehiclePhoto
from .photo_images import normalize_photo
from .tests import ROOT, account_for, vehicle_data


def image_upload(fmt="JPEG", size=(1200, 800), **kwargs):
    output = BytesIO()
    Image.new("RGB", size, (36, 120, 100)).save(output, format=fmt, **kwargs)
    return SimpleUploadedFile(f"photo.{fmt.lower()}", output.getvalue(), content_type="image/jpeg")


@override_settings(
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class PhotoTests(TestCase):
    def setUp(self):
        self.owner = account_for("photo-owner")
        self.raw = issue_credential(self.owner, "mobile")
        self.credential = self.owner.logincredential_set.get()
        self.listing = services.create_listing(
            self.credential, vehicle_data(price_without_driver="1200")
        )
        self.admin_user = get_user_model().objects.create_superuser(
            username="photo-admin", password="test-only"
        )
        self.api = APIClient()
        self.api.credentials(HTTP_AUTHORIZATION=f"Bearer {self.raw}")
        self.blobs = {}

        def put(obj, content):
            self.blobs[obj.key] = content

        def read(obj):
            return self.blobs[obj.key]

        def delete(obj):
            self.blobs.pop(obj.key, None)

        for name, replacement in (("put", put), ("read", read), ("delete_bytes", delete)):
            mock = patch(f"vehicles.photo_storage.{name}", side_effect=replacement)
            mock.start()
            self.addCleanup(mock.stop)

    def upload(self, **kwargs):
        self.listing = photo_services.upload_photo(
            self.credential, self.listing.pk, self.listing.revision, image_upload(**kwargs)
        )
        return self.listing.photos.order_by("-uploaded_at").first()

    def approve(self):
        self.listing = services.owner_transition(
            self.credential, self.listing.pk, self.listing.revision, "submit"
        )
        self.listing = services.admin_change(
            self.admin_user, self.listing.pk, self.listing.revision, {}, "approve"
        )

    def test_all_formats_decode_resize_and_strip_private_metadata(self):
        for fmt in ("JPEG", "PNG", "WEBP", "HEIF"):
            with self.subTest(fmt=fmt):
                exif = Image.Exif()
                exif[270] = "private marker"
                data, width, height = normalize_photo(
                    image_upload(fmt, size=(2600, 1800), exif=exif)
                )
                self.assertEqual(width, 2400)
                self.assertLess(height, 1800)
                with Image.open(BytesIO(data)) as image:
                    self.assertEqual(image.format, "JPEG")
                    self.assertFalse(image.getexif())
                self.assertNotIn(b"private marker", data)

    def test_orientation_and_transparency(self):
        exif = Image.Exif()
        exif[274] = 6
        _, width, height = normalize_photo(image_upload(exif=exif))
        self.assertEqual((width, height), (800, 1200))
        out = BytesIO()
        Image.new("RGBA", (800, 1200), (0, 0, 0, 0)).save(out, "PNG")
        data, _, _ = normalize_photo(SimpleUploadedFile("transparent.png", out.getvalue()))
        with Image.open(BytesIO(data)) as image:
            self.assertEqual(image.getpixel((0, 0)), (255, 255, 255))

    def test_invalid_oversize_animation_and_resolution(self):
        for upload in (
            SimpleUploadedFile("fake.jpg", b"<svg>not a photo</svg>"),
            SimpleUploadedFile("large.jpg", b"x" * (settings.VEHICLE_PHOTO_MAX_BYTES + 1)),
            image_upload("GIF"),
        ):
            with self.assertRaises(ValidationError):
                normalize_photo(upload)
        with override_settings(VEHICLE_PHOTO_MIN_LONG_EDGE=1200, VEHICLE_PHOTO_MIN_SHORT_EDGE=800):
            with self.assertRaises(ValidationError):
                normalize_photo(image_upload(size=(1199, 800)))
        with override_settings(VEHICLE_PHOTO_MAX_PIXELS=100):
            with self.assertRaises(ValidationError):
                normalize_photo(image_upload())
        out = BytesIO()
        Image.new("RGB", (20, 20), "red").save(
            out, "WEBP", save_all=True, append_images=[Image.new("RGB", (20, 20), "blue")]
        )
        with self.assertRaises(ValidationError):
            normalize_photo(SimpleUploadedFile("animated.webp", out.getvalue()))

    def test_upload_attribution_unreviewed_cover_limit_and_conflict(self):
        photo = self.upload()
        self.assertEqual(photo.uploaded_by_id, self.owner.user_id)
        self.assertIsNone(photo.reviewed_at)
        self.assertTrue(photo.is_cover)
        for _ in range(4):
            self.upload()
        with self.assertRaises(ValidationError):
            self.upload()
        with self.assertRaises(services.RevisionConflict):
            photo_services.owner_action(self.credential, self.listing.pk, photo.pk, 1, "delete")
        self.assertEqual(self.listing.photos.count(), 5)
        self.assertEqual(len(self.blobs), 5)

    def test_public_content_and_private_access_follow_listing_state(self):
        photo = self.upload()
        public = f"{ROOT}{self.listing.pk}/photos/{photo.pk}/content/"
        private = f"{ROOT}mine/{self.listing.pk}/photos/{photo.pk}/content/"
        anonymous = APIClient()
        self.assertEqual(anonymous.get(public).status_code, 404)
        self.assertEqual(anonymous.get(private).status_code, 401)
        self.assertEqual(self.api.get(private).status_code, 200)
        other = account_for("photo-other")
        stranger = APIClient()
        stranger.credentials(HTTP_AUTHORIZATION=f"Bearer {issue_credential(other, 'mobile')}")
        self.assertEqual(stranger.get(private).status_code, 404)
        self.assertEqual(
            stranger.post(
                f"{ROOT}mine/{self.listing.pk}/photos/",
                {"photo": image_upload(), "revision": 1},
                format="multipart",
            ).status_code,
            404,
        )
        self.approve()
        response = anonymous.get(public)
        self.assertEqual(response.status_code, 200)
        self.assertIn("no-store", response["Cache-Control"])
        listing = anonymous.get(f"{ROOT}{self.listing.pk}/").data
        self.assertEqual(len(listing["photos"]), 1)
        for key in ("uploaded_by", "reviewed_by", "stored_object", "reviewed_at"):
            self.assertNotIn(key, listing["photos"][0])
        self.listing = services.owner_transition(
            self.credential, self.listing.pk, self.listing.revision, "pause"
        )
        self.assertEqual(anonymous.get(public).status_code, 404)

    def test_approval_and_owner_last_photo_guard(self):
        self.listing = services.owner_transition(
            self.credential, self.listing.pk, self.listing.revision, "submit"
        )
        with self.assertRaisesMessage(ValidationError, "At least 1"):
            services.admin_change(
                self.admin_user, self.listing.pk, self.listing.revision, {}, "approve"
            )
        first = self.upload()
        first_key = first.stored_object.key
        self.listing = services.admin_change(
            self.admin_user, self.listing.pk, self.listing.revision, {}, "approve"
        )
        with self.assertRaisesMessage(ValidationError, "replacement"):
            photo_services.owner_action(
                self.credential, self.listing.pk, first.pk, self.listing.revision, "delete"
            )
        replacement = self.upload()
        with self.captureOnCommitCallbacks(execute=True):
            self.listing = photo_services.owner_action(
                self.credential, self.listing.pk, first.pk, self.listing.revision, "delete"
            )
        self.assertEqual(self.listing.status, "approved")
        replacement.refresh_from_db()
        self.assertTrue(replacement.is_cover)
        self.assertNotIn(first_key, self.blobs)
        self.assertEqual(self.listing.events.first().changes["uploaded_by_id"], self.owner.user_id)

    def test_admin_review_delete_hides_then_upload_restores_without_unpausing(self):
        photo = self.upload()
        self.approve()
        self.listing = photo_services.admin_action(
            self.admin_user, self.listing.pk, photo.pk, self.listing.revision, "review"
        )
        photo.refresh_from_db()
        self.assertEqual(photo.reviewed_by, self.admin_user)
        self.assertIsNotNone(photo.reviewed_at)
        with self.captureOnCommitCallbacks(execute=True):
            self.listing = photo_services.admin_action(
                self.admin_user, self.listing.pk, photo.pk, self.listing.revision, "delete"
            )
        self.assertFalse(type(self.listing).objects.public().exists())
        self.assertEqual(self.listing.status, "approved")
        self.assertFalse(self.listing.is_paused)
        self.upload()
        self.assertTrue(type(self.listing).objects.public().exists())
        with override_settings(VEHICLE_PHOTO_MIN_COUNT=3):
            self.assertFalse(type(self.listing).objects.public().exists())
            with self.assertRaises(ValidationError):
                photo_services.owner_action(
                    self.credential,
                    self.listing.pk,
                    self.listing.photos.first().pk,
                    self.listing.revision,
                    "delete",
                )

    def test_cover_selection_and_deleted_urls(self):
        first, second = self.upload(), self.upload()
        self.listing = photo_services.owner_action(
            self.credential, self.listing.pk, second.pk, self.listing.revision, "cover"
        )
        first.refresh_from_db()
        self.assertFalse(first.is_cover)
        self.assertEqual(self.listing.photos.filter(is_cover=True).count(), 1)
        with self.captureOnCommitCallbacks(execute=True):
            self.listing = photo_services.owner_action(
                self.credential, self.listing.pk, second.pk, self.listing.revision, "delete"
            )
        self.assertEqual(
            self.api.get(f"{ROOT}mine/{self.listing.pk}/photos/{second.pk}/content/").status_code,
            404,
        )

    def test_multipart_cookie_csrf_and_size_limit(self):
        browser = APIClient(enforce_csrf_checks=True)
        browser.cookies[settings.ACCOUNT_COOKIE_NAME] = issue_credential(self.owner, "web")
        url = f"{ROOT}mine/{self.listing.pk}/photos/"
        self.assertEqual(
            browser.post(
                url, {"photo": image_upload(), "revision": 1}, format="multipart"
            ).status_code,
            403,
        )
        token = browser.get("/api/v1/accounts/csrf/").data["csrf_token"]
        response = browser.post(
            url,
            {"photo": image_upload(), "revision": 1},
            format="multipart",
            HTTP_X_CSRFTOKEN=token,
        )
        self.assertEqual(response.status_code, 201, response.data)
        self.assertEqual(len(response.data["photos"]), 1)
        response = self.api.post(
            url,
            {"photo": SimpleUploadedFile("big.jpg", b"x" * 10_000_001), "revision": 2},
            format="multipart",
        )
        self.assertEqual(response.status_code, 400)
        self.assertIn("10 MB", str(response.data))

    def test_storage_failure_keeps_cleanup_intent_and_retry(self):
        with (
            patch("vehicles.photo_storage.put", side_effect=photo_storage.PhotoStorageUnavailable),
            patch(
                "vehicles.photo_storage.delete_bytes",
                side_effect=photo_storage.PhotoStorageUnavailable,
            ),
        ):
            with self.assertRaises(photo_storage.PhotoStorageUnavailable):
                self.upload()
        self.assertEqual(PhotoObject.objects.filter(state="delete").count(), 1)
        self.assertEqual(VehiclePhoto.objects.count(), 0)
        obj = PhotoObject.objects.get()
        self.assertTrue(photo_storage.cleanup_object(obj.pk))
        self.assertFalse(PhotoObject.objects.exists())

    def test_admin_ui_attribution_permissions_and_review(self):
        photo = self.upload()
        self.client.force_login(self.admin_user)
        detail = reverse("admin:vehicles_vehiclelisting_change", args=[self.listing.pk])
        response = self.client.get(detail)
        self.assertContains(response, "photo-owner")
        self.assertContains(response, "Reviewed by admin: No")
        url = reverse("admin:vehicle-photo-action", args=[self.listing.pk, photo.pk, "review"])
        self.assertEqual(self.client.get(url).status_code, 200)
        self.assertEqual(
            self.client.post(url, {"revision": self.listing.revision}).status_code, 302
        )
        photo.refresh_from_db()
        self.assertEqual(photo.reviewed_by, self.admin_user)
        self.assertContains(self.client.get(detail), "Reviewed by admin: Yes")
        editor = get_user_model().objects.create_user(username="photo-editor", is_staff=True)
        editor.user_permissions.add(Permission.objects.get(codename="change_vehiclelisting"))
        self.client.force_login(editor)
        self.assertEqual(
            self.client.post(url, {"revision": self.listing.revision}).status_code, 403
        )
        with self.assertRaises(PermissionDenied):
            photo_services.admin_action(
                editor, self.listing.pk, photo.pk, self.listing.revision, "delete"
            )
