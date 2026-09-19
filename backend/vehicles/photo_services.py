from django.conf import settings
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from . import photo_storage, services
from .models import ListingEvent, PhotoObject, VehicleListing, VehiclePhoto
from .photo_images import normalize_photo


def owner_lock(credential, listing_id, revision):
    owner = services.lock_owner(credential.account_id, credential)
    listing = services.lock_listing(listing_id, owner.pk, revision)
    if listing.status == VehicleListing.Status.SUSPENDED:
        raise PermissionDenied("An administrator must restore this suspended listing first.")
    return listing


def event(listing, actor, action, photo, **details):
    listing.revision += 1
    listing.save(update_fields=["revision", "updated_at"])
    ListingEvent.objects.create(
        listing=listing,
        actor=actor,
        revision=listing.revision,
        action=action,
        changes={"photo_id": str(photo.pk), **details},
    )


def upload_photo(credential, listing_id, revision, upload):
    # Authorize before decoding or contacting object storage; recheck under lock before commit.
    with transaction.atomic():
        listing = owner_lock(credential, listing_id, revision)
        check_room(listing)
    content, width, height = normalize_photo(upload)
    obj = PhotoObject.objects.create()
    try:
        photo_storage.put(obj, content)
        with transaction.atomic():
            listing = owner_lock(credential, listing_id, revision)
            check_room(listing)
            obj = PhotoObject.objects.select_for_update().get(pk=obj.pk)
            photo = VehiclePhoto.objects.create(
                listing=listing,
                stored_object=obj,
                uploaded_by_id=credential.account.user_id,
                width=width,
                height=height,
                byte_size=len(content),
                is_cover=not listing.photos.exists(),
            )
            obj.state = PhotoObject.State.LIVE
            obj.save(update_fields=["state"])
            event(
                listing,
                credential.account.user,
                "photo_uploaded",
                photo,
                width=width,
                height=height,
                byte_size=len(content),
            )
            return listing
    except Exception:
        PhotoObject.objects.filter(pk=obj.pk, state=PhotoObject.State.PENDING).update(
            state=PhotoObject.State.DELETE
        )
        photo_storage.cleanup_object(obj.pk)
        raise


def check_room(listing):
    if listing.photos.count() >= settings.VEHICLE_PHOTO_MAX_COUNT:
        raise ValidationError(
            "Each car can have at most five photos. Delete a photo before adding another."
        )


def remove_photo(listing, photo, actor, *, admin=False):
    if (
        not admin
        and listing.status == VehicleListing.Status.APPROVED
        and listing.photos.count() <= settings.VEHICLE_PHOTO_MIN_COUNT
    ):
        raise ValidationError(
            f"Keep at least {settings.VEHICLE_PHOTO_MIN_COUNT} photo(s) on an approved car. "
            "Upload a replacement first."
        )
    obj = photo.stored_object
    event(
        listing,
        actor,
        "admin_photo_deleted" if admin else "photo_deleted",
        photo,
        uploaded_by_id=photo.uploaded_by_id,
        was_cover=photo.is_cover,
    )
    was_cover = photo.is_cover
    photo.delete()
    if was_cover:
        replacement = listing.photos.order_by("uploaded_at", "id").first()
        if replacement:
            replacement.is_cover = True
            replacement.save(update_fields=["is_cover"])
    obj.state = PhotoObject.State.DELETE
    obj.save(update_fields=["state"])
    transaction.on_commit(lambda: photo_storage.cleanup_object(obj.pk))


@transaction.atomic
def owner_action(credential, listing_id, photo_id, revision, action):
    listing = owner_lock(credential, listing_id, revision)
    photo = get_object_or_404(VehiclePhoto, pk=photo_id, listing=listing)
    if action == "delete":
        remove_photo(listing, photo, credential.account.user)
    elif action == "cover":
        if not photo.is_cover:
            listing.photos.filter(is_cover=True).update(is_cover=False)
            photo.is_cover = True
            photo.save(update_fields=["is_cover"])
            event(listing, credential.account.user, "photo_cover_changed", photo)
    else:
        raise ValidationError("Unknown photo action.")
    return listing


@transaction.atomic
def admin_action(actor, listing_id, photo_id, revision, action):
    services.check_admin(actor, "photos")
    owner_id = get_object_or_404(VehicleListing, pk=listing_id).owner_id
    services.lock_owner(owner_id)
    listing = services.lock_listing(listing_id, owner_id, revision)
    photo = get_object_or_404(VehiclePhoto, pk=photo_id, listing=listing)
    if action == "delete":
        remove_photo(listing, photo, actor, admin=True)
    elif action == "review":
        if photo.reviewed_at is None:
            photo.reviewed_by = actor
            photo.reviewed_at = timezone.now()
            photo.save(update_fields=["reviewed_by", "reviewed_at"])
            event(listing, actor, "admin_photo_reviewed", photo)
    else:
        raise ValidationError("Unknown photo action.")
    return listing
