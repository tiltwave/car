"""Local Next→Django vehicle HTTP checks; remove only uniquely owned probe fixtures."""

import json
import re
import secrets
import uuid
from datetime import datetime, time, timedelta
from http.cookiejar import CookieJar
from io import BytesIO
from urllib.error import HTTPError
from urllib.parse import urlsplit
from urllib.request import HTTPCookieProcessor, Request, build_opener

from django.conf import settings
from django.contrib.auth import get_user_model
from django.db import transaction
from PIL import Image

from accounts.models import Account, AccountEvent, EmailChallenge, LoginCredential, RateBucket
from accounts.services import keyed_digest
from reservations.models import CancellationReason, Reservation, ReservationEmail, ReservationEvent
from reservations.services import admin_action as reservation_action
from vehicles.availability import ETHIOPIA
from vehicles.models import ListingEvent, PhotoObject, VehicleListing, VehiclePhoto
from vehicles.photo_storage import cleanup_object
from vehicles.services import admin_change


def run(origin="http://127.0.0.1:3000", browser_review=False):
    target = urlsplit(origin)
    if (
        not settings.DEBUG
        or target.scheme != "http"
        or target.hostname not in {"localhost", "127.0.0.1"}
        or target.path
        or target.query
        or target.fragment
        or target.username
        or target.password
    ):
        raise RuntimeError("Only a local development origin is permitted.")
    marker = f"vehicle-web-smoke-{uuid.uuid4().hex}"
    users = []
    accounts = []
    # Fixed password only for this disposable local browser fixture; never a real account.
    password = "Local-photo-review-only-2026" if browser_review else secrets.token_urlsafe(24)

    def fixture(role, staff=False):
        email = f"{marker}-{role}@example.test"
        user = get_user_model().objects.create_user(
            username=f"{marker}-{role}",
            email=email,
            password=password,
            is_staff=staff,
            is_superuser=staff,
        )
        users.append((user.pk, email))
        if staff:
            return user
        account = Account.objects.create(
            user=user, name="Vehicle web smoke", email=email, email_verified=True
        )
        accounts.append((account.pk, email))
        return account

    def client():
        browser = build_opener(HTTPCookieProcessor(CookieJar()))

        def call(
            path,
            data=None,
            expected=200,
            csrf=True,
            method=None,
            request_origin=origin,
            photo=None,
            binary=False,
        ):
            headers = {"Origin": request_origin}
            body = json.dumps(data).encode() if data is not None else None
            if data is not None:
                headers["Content-Type"] = "application/json"
                if csrf:
                    headers["X-CSRFToken"] = call("accounts/csrf")["csrf_token"]
            if photo is not None:
                boundary = f"photo-{uuid.uuid4().hex}"
                body = (
                    (
                        f'--{boundary}\r\nContent-Disposition: form-data; name="revision"\r\n'
                        f"\r\n{data['revision']}\r\n"
                        f'--{boundary}\r\nContent-Disposition: form-data; name="photo"; '
                        'filename="smoke.jpg"\r\nContent-Type: image/jpeg\r\n\r\n'
                    ).encode()
                    + photo
                    + f"\r\n--{boundary}--\r\n".encode()
                )
                headers["Content-Type"] = f"multipart/form-data; boundary={boundary}"
            request = Request(
                f"{origin}/api/v1/{path}",
                data=body,
                headers=headers,
                method=method,
            )
            try:
                response = browser.open(request, timeout=20)
            except HTTPError as error:
                response = error
            with response:
                if response.status != expected:
                    raise AssertionError(f"{path}: expected HTTP {expected}, got {response.status}")
                assert "no-store" in response.headers.get("Cache-Control", "")
                return response.read() if binary else json.loads(response.read())

        return call

    try:
        owner, other, admin = fixture("owner"), fixture("other"), fixture("admin", staff=True)
        call, stranger = client(), client()
        stranger("vehicles/mine", expected=401)
        for request, account in ((call, owner), (stranger, other)):
            request(
                "accounts/login", {"email": account.email, "password": password, "client": "web"}
            )
        assert call("vehicles/mine")["count"] == 0
        options = call("vehicles/options")
        assert options["currency"] == "ETB" and len(options["categories"]) == 4
        payload = {
            "make": "Smoke Toyota",
            "model": "Yaris",
            "model_year": 2020,
            "category": "economy",
            "condition": "good",
            "seats": 5,
            "transmission": "automatic",
            "fuel_type": "petrol",
            "city": "Addis Ababa",
            "neighborhood": "Smoke test only",
            "offers_without_driver": True,
            "offers_with_driver": True,
            "price_without_driver": None,
            "price_with_driver": None,
        }
        call("vehicles/mine", payload, expected=403, csrf=False)
        call("vehicles/mine", payload, expected=403, request_origin="https://evil.example")
        call("vehicles/mine", {**payload, "seats": 0}, expected=400)
        car = call("vehicles/mine", payload, expected=201)
        assert car["status"] == "draft" and car["price_with_driver"] is None
        assert not any(key in car["owner"] for key in ("email", "phone_number", "whatsapp_number"))
        detail = f"vehicles/mine/{car['id']}"
        public = f"vehicles/{car['id']}"
        schedule_url = f"{detail}/availability"
        availability = call(schedule_url)
        assert availability["mode"] == "every_day"
        stranger(schedule_url, expected=404)
        today = datetime.now(ETHIOPIA).date()
        friday = today + timedelta(days=(4 - today.weekday()) % 7 + 7)
        saturday = friday + timedelta(days=1)
        pickup_at = datetime.combine(friday, time(18), ETHIOPIA).isoformat()
        schedule = {
            "revision": availability["revision"],
            "mode": "weekends",
            "weekdays": [],
            "blocked_dates": [saturday.isoformat()],
        }
        call(schedule_url, schedule, method="PUT", csrf=False, expected=403)
        availability = call(schedule_url, schedule, method="PUT")
        assert availability["blocked_dates"] == [saturday.isoformat()]
        call(schedule_url, schedule, method="PUT", expected=409)
        preview = call(
            f"{schedule_url}/check", {"pickup_at": pickup_at, "days": 2, "with_driver": True}
        )
        assert not preview["available"]
        assert any(reason["code"] == "date_blocked" for reason in preview["reasons"])
        assert preview["reservation_checks_integrated"]
        call(
            schedule_url,
            {
                "revision": availability["revision"],
                "mode": "every_day",
                "weekdays": [],
                "blocked_dates": [],
            },
            method="PUT",
        )
        car = call(detail)
        print(
            "PASS: proxied availability GET/PUT/preview, blocked dates, "
            "stale revisions, CSRF and owner isolation"
        )
        stranger(detail, expected=404)
        stranger(
            detail, {"revision": car["revision"], "city": "Other"}, expected=404, method="PATCH"
        )
        stranger(detail + "/submit", {"revision": car["revision"]}, expected=404)
        call(public, expected=404)
        assert stranger("vehicles/mine")["count"] == 0
        sample = BytesIO()
        Image.new("RGB", (1200, 800), (15, 118, 110)).save(sample, "JPEG")
        car = call(
            detail + "/photos", {"revision": car["revision"]}, photo=sample.getvalue(), expected=201
        )
        first_photo = car["photos"][0]
        private_photo = first_photo["url"].removeprefix("/api/v1/").rstrip("/")
        image = call(private_photo, binary=True)
        assert image.startswith(b"\xff\xd8")
        stranger(private_photo, expected=404)
        car = call(
            detail + "/photos", {"revision": car["revision"]}, photo=sample.getvalue(), expected=201
        )
        second_photo = next(photo for photo in car["photos"] if not photo["is_cover"])
        car = call(detail + f"/photos/{second_photo['id']}/cover", {"revision": car["revision"]})
        assert car["photos"][0]["id"] == second_photo["id"]
        car = call(detail + f"/photos/{first_photo['id']}/delete", {"revision": car["revision"]})
        call(private_photo, expected=404)
        print(
            "PASS: real multipart photo upload, private SeaweedFS bytes, "
            "cover, deletion and isolation"
        )
        suggestion = call(
            "vehicles/suggested-prices",
            {
                key: payload[key]
                for key in (
                    "category",
                    "condition",
                    "model_year",
                    "offers_without_driver",
                    "offers_with_driver",
                )
            },
        )
        assert suggestion["currency"] == "ETB"
        assert call(detail)["price_without_driver"] is None  # Suggestions never apply themselves.
        print(
            "PASS: cookie/CSRF proxy, choices, validation, blank prices, "
            "suggestions and owner isolation"
        )

        car = call(detail + "/submit", {"revision": car["revision"]})
        assert car["status"] == "pending"
        call(detail + "/resume", {"revision": car["revision"]}, expected=400)
        call(detail + "/submit", {"revision": car["revision"]}, expected=400)
        admin_change(
            admin, car["id"], car["revision"], {}, "reject", "Please update the neighborhood."
        )
        car = call(detail)
        assert car["status"] == "rejected" and "neighborhood" in car["review_note"]
        car = call(
            detail,
            {"revision": car["revision"], "neighborhood": "Updated test neighborhood"},
            method="PATCH",
        )
        car = call(detail + "/submit", {"revision": car["revision"]})
        admin_change(
            admin,
            car["id"],
            car["revision"],
            {"price_without_driver": "1000.00", "price_with_driver": "2000.00"},
            "approve",
        )
        car = call(detail)
        assert car["status"] == "approved" and car["price_with_driver"] == "2000.00"
        call(public)
        call(
            detail + f"/photos/{second_photo['id']}/delete",
            {"revision": car["revision"]},
            expected=400,
        )
        public_photo = call(public)["photos"][0]["url"].removeprefix("/api/v1/").rstrip("/")
        assert call(public_photo, binary=True).startswith(b"\xff\xd8")
        # Public search through the same Next proxy, including real stored photos.
        search_result = call("vehicles/search/")
        search_rows = search_result["results"]
        for page in range(2, (search_result["count"] + 19) // 20 + 1):
            search_rows += call(f"vehicles/search/?page={page}")["results"]
        search_car = next(row for row in search_rows if row["car"]["id"] == car["id"])
        assert search_car["total_without_driver"] == "1000.00"
        assert search_car["total_with_driver"] == "2000.00"
        assert search_car["car"]["photos"]
        assert "promotion_bonus" not in search_car and "zone" not in search_car["car"]
        booking_data = {
            "account_id": str(other.pk),
            "listing_id": car["id"],
            "request_key": str(uuid.uuid4()),
            "pickup_date": (today + timedelta(days=10)).isoformat(),
            "pickup_time": "09:00",
            "return_date": (today + timedelta(days=12)).isoformat(),
            "with_driver": True,
            "expected_total": "4000.00",
            "pickup_instructions": "Test hotel",
            "return_instructions": "Test hotel",
        }
        stranger("reservations", booking_data, expected=403, csrf=False)
        booking = stranger("reservations", booking_data, expected=201)
        assert stranger("reservations", booking_data, expected=201)["id"] == booking["id"]
        assert booking["status"] == "pending" and not other.phone_number
        stranger("reservations", {**booking_data, "request_key": str(uuid.uuid4())}, expected=409)
        summary_query = (
            f"?pickup_date={booking_data['pickup_date']}"
            f"&return_date={booking_data['return_date']}&pickup_time=09:00"
        )
        assert not call(public + "/rental-summary" + summary_query)["available"]
        assert call(f"reservations/{booking['id']}")["role"] == "owner"
        reservation_action(
            admin,
            booking["id"],
            booking["revision"],
            "approve",
            pickup_instructions="Test hotel",
            return_instructions="Test hotel",
        )
        booking = stranger(f"reservations/{booking['id']}")
        assert booking["status"] == "approved" and booking["total"] == "4000.00"
        reservation_action(
            admin, booking["id"], booking["revision"], "adjust_total", total="4100.00"
        )
        updated = stranger(f"reservations/{booking['id']}")
        assert updated["total"] == "4100.00" and updated["status"] == "approved"
        assert updated["pickup_at"] == booking["pickup_at"]
        assert updated["return_at"] == booking["return_at"]
        assert Reservation.objects.get(id=booking["id"]).original_total == 4000
        booking = updated
        reason = CancellationReason.objects.create(
            text="Smoke cancellation", renter=True, owner=True, admin=True
        )
        try:
            booking = stranger(
                f"reservations/{booking['id']}/cancel",
                {
                    "account_id": str(other.pk),
                    "revision": booking["revision"],
                    "reason_id": reason.pk,
                },
            )
            assert booking["status"] == "canceled" and booking["seen_at"] is None
            assert call(public + "/rental-summary" + summary_query)["available"]
            reservation_action(admin, booking["id"], booking["revision"], "seen")
        finally:
            reason.delete()
        print(
            "PASS: proxied reservation request/replay, overlapping hold, approval, "
            "total correction, owner access, cancellation and availability release"
        )
        if browser_review:
            print(f"Browser review account: {owner.email}", flush=True)
            print(f"Browser review URL: {origin}/my-cars/{car['id']}", flush=True)
            print(f"Reservation renter: {other.email}", flush=True)
            print(
                f"Reservation review URL: {origin}/reserve/{car['id']}{summary_query}", flush=True
            )
            input(
                "Press Enter when browser review is complete; only these fixtures will be removed. "
            )
            car = call(detail)
        old_revision = car["revision"]
        car = call(detail + "/pause", {"revision": car["revision"]})
        assert car["is_paused"] and car["status"] == "approved"
        call(public, expected=404)
        call(detail, {"revision": old_revision, "city": "Stale edit"}, expected=409, method="PATCH")
        car = call(detail + "/resume", {"revision": car["revision"]})
        call(public)
        car = call(
            detail,
            {
                "revision": car["revision"],
                "offers_without_driver": False,
                "price_without_driver": None,
            },
            method="PATCH",
        )
        assert car["status"] == "pending" and car["price_without_driver"] is None
        call(public, expected=404)
        call(detail + "/resume", {"revision": car["revision"]}, expected=400)
        car = call(detail + "/pause", {"revision": car["revision"]})
        admin_change(admin, car["id"], car["revision"], {}, "approve")
        car = call(detail)
        assert car["status"] == "approved" and car["is_paused"]
        call(public, expected=404)
        car = call(detail + "/resume", {"revision": car["revision"]})
        call(public)
        admin_change(admin, car["id"], car["revision"], {}, "suspend", "Smoke suspension.")
        car = call(detail)
        assert car["status"] == "suspended" and car["review_note"] == "Smoke suspension."
        call(
            detail,
            {"revision": car["revision"], "city": "Not allowed"},
            expected=403,
            method="PATCH",
        )
        call(public, expected=404)
        print(
            "PASS: review/rejection, admin pricing, pause/resume, reapproval, "
            "stale revisions and suspension"
        )

        for index in range(20):
            call("vehicles/mine", {**payload, "model": f"Pagination probe {index}"}, expected=201)
        page1, page2 = call("vehicles/mine?page=1"), call("vehicles/mine?page=2")
        assert page1["count"] == page2["count"] == 21
        assert len(page1["results"]) == 20 and len(page2["results"]) == 1
        assert page1["next"] and page2["previous"] and not page2["next"]
        call("accounts/logout", {})
        call("vehicles/mine", expected=401)
        call(detail, expected=401)
        print("PASS: proxied pagination and private API access revoked after logout")
    finally:
        # Cleanup is scoped twice: exact IDs and the unique email marker. No
        # global rates, pre-existing accounts, listings, mail or volumes are touched.
        if not re.fullmatch(r"vehicle-web-smoke-[0-9a-f]{32}", marker):
            raise RuntimeError("Invalid smoke fixture marker")
        with transaction.atomic():
            object_ids = []
            for account_id, email in accounts:
                account = (
                    Account.objects.select_for_update().filter(pk=account_id, email=email).first()
                )
                if account:
                    listing_ids = VehicleListing.objects.filter(owner=account).values_list(
                        "pk", flat=True
                    )
                    bookings = Reservation.objects.filter(listing_id__in=listing_ids)
                    ReservationEmail.objects.filter(event__reservation__in=bookings).delete()
                    ReservationEvent.objects.filter(reservation__in=bookings).delete()
                    bookings.delete()
                    ListingEvent.objects.filter(listing_id__in=listing_ids).delete()
                    photos = VehiclePhoto.objects.filter(listing_id__in=listing_ids)
                    object_ids.extend(photos.values_list("stored_object_id", flat=True))
                    photos.delete()
                    PhotoObject.objects.filter(pk__in=object_ids).update(state="delete")
                    VehicleListing.objects.filter(owner=account).delete()
                    LoginCredential.objects.filter(account=account).delete()
                    EmailChallenge.objects.filter(account=account).delete()
                    AccountEvent.objects.filter(account=account).delete()
                    account.delete()
                RateBucket.objects.filter(key=keyed_digest(f"password:{email}")).delete()
            for user_id, email in users:
                get_user_model().objects.filter(
                    pk=user_id, email=email, username__startswith=marker
                ).delete()
        for object_id in object_ids:
            if not cleanup_object(object_id):
                raise RuntimeError(f"Photo cleanup pending for smoke object {object_id}")
        print(
            "Cleaned only this run’s smoke accounts, cars and audit events; "
            "existing data preserved."
        )
