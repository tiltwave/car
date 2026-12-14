# Search and vehicle discovery — MVP-006

**Accepted:** The user confirmed all manual tests passed on 2026-09-20. MVP-006 is **Success**; this checklist remains available for regression testing.

## Start locally

From the repository root, with Docker Desktop running:

```sh
make deploy
```

In another terminal, start Next.js (unless it is already running):

```sh
make web-run
```

Open [Search](http://127.0.0.1:3000/) or [Results](http://127.0.0.1:3000/search). No account is required to browse. Use [Django Admin](http://localhost:8000/admin/) for setup; use your existing staff account. Do not reset or delete existing data to test this feature.

## Admin setup

Under **Vehicles**, the new sections are **Zones**, **Neighborhoods**, **Search policy**, and **Car promotion bonuses**.

- Migration `0005_discovery` creates three numbered, internal zones and one search policy. No real neighborhoods, car prices or promotions are invented.
- Add your actual neighborhood names, assigning each to a zone. New neighborhoods are active by default. Zones are internal grouping records, not geographic distance measurements; renters never see them.
- Open **Search policy → Search defaults and ranking**, choose an active default neighborhood, and save. Until one is configured, search works across all neighborhoods with equal location scores.
- Owner Add/Edit now uses the same active neighborhood list as search (**MVP-006A UI**), while the API/storage still keeps names as strings. Existing values outside the active list remain available only as that car's current saved location. The managed-reference migration remains pending. For transitional ranking, the city and neighborhood must exactly match a managed name after trimming outer spaces and ignoring case. Unmatched text remains visible and is ranked as other/unknown; it is not guessed or rewritten.
- Rename and deactivate are supported. However, renaming a managed neighborhood does **not** rewrite existing free-text car locations; those may stop matching until the explicit MVP-006A migration. The optional managed reference already protects any linked records.
- Deactivated neighborhoods disappear from new search selections; existing linked cars remain intact. Choose another default before deactivating the current default or its zone. Deletion is blocked for managed references, the default, or matching legacy car locations in admin; an unused neighborhood can be deleted. Time spent inactive does not override usage checks. Zones cannot be deleted while neighborhoods reference them.

## Manual checklist

Use test cars with known prices and schedules. Have at least one admin-approved, unpaused car with a photo, an active owner and a positive price for each offered driver option. Draft, pending, rejected, suspended, paused and photo-less cars are excluded. Owner edits require approval again.

1. **Simple search:** Open `/` signed out. Confirm only neighborhood, pickup date/time, return date/time and Search are shown as search controls. Pickup defaults to two days from today at 09:00 in Ethiopia; return defaults to the following day. Confirm Apple Inspired styling and no map.
2. **Dates:** Change pickup time and confirm return time follows it and cannot be edited independently. Select a later return date and search. For a three-day rental, verify the total is three times the stored daily price. Equal/earlier return dates and past pickup times must show an error, not results. Correct the fields and search again. On results only, pickup/return share one compact row when space permits; check complete time values (including AM/PM in a 12-hour browser), equal date/time text size, native picker/keyboard editing, both themes, and 200% zoom. Narrow layouts wrap rather than clip. The landing form stays unchanged.
3. **Neighborhoods:** Confirm active names appear, the configured default is selected and zones are not displayed. A chosen neighborhood changes ranking, not eligibility: matching cars in other neighborhoods can still appear. Test a car with unmatched free text; it must not disappear solely for that reason.
4. **Results/details:** Confirm cover photo, make/model/year, neighborhood, seats/transmission and **total ETB cost**. Open **View details and photos**. Only public owner name is shown—not email, phone, WhatsApp, admin notes or promotion scores. MVP-007 connects the Make reservation action to a separate review screen; no payment is collected.
5. **Driver and total-cost filters:** Test Any, With driver and Without driver. Any shows both available totals and filters/sorts by the cheaper available option. For example, a two-day rental at 1,000 ETB/day without a driver and 2,000 with a driver gives totals 2,000 and 4,000. A 3,000 maximum includes it under Any but excludes it under With driver. Select With driver to filter specifically by that cost. Reset returns the draft filter to its default; Apply updates results.
6. **Vehicle and more filters:** Select Economy/Sedan/SUV/Van, then test minimum seats, transmission, fuel, Excellent/Good/Fair and minimum model year. Multiple options within one group mean any of those options; different filter groups must all match. Check zero-results guidance and Clear/Reset filters. Reset preserves neighborhood and rental dates.
7. **Availability:** Block one date in a test car's requested interval via My cars → Manage → Availability; search must omit it. Test selected weekdays/weekends using the existing availability rules. At 23:00 pickup/return, a car offering both options may appear with a driver only; without-driver returns from 22:00 to before 06:00 are not allowed. Restore any test schedule changes afterward. These are schedule checks, **not actual reservation checks** yet.
8. **Promotion and sort:** In admin, add a **Car promotion bonus** for a test car (default zero; maximum 30). Recommended ranking can change, but the car's price must not change and no bonus bypasses filters/availability. Lowest total price and Newest model year ignore bonuses. Reset the bonus to zero after testing. A value of 31 must be rejected; changes are recorded in listing audit history.
9. **Ranking preview:** In Search policy, follow **Preview search ranking**. Enter dates/neighborhood, select a driver option and try weights adding to 100. Inspect location/price/condition/bonus/final scores. Preview is read-only: it must not save weights, change prices or add promotions. Invalid totals are rejected. Saving actual weights is a separate action on Search policy.
10. **Location lifecycle:** Add a uniquely named temporary neighborhood; active should default on. Confirm it appears in search. Deactivate it and confirm it disappears. Reactivate/rename it and confirm updated choices. If it is unused, delete only that temporary record. For a used neighborhood, confirm Delete is unavailable; deactivation remains possible after moving any default. Do not delete real car data to satisfy this test.
11. **URLs and accessibility:** Apply filters, copy the results URL into another tab and confirm the same search. Test browser Back/Forward, sorting and pagination if you have over 20 matching cars. Try both themes, phone width, 200% zoom, Tab/Shift+Tab, Enter submission, Space on checkboxes, Escape to close filters, and error focus. Controls and dates should not clip; filters should trap keyboard focus while open. Return to Apple Inspired if preferred.

## Results toolbar follow-up — MVP-006B

The original search card and landing page are unchanged. On `/search`, check:

1. No visible “Find your car” heading or My cars navigation link; Car Sharing and My account remain.
2. **Price, Type, Driver, More filters, Reset** and the **Sort** dropdown share one desktop row. On phones/zoom they wrap without clipping. Price still means total rental cost; its dialog retains that explanation.
3. Apply a price/type/driver filter, change sorting, and Reset. Dates and neighborhood stay selected; results and the shareable URL update normally. Test keyboard access and both themes.

MVP-006D shortens the sort choices to **Recommended**, **Total price**, and **Newest year**, with a dropdown sized to its longest label. Total price still sorts lowest first; Newest year still sorts newest model year first. The accessible label remains Sort by.

## API and ranking contract

- `GET /api/v1/vehicles/search/options/`: active neighborhood IDs/names, existing vehicle choices, server-computed defaults.
- `GET /api/v1/vehicles/search/`: public, no-store, paginated results (20/page). Query keys: `neighborhood`, `pickup_date`, `pickup_time`, `return_date`, `driver`, `min_total`, `max_total`, comma-separated `categories`, `conditions`, `fuel_types`, `min_seats`, `transmission`, `min_year`, `sort`, `page`. Dates use YYYY-MM-DD; times use HH:MM in Ethiopia. Missing dates receive defaults, rental length is 1–366 whole days. Driver is `any`, `with_driver` or `without_driver`; sort is `recommended`, `price` or `newest`.
- Response includes resolved search values, total option prices, count/page/page_size and `reservation_checks_integrated`. Private contacts, promotion bonus, score breakdown and zone records are not serialized. The public car contract still has stored daily prices for compatibility; the search UI and cost filters use totals.
- Search first applies publication, schedule, driver and user filters. Ranking is backend-only, shared by public search and admin preview:
  `score = location × 0.50 + price × 0.35 + condition × 0.15 + promotion`
- Location: 100 same neighborhood, 70 same internal zone, 30 other/unknown. No neighborhood/default means equal 30 for everyone. Price: `100 × cheapest qualifying total / this car's qualifying total`. Condition: Excellent 100, Good 75, Fair 50. Bonus: 0–30, zero when no bonus record exists. Admin weights must add to 100. Equal scores have a stable listing-ID tie-breaker.
- Any-driver cost filtering/ranking uses the cheapest **available** option; it is not an “either price falls within range” filter. The other available total is still displayed even if it exceeds the budget. Price scoring is recalculated for each filtered candidate set.
- Current inventory is deliberately evaluated as a small in-memory candidate set after database filtering; future large-scale search may need indexed/materialized availability. There are no distance, rating, paid-ad, payment, live-booking or owner-dropdown features in this card. Actual booking/return blocking will connect through the existing commitment adapter in the booking task.

## Automated checks

```sh
make test
make web-check
make web-build
```

With web/API/storage running:

```sh
make web-vehicle-test
cd frontend && npm run test:http
```

The real proxy vehicle smoke test verifies search with its disposable approved car and stored photo; it removes only its own fixtures. The backend suite covers ranking, lifecycle protection, defaults, privacy, filters, pagination and schedule/commitment integration. Do not run native and container backend test suites simultaneously.
