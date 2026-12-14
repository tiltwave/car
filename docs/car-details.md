# Public car details — MVP-006C

Accepted as Success: user confirmed UI manual testing and automated tests passed on 2026-09-26. **MVP-007 now connects actual reservation requests**; see [reservations](reservations.md). No payment collection.

## Run

From the repository root, start Docker Desktop, then run:

```sh
make deploy
make web-run
```

If both servers are already running, just open [Search cars](http://127.0.0.1:3000/search). No sign-in is required.

## Manual test

1. Search using a neighborhood and future dates. Choose a driver filter and a sort option. Note the car's **total rental cost**, not a daily rate.
2. Click a result's **photo**. It opens `/cars/<id>` in the same tab. Use **Back to results** and repeat using the **title**, then **View details and photos**. Neighborhood, dates, filters, sorting and results page number should be retained.
3. On a car with several photos, click each thumbnail. The large photo, selected thumbnail and photo count change. Clicking the large photo opens its full-size image in a new tab. Close that image tab afterwards.
4. Confirm **Make reservation** appears below the gallery, enabled after a live available rental summary loads. It opens a separate review/confirmation page; no request is created just by clicking the link. Unavailable rentals keep it disabled. No payment screen.
5. Confirm the rental summary shows the same pickup/return dates, pickup time, matching return time and total ETB cost as your search. Dates are **not editable** here. **Change dates in search** returns to the preserved search. When Driver is Any, both schedule-compatible offered prices can appear; choosing With driver or Without driver limits the summary to that option.
6. Confirm make/model/year, neighborhood/city, type, seats, transmission, fuel and condition. Click **View owner profile**. It shows the owner's name and public cars only—no email, phone, WhatsApp, admin notes or private listings. Open another owner's car and confirm the dates are carried along. Owners with more than 20 public cars have pagination.
7. Open a details URL directly without its `?…` query. The backend supplies default dates: pickup two days ahead at 09:00, return the next day. A nonexistent or hidden listing shows **Car unavailable**. Invalid/past dates show a message directing you back to search, rather than inventing a price. A public car whose schedule does not fit the dates stays visible but shows no available quote.
8. Try a phone-sized window, 200% zoom, Tab/Enter through links and thumbnail buttons, and both themes at `/design/themes`. On a phone, the order is photos → reservation button → rental summary → car information. There should be no horizontal page scrolling. Return to Apple Inspired afterwards if preferred.
9. Confirm existing search controls, landing search and owner My cars management still behave as before. Report any failures before marking this task Success.

## Implementation notes

- Public car/owner content is server rendered using the existing public API, without forwarding authentication. Private management routes are unchanged.
- `GET /api/v1/vehicles/<id>/rental-summary/` accepts `pickup_date`, `pickup_time`, `return_date`, and `driver` (`any`, `with_driver`, `without_driver`). Unknown fields are rejected. It is read-only and `no-store`.
- Search and details share `vehicles.discovery.rental_summary`, including backend decimal total pricing and existing schedule/driver/gap rules. No client-side pricing algorithm, reservation-state creation, or payment logic was added.
- Under MVP-007, `reservation_checks_integrated` is true: summary/search include pending/approved commitments and outstanding-return blocks. Previews do not hold a car; final checks repeat under the listing lock when requesting/approving/extending.
- Only whitelisted search parameters are carried across links. No arbitrary return URL, authentication proof, or private information is persisted.
- Public photos remain served through the existing access-controlled object-storage path. No photos, accounts or cars are created/deleted by this feature.

## Automated verification

```sh
npm run test:http

```

Use Node 24 for frontend commands. HTTP smoke uses existing public inventory read-only and skips the inventory-specific portion if no cars are public.
