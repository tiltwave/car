# Reservations and pricing — MVP-007 / MVP-008

Implementation covers reservation requests, admin approval, pickup/return verification,
cancellation and configurable notifications. No online payment collection. User manual
acceptance is tracked separately in `KANBAN.md`.

## Run and test

From the repository root, with Docker Desktop running:

```sh
make deploy
```

In a second terminal:

```sh
make web-run
```

Use `127.0.0.1` consistently for customer pages. Start at
[Search](http://127.0.0.1:3000/), then select a car → **Make reservation**.
Existing requests are under [My reservations](http://127.0.0.1:3000/reservations).
The list/details pages use compact spacing without a secondary Find a car or
Refresh status toolbar. Use the shared header's Car Sharing home link to find cars
or My reservations when signed in; reload the browser page to fetch the latest status. A failed
load/action offers Try again for explicit recovery. Pagination appears only when
there are additional pages.
Rental details and pickup/return instructions have no internal divider line;
separate reservations remain distinguished by their individual card borders.
Important messages appear in labeled banners at the top of each reservation card:
amber for pending approval, green for confirmed, soft red for canceled/declined,
and an informational highlight for completion/verified return or office-contact
guidance. Cancellation includes the actor, reason and any optional explanation.
Banners use one inline row, for example **Canceled by renter: Car no longer
needed**, without a visible reservation number or dash separators between the
status and reason, wrapping naturally on narrow screens without truncation.
The former Ethiopia-time/no-payment sentence is omitted from these cards; all
displayed times still use Ethiopia time and payment behavior is unchanged.
The [admin reservation queue](http://127.0.0.1:8000/admin/reservations/reservation/)
uses your existing Django staff login, not the customer login.

The admin Manage reservation page has no Action dropdown. Relevant controls appear
beside their information:

- Click the car name in the reservation heading to open that car's Django Admin page.
  The reservation number stays plain text; no availability/schedule link is added.
- **Update status:** approval/decline for pending requests, with handover instructions.
- **✎ Edit total:** enter the total and choose Save total; original price appears only when different.
- **Pickup box:** Scheduled pickup stays read-only. Select **Car picked up** in Pickup
  status to reveal Actual pickup date and time, initially now. Change it if handover
  happened earlier, then select **Confirm pickup update**. **Car not picked up** needs
  no actual date. Both choices are available before scheduled pickup.
- **Return box:** scheduled return with its edit pencil, a Return status dropdown,
  then read-only Rental days. Select **Car returned** to reveal Actual return date and
  time, initially now; change it if needed and select **Confirm return update**.
  The scheduled-return pencil lets admin shorten or extend collected rentals in
  whole-day increments, with conflict checks. Shortening keeps the total unless
  overridden; extending recalculates it. Handover confirmation saves actual time and
  status together, without rewriting scheduled dates or adding fees. Blank return-total
  override keeps the existing price. Rental days uses the schedule until actual return
  is recorded, then elapsed actual pickup-to-return duration (scheduled pickup is the
  fallback when legacy actual pickup is unknown).
- Saved actual timestamps display as read-only summaries with **✎ Edit**, a green
  **Pickup saved / Return saved** message and a collapsed form. Before recording a
  handover, the summary says **Not recorded**; open **Confirm pickup / Confirm return**.
  Actual timestamps remain editable after confirmation; save corrections explicitly.
  First verification timestamps remain unchanged; every correction has an actor/time
  and before/after audit entry. Existing actual pickup times are not invented during
  migration. Future or inconsistent actual times warn for review, rather than blocking
  admin. Early actual pickup expands the occupied interval; actual return plus the saved
  preparation gap determines release. Awaiting confirmation is a placeholder, not an
  undo action; this change does not introduce reopening returned rentals.
- **Cancel reservation:** expands the reason dropdown. Selecting a reason reveals
  optional Explanation and the red Confirm cancellation button. Opening/selecting
  does not cancel; only explicit confirmation does. Mark cancellation seen is separate.

### Quick check: actual pickup and return dates (MVP-008G/H)

Use a disposable approved test reservation, not a real trip:

1. Open **Manage reservation → Confirm pickup**. In Pickup status choose **Car picked up**. Actual pickup
   appears; change the suggested time to yesterday and select **Confirm pickup update**.
2. Check the visible saved Actual pickup date, green **Pickup saved** message and collapsed
   **✎ Edit** form. Reload to confirm persistence. Scheduled pickup/return and total are
   unchanged. A date earlier than the schedule produces an orange warning, not a block.
3. Open **Confirm return** and choose **Car returned**. Select the actual handover date/time, leave
   Total ETB blank, and choose **Confirm return update**. Check the completed status,
   saved actual time and unchanged price. Rental days reflects actual elapsed duration.
4. Use **✎ Edit** to correct either actual timestamp and confirm again. Reload to verify the correction;
   History should record both updates. Invalid/stale submissions open the form with red
   errors and keep the previous saved summary, without a success message for that section.
   Return availability follows the corrected actual
   return plus the reservation's saved preparation gap.

Selecting a status alone must never save. On a narrow screen, date controls should
stack without clipping; Tab and Enter should work with the same explicit confirmation.

Warnings on this page are orange; errors that prevent saving are red. Saved feedback
is green and reflects persisted data, not just selecting a dropdown. Handover submit
buttons show **Saving…** and prevent repeated clicks while the POST is underway.

Only one disclosure editor is open at a time. Each form
submits independently with CSRF and the loaded revision; invalid/stale inputs remain
in their section with errors.
Cancel edit discards its unsaved inputs and returns focus to the control. Contact
details, instructions, Admin help and History are collapsible; review warnings stay
visible. No timezone sentence is shown, but all dates still use Ethiopia time.
Changing either return-date input previews exact duration without saving or adding
fees; blank/invalid input clears the preview. Closing the editor restores the saved
duration. The original booked day count remains the pricing basis. No new billing
rules or automatic late fees were introduced by the admin redesign.

Automated checks (run from the root; both servers must be running for the last two):

```sh
make test
make web-check
make web-build
make web-auth-test
make web-vehicle-test
```

`web-vehicle-test` now also checks real reservation requests, replay protection,
conflicting holds, approval, owner access and cancellation through the Next proxy.
It creates and removes only its uniquely identified fixture users/cars/photos/
reservations/audit/outbox records. It does not delete pre-existing emails or data.
Private local test-notification files can remain in `backend/.local-emails/`.
Do not run native and container Django test suites simultaneously.

## Short combined manual test — MVP-007 and MVP-008

Use a test car and future dates. Sign in as `renter@example.com` (test password
`renter`, unless you changed it). Use your separate staff login for Django Admin.
No real emails are sent locally: inspect the saved message under
[Reservation emails](http://127.0.0.1:8000/admin/reservations/reservationemail/).
The **Sent** state locally means written to the private development mailbox, not
delivered to a real inbox.

1. **Request:** Open [Find a car](http://127.0.0.1:3000/), choose future dates,
   open a car and Make reservation. Check the total ETB and submit. Expect
   **Pending admin approval**, no payment screen and no confirmation email yet.
2. **Check the hold:** Search the same car/dates from a second tab. That car should
   no longer be available for that interval.
3. **Approve:** Open the [admin reservation queue](http://127.0.0.1:8000/admin/reservations/reservation/?queue=pending),
   then **Manage reservation → Update status**. Enter pickup and return instructions
   and choose Approve reservation.
   Refresh [My reservations](http://127.0.0.1:3000/reservations): it should say
   **Confirmed**, show the instructions and retain its agreed total. With email
   enabled, a confirmation message should appear in Reservation emails.
4. **Change price:** On that same admin Manage page, open **✎ Edit total**,
   enter a different total (for example 750 ETB) and choose Save total. Refresh
   the renter page: the new total should appear immediately, with the same dates
   and confirmed status; no extra acceptance step. Admin still shows the original
   agreed total, and History records the change. Check the updated-price email
   includes the previous and new totals.
5. **Check global email control:** In [Reservation settings](http://127.0.0.1:8000/admin/reservations/reservationsettings/1/change/),
   note the current choices. Temporarily clear **Send reservation emails globally**
   and save; expect a warning. Change the test reservation total again. The price
   must update, but no new email should be created. **Restore the settings you
   noted**, normally all enabled. This is global, not a renter preference; account
   verification/sign-in is unaffected. Events while disabled are not backfilled.
6. **Cancel:** Before pickup, cancel the test reservation as renter, selecting a
   reason. It immediately says canceled and releases the hold. Admin sees it under
   **Cancellations not seen**, receives an email when enabled, and can mark it seen
   without changing its canceled status.

Tell us whether all six passed. Both cards remain awaiting acceptance until then.
The automated tests below cover pickup, extension, late return, conflicts,
permissions, rounding and queued-email retry controls without waiting for real
rental dates or changing your computer clock:

```sh
docker compose exec -T api python manage.py test reservations
```

## Full manual checklist (optional deeper coverage)

Use a test renter and a different test owner. The car must be approved, unpaused,
have its required photos and positive prices. Choose future dates.

1. **Request and sign-in:** From search, open a car and select Make reservation.
   If signed out, sign in from that page. Your chosen dates return with you.
   Registration/code verification and optional password setup also preserve them.
   An emailed link opened in another tab signs you in there; return to your original
   reservation tab afterwards. Never submit automatically after sign-in.
2. **Review:** Dates/time are read-only. Select With driver or Without driver when
   both are offered. Confirm the matching **total ETB price** and rental duration.
   A phone is recommended, not required. Leave instructions empty or add hotel/
   meeting details. Check the confirmation box and submit once. Expect a reservation
   number and **Pending admin approval**, not a confirmed booking. No email is sent
   for submission and no money is collected. Your own car cannot be reserved.
3. **Pending hold:** Search for the same car/dates from another tab/customer. It must
   be unavailable, including its preparation gap. The owner must not be able to
   block dates that conflict with this request. Refreshing/resubmitting the same
   request key must not create another reservation.
4. **Admin approval:** In Reservations, choose the **Pending approval** work queue,
   then Manage reservation → Update status. Approval fails if either pickup or return instructions
   are blank. Fill them and approve. The renter’s refreshed reservation now says
   Confirmed and shows the instructions. If enabled, a confirmation email is saved
   to the private local mailbox. No real inbox delivery is configured by this task.
5. **Price preservation:** After reserving, changing a listing price does not change
   that reservation’s total. A request based on a stale price is rejected for review,
   never silently accepted at a different price. A paused/unpublished car or inactive
   account leaves existing reservations intact, with admin review flags.
6. **Renter cancellation:** Before pickup, open View reservation → Cancel reservation.
   A reason is required; explanation is optional, including for Other. Cancel takes
   effect immediately and releases the future hold. It appears in admin’s
   **Cancellations not seen** queue. Mark cancellation seen: record who/when without
   changing its canceled status. With notifications enabled, the admin email is
   queued independently of this acknowledgment.
7. **Owner cancellation/reasons:** Sign in as the owner, open My reservations and
   the corresponding request. Owner cancellation works until three hours before
   pickup, inclusive. After the deadline contact the office. Under Cancellation
   reasons, configure Active/Renter/Owner/Admin checkboxes; only appropriate choices
   appear. Renaming/deleting a reason does not rewrite already saved cancellations.
8. **Pickup queue:** After an approved reservation’s pickup time, it appears in
   **Verify pickup**. Open Manage reservation → Pickup status and choose Car picked up
   or Car not picked up. For Car picked up, check/change Actual pickup date and time,
   then select **Confirm pickup update**. Both choices are also available before pickup
   from the reservation page (the follow-up queue still starts at pickup time).
   The configurable
   pickup grace starts at one hour. After that deadline, the admin is advised to
   cancel a verified no-pickup; cancellation is a separate action, never automatic.
   Confirmed no-pickup cancellation releases the car without a preparation gap.
9. **Scheduled return/total:** For a collected, approved rental, open **✎ Edit scheduled
   return** in the Return box and enter the new scheduled return date/time. Rental days is
   read-only and updates automatically. Shorten or extend by whole 24-hour days
   from pickup (1–366 days total); the new return must still be in the future.
   Fractional-day edits are rejected without changing the booking.
   Blank total keeps the current amount when shortening. When extending, it
   recalculates from current total/current days; enter a total to override either.
   Check shortening 700 ETB/7 days to 5 days keeps 700 ETB. Extending that to
   6 days then gives 840 ETB. The original agreed total remains unchanged.
   Schedule edits do not confirm physical return; select **Car returned** if the car is back.
   Example: 700 ETB/7 days → 8 days suggests 800; override to 750, then extend to
   9 days and the new suggestion is 843.75. A conflicting reservation or preparation
   gap prevents extension; cancel the conflict explicitly before trying again.
   **✎ Edit total → Save total** works at any stage, including before pickup and
   after return/cancellation, without changing dates, status or availability.
   It preserves the original agreed total and audits actor/time/old/new values.
   A pending price correction sends no email until approval; a previously confirmed
   reservation sends a price-change email when enabled. No extra acceptance step.
   To change a pending total before approval, Save total first, then approve.
10. **Return/blocked car:** Once scheduled return passes, new bookings are blocked
    until admin resolves the physical return—even if pickup was never verified.
    **Verify return / blocked cars** lists it. Choose **Car returned** in Return status,
    enter the physical handover time and select **Confirm return update**.
    Actual return initially suggests now; select yesterday or another actual time if
    recording later. Current total is displayed; blank override keeps it.
    No late fee is added automatically. Confirming actual return makes the car
    eligible after its saved preparation gap, subject to its calendar. Later bookings
    affected by a late return are flagged for admin review, never auto-canceled.
    Canceling after collection does **not** release the physical-return block.
11. **Configuration/notifications:** Reservation settings controls global pickup and
    internal return-grace hours and each email type. Initial return grace is six hours;
    changing it affects guidance for open reservations, never charges or finalized
    totals. Approval/date-price emails go to the renter. Cancellation emails go to
    active staff with reservation-management permission and an email address.
    Essential emails default on and have no customer opt-out. The global master
    switch disables all reservation email types; each type also has its own global
    control. Disabling is discouraged and produces an admin warning. Account
    verification/sign-in email controls remain separate.
    Turning email off does not hide the cancellation queue. Restore settings after
    testing. Failed email rows can be retried from Reservation emails.
12. **Privacy and display:** A different unrelated customer cannot access your
    reservation URL. Signing out removes private data. Test narrow phone width,
    200% zoom, Tab/Enter, required-reason errors, both themes, and browser reload.
    Confirm there is no duplicate page toolbar, the shared header matches your login state,
    details/instructions sit side by side on wide screens and stack on phones,
    and long names/instructions wrap without horizontal scrolling.
    Check the top status banners for pending, confirmed, canceled, declined and
    completed reservations. A canceled rental with a verified return must retain
    both messages. Confirm cancellation actor/reason/explanation remain readable
    in both themes; status must be understandable without relying on color.
    No email/phone/WhatsApp, internal grace or admin flags appear in customer
    responses. Dates and times use Ethiopia time; no payment screen appears.

Steps 8–10 are time-dependent. Do not change your Mac clock or edit existing
reservation rows to speed them up. The `reservations` automated suite simulates
these boundaries against PostgreSQL without waiting a day:

```sh
docker compose exec -T api python manage.py test reservations
```

The small admin duration-preview script also has independent checks:

```sh
node --test backend/reservations/js_tests/*.test.cjs
```

## Rules and API

- An active, verified email account may reserve without a phone. A caller cannot
  rent their own car. Whole 24-hour days, 1–366 days, Ethiopia time, ETB only.
- `POST /api/v1/reservations/`: `account_id`, `listing_id`, UUID `request_key`,
  `pickup_date`, `pickup_time` (`HH:MM`), `return_date`, `with_driver`,
  `expected_total`; optional pickup/return instructions (2,000 characters each).
  Account ID binds the reviewed form to the current customer. A repeated identical
  request returns the same record; reusing its key for different input returns 409.
- `GET /api/v1/reservations/`: paginated owned/rented reservations (25/page).
  `GET /api/v1/reservations/<uuid>/`: own reservation, including role, permitted
  cancellation reasons and `can_cancel`. No other party’s contacts.
- `POST /api/v1/reservations/<uuid>/cancel/`: `account_id`, loaded `revision`,
  `reason_id`, optional `explanation`. Stale revisions return 409. Browser writes
  require the existing HttpOnly customer cookie and fresh CSRF; mobile uses the
  same API with its existing bearer credential. All responses are no-store.
- Requests/approval/extensions lock participant accounts in stable order, then the
  listing, then reservation. Availability previews are advisory; writes recheck under
  the listing lock. Search, details and owner previews read the same commitments.
- Pending requests do not expire. Once their pickup is past, admin must decline
  and arrange a new request rather than approve a past pickup.
- Preparation hours are snapshotted per reservation. Later global preparation
  changes affect new reservations only. Pickup/return grace guidance is live global
  configuration; no automatic cancellation, late fee or silent price changes.
- Renter cancels strictly before pickup; owner at least three hours before it;
  admin can cancel until return verification, including after collection. Admin
  can cancel earlier than the no-pickup suggestion deadline for other operational
  reasons. Required reason, optional explanation, separate seen-by-admin timestamp.
- Return verification and cancellation are separate. Unknown custody after pickup
  is conservative: cancellation still requires return verification, or explicit
  verification that the car was never collected. Late return flags subsequent
  reservations. The admin must resolve them explicitly.
- Admin permissions stay simple: active staff with `reservations.manage_reservations`
  can operate all reservation screens/configuration. Superusers already qualify.
  Do not grant customer accounts staff access. No generic reservation edits/deletes.
  Actor/time/before-after records preserve lifecycle and price changes.

## Email operations

Approval and date/price changes enqueue renter emails; cancellation event settings
enqueue admin emails. Requests do not send confirmation emails. An outbox row is
created in the same transaction as its event. Delivery follows commit, and failure
does not undo the reservation. Retry pending/failed rows via admin or:

```sh
docker compose exec -T api python manage.py send_reservation_emails
```

The command processes at most 100 intents per run. Production should schedule it
periodically; no scheduler/cloud deployment was created here. It uses the existing
Django email configuration and `ACCOUNT_EMAIL_ENABLED` deployment switch. Disabled,
dummy or console delivery leaves intents pending; private local file and configured
SMTP backends can deliver. Admin master/per-type toggles control both new intents
and retries: disabled types create no new intents, and existing unsent intents keep
their pending/failed state without adding attempts. Re-enable then retry to deliver
those retained intents; review old queued messages before retrying. Already-sent
mail cannot be recalled. Events occurring while disabled are not backfilled.
The retry command filters disabled types before its 100-intent limit so they cannot
starve enabled types. Recipient lists and message content are snapshotted at the event. SMTP retries
may duplicate an email after an ambiguous provider response; exactly-once mail is
not promised. Never print email bodies or contacts in logs.
