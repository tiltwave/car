"""Shared scheduling rules. Booking/return adapters are explicitly deferred to later cards."""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from django.db import transaction
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied, ValidationError

from . import services
from .models import (
    AvailabilityDateBlock,
    AvailabilityPolicy,
    AvailabilitySchedule,
    ListingEvent,
    VehicleListing,
)

ETHIOPIA = ZoneInfo("Africa/Addis_Ababa")
MAX_DATES = 1000
MAX_RENTAL_DAYS = 366  # Bound query work; not a half-day or hourly pricing rule.


@dataclass(frozen=True)
class Schedule:
    mode: str = "every_day"
    weekdays: tuple[int, ...] = ()
    blocked_dates: frozenset[date] = frozenset()


@dataclass(frozen=True)
class OccupiedPeriod:
    """Future pending/approved reservation including its snapshotted gap, not live policy."""

    pickup: datetime
    returned: datetime
    gap_hours: int
    with_driver: bool = True

    def __post_init__(self):
        if (
            timezone.is_naive(self.pickup)
            or timezone.is_naive(self.returned)
            or self.returned <= self.pickup
            or not 0 <= self.gap_hours <= 32767
            or type(self.with_driver) is not bool
        ):
            raise ValueError(
                "Occupied periods require aware ordered times and nonnegative gap hours."
            )


@dataclass(frozen=True)
class Commitments:
    periods: tuple[OccupiedPeriod, ...] = ()
    not_returned: bool = False
    integrated: bool = False


def get_commitments(listing):
    """MVP-007/010 must load DB reservations/return blocks under the listing lock here.

    Until wired, API results explicitly state that reservation checks are not integrated.
    Never call an availability preview a reservation or a guarantee of bookability.
    """
    return Commitments()


def get_policy():
    # Seeded by migration; fallback keeps tests after TransactionTestCase flush usable.
    return AvailabilityPolicy.objects.first() or AvailabilityPolicy()


def load_schedule(listing):
    row = AvailabilitySchedule.objects.filter(listing=listing).first()
    return Schedule(
        row.mode if row else "every_day",
        tuple(i for i in range(7) if row and row.weekday_mask & (1 << i)),
        frozenset(listing.date_blocks.values_list("date", flat=True)),
    )


def schedule_data(schedule):
    return {
        "mode": schedule.mode,
        "weekdays": list(schedule.weekdays),
        "blocked_dates": [d.isoformat() for d in sorted(schedule.blocked_dates)],
    }


def owner_data(listing):
    return {
        **schedule_data(load_schedule(listing)),
        "revision": listing.revision,
        "timezone": "Africa/Addis_Ababa",
        "gap_hours": get_policy().gap_hours,
        "reservation_checks_integrated": get_commitments(listing).integrated,
    }


def overlaps(start, end, other_start, other_end):
    # Half-open intervals: returning exactly at midnight does not occupy the next day.
    return start < other_end and other_start < end


def calendar_reasons(schedule, pickup, returned):
    start, end = pickup.astimezone(ETHIOPIA), returned.astimezone(ETHIOPIA)
    reasons = set()
    current = start.date()
    while current <= end.date():
        day_start = datetime.combine(current, time.min, ETHIOPIA)
        day_end = day_start + timedelta(days=1)
        segment_start, segment_end = max(start, day_start), min(end, day_end)
        if segment_start < segment_end:
            if current in schedule.blocked_dates:
                reasons.add("date_blocked")
            if schedule.mode == "selected_days" and current.weekday() not in schedule.weekdays:
                reasons.add("outside_schedule")
            if schedule.mode == "weekends":
                if current.weekday() == 4:
                    if segment_start < day_start + timedelta(hours=18):
                        reasons.add("outside_schedule")
                elif current.weekday() not in (5, 6):
                    reasons.add("outside_schedule")
        if current == end.date():
            break
        current += timedelta(days=1)
    return reasons


REASONS = {
    "listing_unavailable": "This listing is not currently approved and available to renters.",
    "driver_option_unavailable": "This car does not offer the selected driver option.",
    "pickup_in_past": "Choose a future pickup time.",
    "outside_schedule": "The entire rental must fit the owner's availability schedule.",
    "date_blocked": "An owner-blocked date overlaps this rental.",
    "return_hours": "Without-driver returns must be between 6 a.m. and 10 p.m. Ethiopia time.",
    "weekend_return_hours": "Without-driver weekend returns must be before Sunday at 10 p.m.",
    "reservation_overlap": "Another rental or its preparation gap conflicts with this period.",
    "not_returned": "The car is blocked because an administrator confirmed it has not returned.",
}


def return_reasons(schedule, returned, with_driver):
    returned = returned.astimezone(ETHIOPIA)
    reasons = set()
    if not with_driver:
        if not time(6) <= returned.time() <= time(22):
            reasons.add("return_hours")
        if schedule.mode == "weekends" and returned.weekday() == 6 and returned.time() >= time(22):
            reasons.add("weekend_return_hours")
    return reasons


def evaluate(
    schedule,
    pickup,
    days,
    with_driver,
    gap_hours,
    *,
    commitments=None,
    eligible=True,
    option_offered=True,
    now=None,
):
    commitments = commitments or Commitments()
    if timezone.is_naive(pickup):
        raise ValidationError({"pickup_at": "Include a timezone offset."})
    if type(days) is not int or not 1 <= days <= MAX_RENTAL_DAYS:
        raise ValidationError({"days": f"Choose 1–{MAX_RENTAL_DAYS} whole days."})
    if type(with_driver) is not bool or not 0 <= gap_hours <= 32767:
        raise ValidationError("Invalid driver option or gap hours.")
    pickup = pickup.astimezone(ETHIOPIA)
    try:
        returned = pickup + timedelta(days=days)
        next_available = returned + timedelta(hours=gap_hours)
    except OverflowError:
        raise ValidationError({"pickup_at": "Date is outside the supported range."}) from None
    reasons = calendar_reasons(schedule, pickup, returned)
    if pickup <= (now or timezone.now()):
        reasons.add("pickup_in_past")
    if not eligible:
        reasons.add("listing_unavailable")
    if not option_offered:
        reasons.add("driver_option_unavailable")
    return_clock = returned.time()
    reasons.update(return_reasons(schedule, returned, with_driver))
    if commitments.not_returned:
        reasons.add("not_returned")
    for period in commitments.periods:
        if overlaps(
            pickup,
            next_available,
            period.pickup,
            period.returned + timedelta(hours=period.gap_hours),
        ):
            reasons.add("reservation_overlap")
    return {
        "available": not reasons,
        "pickup_at": pickup,
        "return_at": returned,
        "gap_ends_at": next_available,
        "gap_hours": gap_hours,
        "days": days,
        "timezone": "Africa/Addis_Ababa",
        "reasons": [{"code": code, "message": REASONS[code]} for code in sorted(reasons)],
        "warnings": (
            [
                {
                    "code": "unusual_return_time",
                    "message": (
                        "Unusual return time. Admin should confirm arrangements before approval."
                    ),
                }
            ]
            if return_clock > time(20) or return_clock < time(6)
            else []
        ),
        "reservation_checks_integrated": commitments.integrated,
    }


def check_listing(listing, pickup_at, days, with_driver):
    return evaluate(
        load_schedule(listing),
        pickup_at,
        days,
        with_driver,
        get_policy().gap_hours,
        commitments=get_commitments(listing),
        eligible=VehicleListing.objects.public().filter(pk=listing.pk).exists(),
        option_offered=listing.offers_with_driver if with_driver else listing.offers_without_driver,
    )


def protect_commitments(schedule, commitments):
    # Only occupied rentals must fit; preparation gaps may extend outside owner availability.
    for period in commitments.periods:
        if calendar_reasons(schedule, period.pickup, period.returned) or return_reasons(
            schedule, period.returned, period.with_driver
        ):
            raise ValidationError("Resolve conflicting reservations before changing availability.")


@transaction.atomic
def save_schedule(credential, listing_id, revision, mode, weekdays, blocked_dates):
    services.lock_owner(credential.account_id, credential)
    listing = services.lock_listing(listing_id, credential.account_id, revision)
    if listing.status == "suspended":
        raise PermissionDenied("An administrator must restore this suspended listing first.")
    if mode not in AvailabilitySchedule.Mode.values:
        raise ValidationError({"mode": "Choose a supported availability mode."})
    if (
        any(type(d) is not int or not 0 <= d <= 6 for d in weekdays)
        or len(set(weekdays)) != len(weekdays)
        or (mode == "selected_days") != bool(weekdays)
    ):
        raise ValidationError({"weekdays": "Select weekdays only for Selected weekdays mode."})
    if len(blocked_dates) > MAX_DATES or any(type(d) is not date for d in blocked_dates):
        raise ValidationError({"blocked_dates": f"Supply at most {MAX_DATES} valid dates."})
    schedule = Schedule(mode, tuple(sorted(weekdays)), frozenset(blocked_dates))
    before = schedule_data(load_schedule(listing))
    after = schedule_data(schedule)
    if before == after:
        return listing
    protect_commitments(schedule, get_commitments(listing))
    AvailabilitySchedule.objects.update_or_create(
        listing=listing, defaults={"mode": mode, "weekday_mask": sum(1 << d for d in weekdays)}
    )
    listing.date_blocks.exclude(date__in=blocked_dates).delete()
    existing = set(listing.date_blocks.values_list("date", flat=True))
    AvailabilityDateBlock.objects.bulk_create(
        [AvailabilityDateBlock(listing=listing, date=d) for d in schedule.blocked_dates - existing]
    )
    listing.revision += 1
    listing.save(update_fields=["revision", "updated_at"])
    ListingEvent.objects.create(
        listing=listing,
        actor=credential.account.user,
        action="availability_updated",
        revision=listing.revision,
        changes={"availability": {"from": before, "to": after}},
    )
    return listing
