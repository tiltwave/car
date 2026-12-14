import hashlib
import json
from datetime import datetime, timedelta
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import DecimalValidator
from django.db import transaction
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.exceptions import APIException, PermissionDenied, ValidationError

from vehicles import availability
from vehicles.models import VehicleListing
from vehicles.services import lock_owner

from .models import CancellationReason, Reservation, ReservationEvent, ReservationSettings


class Conflict(APIException):
    status_code = 409
    default_detail = "Reservation changed. Reload before trying again."


def policy():
    return ReservationSettings.objects.first() or ReservationSettings()


def manage_allowed(user):
    return user.is_active and user.is_staff and user.has_perm("reservations.manage_reservations")


def commitments(listing, exclude=None):
    rows = (
        Reservation.objects.filter(listing=listing).exclude(number=exclude)
        if exclude
        else Reservation.objects.filter(listing=listing)
    )
    periods, blocked = [], False
    for row in rows.filter(status__in=["pending", "approved", "completed", "canceled"]):
        blocked = blocked or row.blocks_car
        if (
            row.status in ("pending", "approved")
            or row.return_outstanding
            or row.return_verified_at
        ):
            end = row.actual_return_at or row.return_at
            if row.return_verified_at and end + timedelta(hours=row.gap_hours) <= timezone.now():
                continue
            # Early returns may occur at the pickup instant; preserve the preparation interval.
            start = min(row.pickup_at, row.actual_pickup_at or row.pickup_at, end)
            end = max(end, start + timedelta(microseconds=1))
            periods.append(availability.OccupiedPeriod(start, end, row.gap_hours, row.with_driver))
    return availability.Commitments(tuple(periods), blocked, True)


def role_for(row, credential):
    if row.renter_id == credential.account_id:
        return "renter"
    if row.listing.owner_id == credential.account_id:
        return "owner"
    raise PermissionDenied("This reservation is not yours.")


def lock_parties(listing, renter_id, credential=None):
    for account_id in sorted({listing.owner_id, renter_id}, key=str):
        lock_owner(
            account_id, credential if credential and credential.account_id == account_id else None
        )


def locked_reservation(id, credential=None):
    ref = get_object_or_404(Reservation.objects.select_related("listing"), id=id)
    if credential:
        role_for(ref, credential)
    lock_parties(ref.listing, ref.renter_id, credential)
    VehicleListing.objects.select_for_update().get(pk=ref.listing_id)
    return (
        Reservation.objects.select_for_update()
        .select_related("listing__owner__user", "renter__user")
        .get(pk=ref.pk)
    )


def record(row, actor, action, before=None):
    row.revision += 1
    row.save()
    after = snapshot(row)
    event = ReservationEvent.objects.create(
        reservation=row,
        actor=actor,
        action=action,
        changes={"before": before or {}, "after": after},
    )
    from .notifications import enqueue

    enqueue(event)
    return row


def snapshot(row):
    return {
        key: str(getattr(row, key))
        for key in (
            "status",
            "return_at",
            "days",
            "total",
            "pickup_state",
            "actual_pickup_at",
            "pickup_verified_at",
            "actual_return_at",
            "return_verified_at",
            "pickup_instructions",
            "return_instructions",
            "return_outstanding",
            "cancellation_reason",
            "seen_at",
        )
    }


def check_revision(row, revision):
    if row.revision != revision:
        raise Conflict()


def rental_duration(pickup, returned):
    """Exact elapsed duration for admin display, not rounded billable days."""
    if returned is None or timezone.is_naive(returned) or returned < pickup:
        raise ValidationError("Choose a return date and time at or after pickup.")
    duration = returned - pickup
    hours, remainder = divmod(duration.seconds, 3600)
    minutes = remainder // 60
    parts = [f"{duration.days} day{'s' if duration.days != 1 else ''}"]
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    if minutes:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
    return ", ".join(parts)


def validate_total(value):
    """Validate money at the service boundary, not just in the admin form."""
    try:
        total = Decimal(str(value))
        if not total.is_finite() or total < 0:
            raise ValueError
        DecimalValidator(14, 2)(total)
    except (InvalidOperation, ValueError, DjangoValidationError):
        raise ValidationError(
            "Enter a nonnegative ETB total with at most two decimal places."
        ) from None
    return total.quantize(Decimal("0.01"))


def actual_time(value):
    """Admin records facts, including unusual timing; chronology is a review warning."""
    if not isinstance(value, datetime) or timezone.is_naive(value):
        raise ValidationError("Choose a valid actual date and time with a timezone.")
    return value


def handover_duration(row, returned=None):
    end = returned if returned is not None else row.actual_return_at or row.return_at
    start = (
        (row.actual_pickup_at or row.pickup_at)
        if returned is not None or row.actual_return_at
        else row.pickup_at
    )
    if end < start:
        return "Check actual pickup and return dates"
    return rental_duration(start, end)


def ensure_period(row, *, exclude=None, extension=False):
    result = availability.evaluate(
        availability.load_schedule(row.listing),
        row.pickup_at,
        row.days,
        row.with_driver,
        row.gap_hours,
        commitments=commitments(row.listing, exclude=exclude),
        # Schedule edits check the full rental but permit its original past pickup.
        now=row.pickup_at - timedelta(seconds=1) if extension else timezone.now(),
    )
    if not result["available"]:
        raise Conflict(" ".join(reason["message"] for reason in result["reasons"]))


@transaction.atomic
def create(credential, data):
    if data["account_id"] != credential.account_id:
        raise PermissionDenied("Account changed. Reload before reserving.")
    listing = get_object_or_404(VehicleListing, pk=data["listing_id"])
    lock_parties(listing, credential.account_id, credential)
    listing = (
        VehicleListing.objects.select_for_update().select_related("owner__user").get(pk=listing.pk)
    )
    fingerprint = hashlib.sha256(
        json.dumps(
            {k: str(v) for k, v in sorted(data.items()) if k != "request_key"}, sort_keys=True
        ).encode()
    ).hexdigest()
    existing = Reservation.objects.filter(
        renter_id=credential.account_id, request_key=data["request_key"]
    ).first()
    if existing:
        if existing.request_fingerprint != fingerprint:
            raise Conflict(
                "This request key was used for different details. Review your reservations."
            )
        return existing
    if listing.owner_id == credential.account_id:
        raise ValidationError("You cannot reserve your own car.")
    if not VehicleListing.objects.public().filter(pk=listing.pk).exists():
        raise Conflict("This car is not currently available to reserve.")
    option = "with_driver" if data["with_driver"] else "without_driver"
    if not getattr(listing, f"offers_{option}"):
        raise ValidationError("Choose a driver option offered by this car.")
    days = (data["return_date"] - data["pickup_date"]).days
    if not 1 <= days <= availability.MAX_RENTAL_DAYS:
        raise ValidationError("Choose 1–366 whole rental days.")
    pickup = datetime.combine(data["pickup_date"], data["pickup_time"], availability.ETHIOPIA)
    total = validate_total(getattr(listing, f"price_{option}") * days)
    if total != data["expected_total"]:
        raise Conflict("The price changed. Refresh the car summary and confirm the new total.")
    row = Reservation(
        listing=listing,
        renter_id=credential.account_id,
        request_key=data["request_key"],
        request_fingerprint=fingerprint,
        car_name=f"{listing.make} {listing.model} ({listing.model_year})",
        pickup_at=pickup,
        return_at=pickup + timedelta(days=days),
        days=days,
        with_driver=data["with_driver"],
        gap_hours=availability.get_policy().gap_hours,
        original_total=total,
        total=total,
        pickup_instructions=data.get("pickup_instructions", ""),
        return_instructions=data.get("return_instructions", ""),
    )
    ensure_period(row)
    row.save()
    ReservationEvent.objects.create(
        reservation=row,
        actor=credential.account.user,
        action="requested",
        changes={"after": snapshot(row)},
    )
    return row


def cancel_locked(row, actor, role, reason_id, explanation=""):
    now = timezone.now()
    if row.status not in ("pending", "approved") or row.return_verified_at:
        raise ValidationError("This reservation cannot be canceled.")
    if role != "admin" and (
        row.pickup_state == "collected"
        or now >= row.pickup_at
        or (role == "owner" and now > row.pickup_at - timedelta(hours=3))
    ):
        raise ValidationError("The cancellation deadline has passed. Contact the office.")
    reason = get_object_or_404(CancellationReason, pk=reason_id, active=True, **{role: True})
    before = snapshot(row)
    row.return_outstanding = row.status == "approved" and (
        row.pickup_state == "collected" or (row.pickup_state == "unknown" and now >= row.pickup_at)
    )
    row.status = "canceled"
    row.canceled_at, row.canceled_by, row.canceled_role = now, actor, role
    row.cancellation_reason, row.cancellation_explanation = reason.text, explanation
    return record(row, actor, "canceled", before)


@transaction.atomic
def cancel(credential, id, revision, reason_id, explanation="", account_id=None):
    if account_id is not None and account_id != credential.account_id:
        raise PermissionDenied("Account changed. Reload before canceling.")
    row = locked_reservation(id, credential)
    check_revision(row, revision)
    return cancel_locked(
        row, credential.account.user, role_for(row, credential), reason_id, explanation
    )


@transaction.atomic
def admin_action(actor, id, revision, action, **data):
    if not manage_allowed(actor):
        raise PermissionDenied("Reservation management permission required.")
    row = locked_reservation(id)
    check_revision(row, revision)
    now, before = timezone.now(), snapshot(row)
    if action == "cancel":
        return cancel_locked(
            row, actor, "admin", data.get("reason_id"), data.get("explanation", "")
        )
    if action == "seen":
        if row.status != "canceled":
            raise ValidationError("Only cancellations can be marked seen.")
        if row.seen_at:
            return row
        row.seen_at, row.seen_by = now, actor
    elif action in ("approve", "decline"):
        if row.status != "pending":
            raise ValidationError("Only pending requests can be approved or declined.")
        if action == "approve":
            if row.pickup_at <= now:
                raise ValidationError("Pickup is in the past. Decline this overdue request.")
            if (
                not row.renter.can_authenticate
                or not row.listing.owner.can_authenticate
                or not VehicleListing.objects.public().filter(pk=row.listing_id).exists()
            ):
                raise ValidationError("Resolve account/listing review flags before approval.")
            for field in ("pickup_instructions", "return_instructions"):
                value = data.get(field, "").strip()
                if not value:
                    raise ValidationError(
                        f"{field.replace('_', ' ').capitalize()} are required before approval."
                    )
                setattr(row, field, value)
            ensure_period(row, exclude=row.pk)
            row.confirmed_at, row.status = now, "approved"
        else:
            row.status = "declined"
    elif action in ("collected", "not_collected"):
        if row.status != "approved" and not row.return_outstanding and not row.return_verified_at:
            raise ValidationError(
                "Only approved or outstanding-return reservations need pickup verification."
            )
        if row.return_verified_at and action != "collected":
            raise ValidationError("A returned rental cannot be changed to not picked up.")
        if row.pickup_state == "collected" and action == "not_collected":
            raise ValidationError("A collected car must be resolved through return verification.")
        if action == "collected":
            row.actual_pickup_at = actual_time(
                data.get("actual_pickup_at", row.actual_pickup_at or now)
            )
        row.pickup_state = action
        row.pickup_verified_at = row.pickup_verified_at or now
        if row.status == "canceled" and action == "not_collected":
            row.return_outstanding = False
    elif action == "adjust_total":
        # Total-only corrections never reopen a reservation or change its dates/holds.
        row.total = validate_total(data.get("total"))
        if row.total == Decimal(before["total"]):
            return row
    elif action == "extend":
        # Retain the existing internal action key for schedule edits and email history.
        if row.status != "approved" or row.pickup_state != "collected" or row.return_verified_at:
            raise ValidationError(
                "Only an approved collected rental can change its scheduled return."
            )
        days = data.get("days")
        if "extension_return_at" in data:
            returned = data["extension_return_at"]
            rental_duration(row.pickup_at, returned)
            duration = returned - row.pickup_at
            if duration.seconds or duration.microseconds:
                raise ValidationError("Scheduled return must be whole 24-hour days from pickup.")
            days = duration.days
        if type(days) is not int or not 1 <= days <= 366 or days == row.days:
            raise ValidationError(
                "Choose a different scheduled return, from 1 to 366 whole days after pickup."
            )
        suggested = row.total
        if days > row.days:
            suggested = (row.total * Decimal(days) / Decimal(row.days)).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
        row.days, row.return_at = days, row.pickup_at + timedelta(days=days)
        if row.return_at <= now:
            raise ValidationError(
                "Scheduled return must be in the future. If the car is back, use Record return."
            )
        row.total = data.get("total") if data.get("total") is not None else suggested
        ensure_period(row, exclude=row.pk, extension=True)
    elif action == "return":
        if row.status != "approved" and not row.return_outstanding and not row.return_verified_at:
            raise ValidationError("There is no outstanding return to confirm.")
        actual = actual_time(data.get("actual_return_at", row.actual_return_at or now))
        row.actual_return_at = actual
        row.return_verified_at = row.return_verified_at or now
        row.pickup_state = "collected"
        row.pickup_verified_at = row.pickup_verified_at or now
        row.return_outstanding = False
        if row.status != "canceled":
            row.status = "completed"
        if data.get("total") is not None:
            row.total = data["total"]
    else:
        raise ValidationError("Unknown reservation action.")
    row.total = validate_total(row.total)
    return record(row, actor, action, before)


def review_flags(row):
    flags = []
    now = timezone.now()
    if row.actual_pickup_at and row.actual_pickup_at > now:
        flags.append("Actual pickup is in the future; check the recorded date.")
    if row.actual_pickup_at and row.actual_pickup_at < row.pickup_at:
        flags.append("Pickup recorded before the schedule; review early handover arrangements.")
    if row.actual_return_at:
        if row.actual_return_at > now:
            flags.append("Actual return is in the future; check the recorded date.")
        if not row.actual_pickup_at:
            flags.append("Actual pickup time is not recorded; confirm it with the owner or renter.")
        if row.actual_return_at < (row.actual_pickup_at or row.pickup_at):
            flags.append("Return is before pickup; review actual handover dates.")
    if not row.renter.can_authenticate or not row.listing.owner.can_authenticate:
        flags.append("Account inactive or unverified; review existing reservation.")
    if not VehicleListing.objects.public().filter(pk=row.listing_id).exists():
        flags.append("Listing paused or unpublished; review existing reservation.")
    if row.status == "pending" and row.pickup_at <= now:
        flags.append("Overdue pending approval; decline and arrange a new request.")
    if (
        row.status == "approved"
        and row.pickup_state != "collected"
        and now >= row.pickup_at + timedelta(hours=policy().pickup_grace_hours)
    ):
        flags.append("Pickup overdue. Verify collection; if not picked up, consider cancellation.")
    local_return = row.return_at.astimezone(availability.ETHIOPIA)
    if local_return.hour < 6 or (
        local_return.hour >= 20 and (local_return.hour > 20 or local_return.minute > 0)
    ):
        flags.append("Unusual return time; confirm handover arrangements.")
    if row.blocks_car:
        flags.append("Return verification outstanding: car blocked from new reservations.")
        if now > row.return_at + timedelta(hours=policy().return_grace_hours):
            flags.append(
                "Past the internal return grace cutoff. Review manually; no automatic fee."
            )
    if row.status in ("pending", "approved"):
        others = commitments(row.listing, exclude=row.pk)
        if others.not_returned or any(
            availability.overlaps(
                row.pickup_at, row.gap_ends_at, p.pickup, p.returned + timedelta(hours=p.gap_hours)
            )
            for p in others.periods
        ):
            flags.append(
                "Another rental/return affects this reservation. "
                "Resolve manually; not automatically canceled."
            )
    return flags
