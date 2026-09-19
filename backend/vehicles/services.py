from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404
from rest_framework.exceptions import (
    APIException,
    AuthenticationFailed,
    PermissionDenied,
    ValidationError,
)

from accounts.models import Account, LoginCredential

from .models import ListingEvent, SuggestedRate, VehicleListing, age_band

EDITABLE_FIELDS = (
    "make",
    "model",
    "model_year",
    "category",
    "condition",
    "seats",
    "transmission",
    "fuel_type",
    "city",
    "neighborhood",
    "offers_without_driver",
    "offers_with_driver",
    "price_without_driver",
    "price_with_driver",
)


class RevisionConflict(APIException):
    status_code = 409
    default_detail = "This listing has changed. Reload it and retry with its latest revision."
    default_code = "revision_conflict"


def validate_listing(listing):
    try:
        listing.full_clean()
    except DjangoValidationError as exc:
        raise ValidationError(exc.message_dict) from None


def require_photos(listing):
    if listing.photos.count() < settings.VEHICLE_PHOTO_MIN_COUNT:
        raise ValidationError(
            f"At least {settings.VEHICLE_PHOTO_MIN_COUNT} photo(s) required "
            "before approval or making this car available."
        )


def lock_owner(account_id, credential=None):
    account = Account.objects.select_for_update().select_related("user").get(pk=account_id)
    if credential is not None and (
        not account.can_authenticate
        or credential.account_id != account.pk
        or not LoginCredential.objects.filter(pk=credential.pk, revoked_at=None).exists()
    ):
        raise AuthenticationFailed("Sign-in required.")
    return account


def lock_listing(listing_id, owner_id, revision):
    listing = get_object_or_404(
        VehicleListing.objects.select_for_update(), pk=listing_id, owner_id=owner_id
    )
    if listing.revision != revision:
        raise RevisionConflict()
    return listing


def snapshot(listing):
    return {
        key: str(value) if isinstance(value := getattr(listing, key), Decimal) else value
        for key in (*EDITABLE_FIELDS, "status", "is_paused")
    }


def save_event(listing, actor, action, before=None, note=""):
    validate_listing(listing)
    if before is not None:
        listing.revision += 1
    listing.save()
    after = snapshot(listing)
    changes = {
        key: {"from": (before or {}).get(key), "to": value}
        for key, value in after.items()
        if before is None or before[key] != value
    }
    ListingEvent.objects.create(
        listing=listing,
        actor=actor,
        action=action,
        revision=listing.revision,
        changes=changes,
        note=note,
    )
    return listing


def check_edit_fields(data):
    if set(data) - set(EDITABLE_FIELDS):
        raise ValidationError("Unsupported listing fields.")


@transaction.atomic
def create_listing(credential, data):
    check_edit_fields(data)
    owner = lock_owner(credential.account_id, credential)
    return save_event(VehicleListing(owner=owner, **data), owner.user, "owner_created")


@transaction.atomic
def edit_listing(credential, listing_id, revision, data):
    check_edit_fields(data)
    owner = lock_owner(credential.account_id, credential)
    listing = lock_listing(listing_id, owner.pk, revision)
    if listing.status == VehicleListing.Status.SUSPENDED:
        raise PermissionDenied("An administrator must restore this suspended listing first.")
    before = snapshot(listing)
    for key, value in data.items():
        setattr(listing, key, value)
    if snapshot(listing) == before:
        return listing
    if listing.status == VehicleListing.Status.APPROVED:
        listing.status = VehicleListing.Status.PENDING
        listing.review_note = ""
    return save_event(listing, owner.user, "owner_edited", before)


@transaction.atomic
def owner_transition(credential, listing_id, revision, action):
    owner = lock_owner(credential.account_id, credential)
    listing = lock_listing(listing_id, owner.pk, revision)
    before = snapshot(listing)
    if action == "submit":
        if listing.status not in (VehicleListing.Status.DRAFT, VehicleListing.Status.REJECTED):
            raise ValidationError("Only draft or rejected listings can be submitted.")
        listing.status = VehicleListing.Status.PENDING
        listing.review_note = ""
    elif action == "pause":
        listing.is_paused = True
    elif action == "resume":
        if listing.status != VehicleListing.Status.APPROVED:
            raise ValidationError("Only approved listings can be resumed.")
        require_photos(listing)
        listing.is_paused = False
    else:
        raise ValidationError("Unknown listing action.")
    if before == snapshot(listing):
        return listing
    return save_event(listing, owner.user, f"owner_{action}", before)


def check_admin(actor, action):
    if (
        not actor.is_active
        or not actor.is_staff
        or not actor.has_perm("vehicles.change_vehiclelisting")
    ):
        raise PermissionDenied("Vehicle change permission is required.")
    if action != "save" and not actor.has_perm("vehicles.manage_listings"):
        raise PermissionDenied("Vehicle lifecycle permission is required.")


def check_admin_availability(actor, listing, available_for_rental):
    if available_for_rental is not None:
        if type(available_for_rental) is not bool:
            raise ValidationError({"available_for_rental": "Choose Yes or No."})
        if available_for_rental != (not listing.is_paused):
            check_admin(actor, "availability")


def apply_admin(listing, owner, data, action, note, available_for_rental=None):
    check_edit_fields(data)
    for key, value in data.items():
        setattr(listing, key, value)
    if action == "approve":
        if listing.status != VehicleListing.Status.PENDING:
            raise ValidationError("Only pending listings can be approved.")
        if not owner.can_authenticate:
            raise ValidationError("Approval requires an active, email-verified owner.")
        require_photos(listing)
        listing.status = VehicleListing.Status.APPROVED
        listing.review_note = note
    elif action == "reject":
        if listing.status != VehicleListing.Status.PENDING:
            raise ValidationError("Only pending listings can be rejected.")
        if not note.strip():
            raise ValidationError("Enter a reason for rejection.")
        listing.status = VehicleListing.Status.REJECTED
        listing.review_note = note
    elif action == "suspend":
        if listing.status == VehicleListing.Status.SUSPENDED:
            raise ValidationError("Listing is already suspended.")
        if not note.strip():
            raise ValidationError("Enter a reason for suspension.")
        listing.status = VehicleListing.Status.SUSPENDED
        listing.review_note = note
    elif action == "restore":
        if listing.status != VehicleListing.Status.SUSPENDED:
            raise ValidationError("Only suspended listings can be restored.")
        listing.status = VehicleListing.Status.PENDING
        listing.review_note = note
    elif action != "save":
        raise ValidationError("Unknown admin action.")
    if available_for_rental is not None:
        if available_for_rental:
            require_photos(listing)
        if available_for_rental and (
            listing.status != VehicleListing.Status.APPROVED or not owner.can_authenticate
        ):
            raise ValidationError(
                {
                    "available_for_rental": (
                        "Yes requires an approved listing and an active, verified owner. "
                        "For a pending listing, select Approve pending listing as the decision. "
                        "Otherwise choose No."
                    )
                }
            )
        listing.is_paused = not available_for_rental
    validate_listing(listing)


@transaction.atomic
def admin_change(
    actor, listing_id, revision, data, action="save", note="", *, available_for_rental=None
):
    check_admin(actor, action)
    owner_id = get_object_or_404(VehicleListing, pk=listing_id).owner_id
    owner = lock_owner(owner_id)
    listing = lock_listing(listing_id, owner_id, revision)
    check_admin_availability(actor, listing, available_for_rental)
    before = snapshot(listing)
    apply_admin(listing, owner, data, action, note, available_for_rental)
    return save_event(listing, actor, f"admin_{action}", before, note)


def suggested_prices(data):
    band = age_band(data["model_year"])
    rate = SuggestedRate.objects.filter(
        category=data["category"], condition=data["condition"], age_band=band
    ).first()
    driver_rate = None
    if rate and rate.driver_allowance is not None:
        driver_rate = rate.daily_rate + rate.driver_allowance
    return {
        "currency": "ETB",
        "age_band": band,
        "price_without_driver": rate.daily_rate if rate and data["offers_without_driver"] else None,
        "price_with_driver": driver_rate if data["offers_with_driver"] else None,
        "rate_id": rate.pk if rate else None,
        "note": (
            "Suggestions only; owners or admins set the listing prices. Null means no suggestion."
        ),
    }
