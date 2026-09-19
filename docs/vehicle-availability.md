# Vehicle availability — MVP-005

Owners can now set their recurring availability and block specific dates. Django owns all scheduling rules; the web screen calls the same API intended for mobile. This milestone does **not** create reservations, search results, charges, notifications or return-verification workflows. Its period checker is a preview, not a booking guarantee.

## Start locally

From the repository root, with Docker Desktop running:

```bash
make deploy
```

In another terminal (Node.js 24):

```bash
make web-run
```

Open [My cars](http://127.0.0.1:3000/my-cars), sign in, then choose **Manage car → Availability**. The route is `/my-cars/<car-id>/availability`. No copied API token is needed. Use a test car; do not change another owner's data.

## Manual acceptance checklist

Use future dates throughout. An approved, unpaused test car with at least one photo and positive prices for its offered driver options is needed for a preview that passes every current check. Draft cars may have schedules but will report that the listing is unavailable.

1. **Default and persistence:** Open Availability on a car with no saved schedule. Expect Every day, no blocked dates and 12 preparation hours unless admin has already changed the global setting. Reload: the default stays the same and existing car details/photos are untouched.
2. **Selected weekdays:** Choose Selected weekdays, try saving with none selected and expect a useful error. Select Monday and Tuesday, save, and reload. Both must remain selected. Availability edits must not send an approved car back for review. Check a future Monday 10:00 for one day: it fits. A Tuesday 10:00 rental for one day must fail because it also occupies Wednesday.
3. **Weekends:** Choose Weekends only and save. Check a future Friday 18:00 for two days with either offered driver option: it fits and returns Sunday 18:00. Friday 17:00 fails. A Sunday 00:00 pickup for one day with a driver may return exactly Monday 00:00. Without a driver, Saturday 22:00 for one day fails the stricter Sunday return limit; Saturday 21:00 for one day fits but shows the unusual-return warning.
4. **Date blocks:** Select a future date on the calendar, save and reload. It remains highlighted and appears in All blocked dates. A rental occupying any part of that date fails, even if its pickup is the previous date. Click it again or use Remove in All blocked dates, save and reload: the block disappears. Previous/next month navigation must retain unsaved selections. Non-highlighted dates still follow the recurring schedule; they are not necessarily available.
5. **Return hours and warnings:** Save Every day with no relevant date blocks. Check one-day rentals starting at 05:00, 06:00, 20:00, 21:00, 22:00 and 23:00 Ethiopia time. Without a driver, 05:00 and 23:00 fail; 06:00 through 22:00 are allowed. Returns at 21:00 and 22:00 also show a warning, not a hard rejection. With a driver all these times are allowed; before 06:00 or after 20:00 shows the warning. Only options actually offered by the car are displayed.
6. **Whole days and timezone:** Try 0, 1.5 or 367 days: invalid. One day returns exactly 24 hours after pickup, two days after 48 hours. The input and displayed return/preparation times explicitly use Ethiopia time, even on a Mac in another timezone. Preview does not change the car, create a reservation or charge money. Unsaved schedule changes disable Check saved availability until saved.
7. **Global preparation setting:** In [Django Admin](http://localhost:8000/admin/), open Vehicles → Global availability settings → Global availability settings. Record the current value, change it (for example from 12 to 24), and save. Load latest availability on two cars: both show the updated value; previews add that many hours to return. Restore the original value afterwards. This is a global change, not just a change to the test car. Negative/non-integer values fail. Two stale admin forms must not overwrite each other. Permission to view/change this model is required; owners cannot edit it through their API.
8. **Gap outside owner days:** Use Weekends only and preview Friday 18:00 for two days with the original 12-hour gap. The rental fits and preparation ends Monday 06:00; this is allowed. Monday is still outside the owner's rental schedule. The preparation-end timestamp does not promise that the car is bookable then. A block during preparation alone likewise does not invalidate the preceding rental.
9. **Conflicting edits:** Load the same availability screen in two tabs. Save a change in the first, then attempt a different save in the second. Expect a conflict, preserved unsaved inputs and an explicit Load latest availability action. Confirming that action discards the second tab's unsaved changes. Regular car/photo edits also share this revision protection. No automatic write retry occurs after a conflict or uncertain network outcome.
10. **Access and listing state:** Sign out and revisit the saved availability URL: no private details should appear. A second owner must not access the first owner's car. A suspended car cannot change its schedule. A paused or unpublished car must fail the period preview's listing check; scheduling must not bypass approval, pricing, photos or pause state.
11. **Appearance and accessibility:** Check Apple Inspired and Teal Classic through `/design/themes`, a phone-width window, 200% zoom, keyboard Tab/Shift+Tab, Space for calendar dates/checkboxes and Enter for form submission. The schedule/calendar comes before supporting cards on phones. Check error focus, visible selected-date/focus states, Save feedback and unsaved-change warnings on Back to car/reload. Restore Apple Inspired if preferred. Other navigation can discard unsaved work as the screen explains.

Report which step failed, if any. MVP-005 stays **Done, awaiting manual acceptance** until you confirm the checklist passes.

## API contract

All endpoints are private to the listing owner, use the existing account authentication, return `Cache-Control: no-store`, and enforce CSRF for browser writes.

- `GET /api/v1/vehicles/mine/<uuid>/availability/` returns mode, weekdays, blocked dates, shared listing revision, timezone, global gap and integration status.
- `PUT /api/v1/vehicles/mine/<uuid>/availability/` replaces the full schedule snapshot. Required fields: `revision`, `mode`, `weekdays`, `blocked_dates`. Modes: `every_day`, `weekends`, `selected_days`. Weekdays are Monday `0` through Sunday `6`; supply an empty array outside selected-days mode. Dates use `YYYY-MM-DD`. Send the revision just read; stale writes return 409. No-op saves preserve the revision. Other owner's IDs return 404.
- `POST /api/v1/vehicles/mine/<uuid>/availability/check/` accepts `pickup_at` with an explicit timezone offset, integer `days` and boolean `with_driver`. For example: `{"pickup_at":"2030-01-04T18:00:00+03:00","days":2,"with_driver":true}` (use a future date). It returns `available`, normalized pickup/return/preparation times, reasons, warnings and integration status. This is read-only despite using POST.

Work bounds: at most 1,000 blocked dates per car and 1–366 rental days per preview. Global gap accepts integer hours 0–32,767; 0 disables preparation time. These are validation bounds, not invented rental prices or a new payment policy. Blocks cover whole Ethiopia calendar days. Rental intervals are half-open: returning exactly at midnight does not occupy the next day. Only the rental interval must fit the owner's calendar; its preparation gap may extend beyond it.

## Operations and future integrations

Migration `vehicles.0003` adds schedule/date-block tables and seeds the singleton global policy at 12 hours without changing existing cars, accounts, photos or database volumes. Missing per-car schedule rows mean Every day. Admin changes use a revision-checked form and Django's standard audit log. Owner changes lock account then listing, increment the shared listing revision and write an `availability_updated` event.

`vehicles.availability` centralizes rules. Its tested `OccupiedPeriod`/`Commitments` inputs support conflicting pending/approved intervals, each reservation's own gap, and a confirmed-not-returned block. **The database adapter `get_commitments()` is intentionally not connected yet, so API results currently say `reservation_checks_integrated: false`.** Do not advertise overlap protection against live bookings until the reservation card supplies those rows under the same account/listing locking discipline.

MVP-007 must snapshot the current gap on each new reservation, hold dates immediately for pending requests, enforce overlaps atomically and protect existing reservations against schedule edits. Changing policy must not rewrite old reservations' gaps. MVP-010 supplies operational return state: unchecked returns remain assumed on time; confirmed non-return blocks new requests and flags affected subsequent reservations; recording actual return resolves that block and applies that reservation's saved gap. Cancellation, overdue pending handling and admin notifications remain on their own cards. No automatic cancellation or reservation expiry is introduced here.

## Automated verification

```bash
make test
make web-check
make web-build
make web-vehicle-test
```

The first command needs the API container running. The last also needs Next.js and creates/removes only uniquely named smoke accounts, cars and photo objects; existing data is preserved. Do not run native and container Django test suites simultaneously because they share the test database. Generated contracts come from `make web-api-generate`; do not edit schema types by hand.
