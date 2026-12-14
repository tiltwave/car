from datetime import timedelta

from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils.formats import date_format
from django.utils.html import escape

from vehicles.availability import ETHIOPIA

from .tests import Fixtures


@override_settings(
    EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    PASSWORD_HASHERS=["django.contrib.auth.hashers.MD5PasswordHasher"],
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class HandoverFeedbackTests(Fixtures, TestCase):
    def page(self, row, data=None):
        self.client.force_login(self.admin)
        url = f"/admin/reservations/reservation/{row.id}/manage/"
        if data is not None:
            return self.client.post(url, data, follow=True)
        return self.client.get(url)

    def test_title_links_only_car_name_to_its_admin_page(self):
        row = self.reserve()
        response = self.page(row)
        car_url = reverse("admin:vehicles_vehiclelisting_change", args=[row.listing_id])
        self.assertContains(
            response,
            f'<h1>Reservation #{row.number} — <a href="{car_url}">{escape(row.car_name)}</a></h1>',
            html=True,
        )
        self.assertEqual(self.client.get(car_url).status_code, 200)
        # Car names remain escaped, even when the title includes HTML-like text.
        row.car_name = '<script>alert("car")</script>'
        row.save(update_fields=["car_name"])
        response = self.page(row)
        self.assertContains(response, escape(row.car_name))
        self.assertNotContains(response, row.car_name)

    def test_pickup_saved_date_and_collapsed_editor_with_orange_warning(self):
        row = self.approve(self.reserve())
        actual = row.pickup_at - timedelta(hours=1)
        response = self.page(
            row,
            {
                "revision": row.revision,
                "action": "collected",
                "actual_pickup_at": actual.astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M"),
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(
            response,
            "Actual pickup: <strong>"
            + date_format(actual.astimezone(ETHIOPIA), "M j, Y · g:i A")
            + "</strong>",
        )
        self.assertContains(response, 'class="reservation-success" role="status">✓ Pickup saved')
        self.assertContains(response, '<summary aria-label="Edit actual pickup">✎ Edit</summary>')
        self.assertNotContains(response, "data-editor open")
        self.assertContains(
            response,
            '<p class="reservation-warning"><strong>Warning:</strong> '
            'Pickup recorded before the schedule;',
        )
        self.assertNotContains(response, '<p class="errornote">Pickup recorded')
        self.assertContains(response, "Pickup saved.")
        self.assertNotContains(response, "Reservation updated.")
        row.refresh_from_db()
        self.assertEqual(row.actual_pickup_at, actual)
        # Reloading still shows the database-backed summary, without URL success flags.
        self.assertContains(self.page(row), 'role="status">✓ Pickup saved')

    def test_failed_correction_retains_saved_summary_and_opens_error_form(self):
        row = self.act(self.approve(self.reserve()), "collected", actual_pickup_at=self.pickup)
        attempted = self.pickup - timedelta(days=1)
        response = self.page(
            row,
            {
                "revision": row.revision - 1,
                "action": "collected",
                "actual_pickup_at": attempted.astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M"),
            },
        )
        self.assertContains(response, 'class="errornote" role="alert">Nothing was saved.')
        self.assertContains(response, "data-editor open")
        self.assertContains(
            response, 'value="' + attempted.astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M") + '"'
        )
        self.assertNotContains(response, 'role="status">✓ Pickup saved')
        row.refresh_from_db()
        self.assertEqual(row.actual_pickup_at, self.pickup)

    def test_return_saved_summary_and_no_fake_success_before_confirmation(self):
        row = self.approve(self.reserve())
        response = self.page(row)
        self.assertContains(response, "Actual return: <strong>Not recorded</strong>")
        self.assertNotContains(response, 'role="status">✓ Return saved')
        self.assertContains(
            response, '<summary aria-label="Edit actual return">✎ Confirm return</summary>'
        )
        response = self.page(
            row,
            {
                "revision": row.revision,
                "action": "return",
                "actual_return_at": row.return_at.astimezone(ETHIOPIA).strftime("%Y-%m-%dT%H:%M"),
            },
        )
        self.assertContains(response, 'role="status">✓ Return saved')
        self.assertContains(response, '<summary aria-label="Edit actual return">✎ Edit</summary>')
        self.assertNotContains(response, "data-duration-editor open")
        row.refresh_from_db()
        self.assertEqual(row.total, 700)

    def test_not_collected_has_status_feedback_without_inventing_actual_date(self):
        row = self.approve(self.reserve())
        response = self.page(row, {"revision": row.revision, "action": "not_collected"})
        self.assertContains(response, "✓ Pickup status saved — Car not picked up")
        self.assertContains(response, "Actual pickup: <strong>Not recorded</strong>")
        self.assertNotContains(response, "data-editor open")
        row.refresh_from_db()
        self.assertIsNone(row.actual_pickup_at)
