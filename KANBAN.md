# Car Sharing MVP — Kanban Board

This board is the persistent source of truth for project work. Every AI agent or human contributor must update the relevant card directly while working.

## Current handoff — MVP-007/008 ready for combined manual testing

- **MVP-008I is Done, awaiting visual acceptance:** car name in the reservation heading links to that car's existing Django Admin page; reservation number remains plain text. No schedule link or permission changes. Five focused admin tests, Ruff and diff checks passed.

- **MVP-008H is Done, awaiting visual acceptance (2026-10-19):** Actual pickup/return now remain visible as saved summaries with Confirm/Edit disclosures and green saved feedback. Warnings orange, errors red (light/dark admin palette). Saving state prevents duplicate handover submits; failed edits retain inputs and old saved date without section success. `make test`: 219 passed; admin-script tests: 14 passed; Ruff and diff checks passed. No model/business-rule changes or existing data edits. Refresh Manage reservation; see `docs/reservations.md` quick check.

- **MVP-008G is Done, awaiting manual acceptance (2026-10-19):** Pickup/return status dropdowns reveal editable actual timestamps and save only on explicit confirmation. Dates default to now for new handovers; recorded actual dates can be corrected. Scheduled dates and prices stay unchanged. Nullable actual-pickup migration applied locally without backfilling existing reservations. `make test`: 215 passed; admin-script tests: 12 passed; Ruff, Django checks and migration drift checks passed. API ready. Live browser is at staff login, so authenticated visual check remains pending. Quick checklist: `docs/reservations.md` → actual pickup and return dates. Supersedes 008D/E/F handover UI below.

- **MVP-008F is Done, awaiting manual acceptance (2026-10-19):** Admin may now explicitly choose either pickup status before scheduled time. Removed the time gate in UI/service; dates, calendar interval and price remain unchanged. Admin coordinates early handover manually. Pickup-date editing remains separate. `make test`: 209 passed; admin-script tests: 8 passed. MVP-007/008 manual acceptance remains pending. Supersedes MVP-008E's disabled-before-time behavior below.

- **MVP-008E is Done, awaiting visual acceptance:** ✎ Edit now appears beside unconfirmed pickup status before pickup time. Opening it explains the scheduled start and shows disabled actions until then; refreshing at pickup time enables explicit confirmation. `make test`: 208 passed; admin-script tests: 8 passed. No model changes.

- **MVP-008D is Done, awaiting visual acceptance:** Return box keeps scheduled-return pencil, places Record return beside Actual return, and removes separate Return status. Read-only duration uses saved actual return after confirmation. Internal verification/blocking and models unchanged. `make test`: 207 passed; admin-script tests: 8 passed.

- **MVP-008C is Done, awaiting manual acceptance:** Edit scheduled return now supports shortening or extending approved collected rentals. Shortening keeps the total unless overridden; extension pricing, conflicts, audit/email and physical-return verification remain intact. `make test`: 206 passed; admin-script tests: 8 passed. Refresh Manage reservation; manual check in `docs/reservations.md` step 9.

- **MVP-008B is Done, awaiting visual acceptance:** removed Action dropdown in favor of contextual status/price/pickup controls, a boxed Return section with distinct scheduled/actual return forms, and expandable cancellation with explicit confirmation. Full backend suite: 202 passed; admin-script checks: 8 passed. Refresh Manage reservation. No database migration, pricing-rule change or production deployment.

- **MVP-008A is Done, awaiting visual acceptance:** compact admin summary with read-only Rental days after Pickup/Return. Changing Actual return previews exact duration without saving or adding fees; extensions derive whole-day duration under the backend lock. `make test`: 197 passed; duration-script tests: 4 passed. Refresh Manage reservation to review. No migration/data rewrite.

- **MVP-008 is Done, awaiting user acceptance:** admin total-only corrections preserve original price/history and reservation status; global essential-email master/per-type controls default on, warn against disabling and pause retries. No payments or customer opt-out. Local migration applied; 193 backend tests, TypeScript/55 frontend tests and live vehicle/reservation HTTP smoke passed. Six-step combined guide: `docs/reservations.md`. MVP-007 manual acceptance remains pending.

- **MVP-013G is Done, awaiting visual acceptance:** Find a car is always shown in the shared customer header, including landing and signed-out pages, linking to `/`. TypeScript, 55 tests and both-theme HTTP checks passed.

- **MVP-013F is Done, awaiting visual acceptance:** one renter-first `SiteHeader` now serves every customer page. Signed out: home/Sign in; signed in: My reservations/My account, with car management under My account. Configurable link data lives in `frontend/apps/web/lib/site-navigation.ts`. TypeScript, 55 frontend tests, production build, HTTP checks and browser login/logout/menu/mobile checks passed. Django Admin unchanged; MVP-007 manual acceptance remains pending.

- **MVP-006E is Done, awaiting visual acceptance:** results-only compact date/time controls retain equal text size and readable AM/PM; landing form unchanged. Web server started at `http://127.0.0.1:3000/search`. MVP-007 manual testing remains pending.

- **MVP-008 implementation authorized (2026-10-18):** User explicitly allowed combined MVP-007/008 manual testing and authorized implementation. This supersedes the earlier test-before-implementation checkpoint; MVP-007 acceptance is still pending. Manual guide: `docs/reservations.md`.

- **MVP-007B is Done, awaiting visual acceptance**: important reservation messages now appear in labeled semantic-color banners at the top of each card; canceled actor/reason/explanation and verified-return details retained. Removed the Ethiopia-time/payment sentence only from these cards. TypeScript, 52 frontend tests, both-theme contrast checks, production build and HTTP smoke passed. No backend/data changes.

- **MVP-007A is Done, awaiting visual acceptance**: removed the secondary reservation-page toolbar and tightened heading/card spacing; details use responsive columns. Main navigation and reservation behavior unchanged. TypeScript, 48 frontend tests, build and both-theme HTTP checks passed. Fresh signed-in browser review was blocked by a local login proxy connection reset; see card evidence.

- **MVP-007 is Done, awaiting user manual acceptance**: reservations, admin queues, handover verification and configurable notifications implemented. Four additive migrations applied locally. Verification: 182 backend tests, 48 frontend tests, TypeScript, production webpack build, account/vehicle HTTP integration and browser request/approval/cancellation checks passed. Manual guide: `docs/reservations.md`. Existing development data preserved; no production deployment or Git push.

- **MVP-006C and MVP-006D are Success**: user confirmed UI manual testing and automated tests passed on 2026-09-26. Both cards moved to completed tasks. Public details/owner profiles and compact sorting are accepted. MVP-007 now connects Make reservation under separate authorization; see its current card.

- **MVP-006 is Success**: user confirmed all manual tests passed on 2026-09-20. **MVP-006B is Done**, awaiting visual acceptance: results heading/My cars link removed, short filters and Sort share a desktop row. Original search card and landing page preserved. TypeScript, 42 tests, build, HTTP smoke and browser checks passed. The remaining MVP-006A managed-reference/data migration and actual bookings remain deferred.

- **MVP-013E is Done, awaiting visual acceptance**: detail-page Manage is inside the Car details card at the top right. Existing actions and upload guards unchanged. TypeScript, 37 frontend tests and production webpack build passed; manual check is step 3 in `docs/manage-car-menu.md`.

- **MVP-004B is Done, awaiting user visual acceptance**: removed the five photo-view guides and moved Choose a photo/upload/feedback above the gallery. Upload rules and stored photos unchanged. TypeScript, 37 frontend tests and production build passed; see `docs/vehicle-photos.md` step 1.

- **MVP-003B is Done, awaiting user manual acceptance**: conditions are Excellent, Good and Fair across the API/admin/web; existing Good values and prices are preserved. Migration applied; 140 backend tests and 37 frontend tests passed. Open My cars → Add a car, check the three choices, save a Fair draft and reopen it. No Fair prices were seeded.

- **MVP-013D is Done, awaiting user manual acceptance**: per-car Manage dropdowns and informational detail card implemented; owner navigation keeps My cars left and My account right. Read-only publication metadata uses backend rules. Verification: 136 backend tests, 36 frontend tests, production build, HTTP smoke and browser checks passed. Manual checklist: `docs/manage-car-menu.md`. Its acceptance is separate from MVP-005.

- **MVP-016 is Success**: user confirmed manual acceptance on 2026-09-18. The admin photo review queue is complete; card moved to completed tasks. Prior verification: 115 backend tests passed.

- **MVP-004 is Success**: user confirmed manual acceptance on 2026-09-18. Vehicle photo upload/management is complete; card moved to completed tasks. No cloud deployment was performed.
- **MVP-005 is Success**: user confirmed manual testing includes availability on 2026-09-19; moved to completed tasks. MVP-006 search/discovery uses those schedule rules; MVP-007 now integrates actual reservation commitments and physical-return blocking. Managed neighborhood references remain separate MVP-006A.

- **MVP-003A is Success**: Django Admin now uses **Available for rental: Yes/No**, with a matching green/red indicator and filter. Choose Yes alongside approval to publish; No pauses/hides. Automated and user manual verification passed. Existing listing data and the customer API are unchanged.

- **MVP-013C is Done**, awaiting user manual acceptance. Start at `http://127.0.0.1:3000/my-cars` after signing in. Owner list, add/edit, price suggestions, review submission, pause/resume and status/admin notes use the existing vehicle API. README contains an 11-step checklist. Photos remain MVP-004; no uploads or external deployment in this task.

- **MVP-013B is Done**, awaiting user manual acceptance. Start at `http://127.0.0.1:3000/register` or `/sign-in`. Registration, code/link verification, optional password setup, password/email sign-in and a private account summary are connected to Django. Local emails are private files in `backend/.local-emails/`, not real outbound mail. README contains the test checklist. Vehicle and photo UI remain separate work.

- **MVP-013A is Done**, awaiting user visual/interaction acceptance. Apple Inspired is the default and Teal Classic is the retained alternative. The theme example remains at `http://127.0.0.1:3000/design/themes`; `/` now redirects to `/sign-in` under MVP-013B. No vehicle/photo screens, native app or external deployment yet.

- MVP-004A is **Done**: local SeaweedFS and Compose startup are implemented and verified by Codex; user acceptance remains pending. R2 is selected for eventual cloud storage; no cloud resources were provisioned.
- MVP-016 now adds the cross-listing queue; existing individual photo review remains available in each listing's admin page under MVP-004.
- MVP-003 implementation is **Done**. User reported completing manual testing, but explicit confirmation that all tests passed is still pending before **Success**.
- MVP-004 is scoped to vehicle photos. Private trip photos and production cloud provisioning remain deferred.

## Workflow

`Backlog → Ready → Doing → Done → Success`

- **Backlog:** Identified but not yet sufficiently defined or prioritized.
- **Ready:** Scope and acceptance criteria are clear; work may begin.
- **Doing:** An owner has claimed the task and is actively working on it.
- **Done:** Implementation is complete, but independent verification or final acceptance is still pending.
- **Success:** Acceptance criteria have been verified and evidence is recorded.
- **Blocked:** A temporary state used when work cannot continue. The card must identify the blocker and what will unblock it.
- **Undone:** User-requested hold pending unfinished manual testing. Implementation and automated verification may be complete, but the task is not accepted. Wait for the user's test results before changing this status.

## Board rules

1. Claim a card before changing project files by moving it to **Doing** and filling in `Owner` and `Started`.
2. An owner updates `Progress`, `Notes`, and `Last updated` during the work. Do not maintain private or separate task state.
3. Record important decisions and deviations on the card when they happen.
4. Move a card to **Done** only when its implementation and documentation are complete.
5. Move a card to **Success** only after all acceptance criteria have been checked and verification evidence has been recorded.
6. If blocked, move the card to **Blocked** rather than silently abandoning it.
7. One card should have one active owner. Other agents may contribute only after coordinating with that owner and recording their contribution.
8. Do not start dependent cards before their dependencies reach **Success**, unless the card explicitly permits parallel work.

---

## Done

### MVP-008I — Reservation title links to its car

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-19
- **Progress:** 100% implementation
- **Scope:** Link only the car name in the admin reservation heading to its existing Django Admin vehicle page. Reservation number remains plain text. No schedule link, permissions or data changes.
- **Verification:** `docker compose exec -T api python manage.py test reservations.test_handover_feedback --noinput` — 5 passed, including exact heading/link target, destination response and escaped car names. Ruff and `git diff --check` passed.
- **Manual check:** Refresh Manage reservation, click its car name and confirm the matching car's Django Admin page opens.
- **Progress log:**
  - 2026-10-19 — Claimed authorized heading-link change, implemented the template-only link and regression test, updated guide and moved to Done after checks.

### MVP-008H — Saved handover summary and feedback

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-19
- **Progress:** 100% implementation; acceptance pending
- **Scope:** Show saved actual pickup/return timestamps with collapsed Edit controls and green saved feedback. Initial handovers show Not recorded and Confirm pickup/return. Orange warnings/red errors on reservation management, Saving/duplicate-submit guard, retained failed inputs. No business-rule/model/pricing changes.
- **Verification:** `make test` — 219 passed; `node --test backend/reservations/js_tests/*.test.cjs` — 14 passed; Ruff and `git diff --check` passed. Four new backend tests cover saved/collapsed summaries, warnings, stale correction/errors, return and no-pickup feedback; two new script tests cover Saving/repeat submit/back navigation and reset. No fresh authenticated browser visual check; user acceptance pending.
- **Manual check:** Refresh Manage reservation. Confirm a test pickup/return date: saved timestamp + green feedback remain and editor collapses. Edit/reload to confirm persistence. Warnings should be orange and validation failures red. See `docs/reservations.md` MVP-008G/H quick check.
- **Progress log:**
  - 2026-10-19 — Claimed user-approved follow-up; inspected current admin forms/scripts and instructions.
  - 2026-10-19 — Added persisted summaries, contextual success, scoped feedback palette and submit guard. Updated documentation and regression tests; moved to Done after all checks passed, not Success.

### MVP-008G — Handover status with editable actual dates

- **Status:** Done — awaiting user manual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-19
- **Progress:** 100% implementation; acceptance pending
- **Scope:** Implement approved pickup/return dropdown mockup. Selecting collected/returned reveals an editable actual timestamp, default now; explicit confirmation saves both. Add nullable actual pickup field without inventing legacy timestamps. Keep scheduled dates and price unchanged, allow handover before schedule and corrections to actual dates, preserve audit/permissions/revisions and preparation gap. Status reversal/clearing completed handover is not included; awaiting confirmation is a placeholder. Unusual actual chronology produces review warnings, not scheduled-time gates.
- **Verification:** `make test` — 215 passed (final run); `node --test backend/reservations/js_tests/*.test.cjs` — 12 passed; Ruff passed; `makemigrations --check --dry-run` — no changes; Django check — no issues; `/readyz/` ready. Separate local migration service applied 0006 successfully. No existing reservation timestamps were rewritten, no production deployment or Git push.
- **Manual check:** `docs/reservations.md` → Quick check: actual pickup and return dates. Browser reached admin login; authenticated visual verification not performed. MVP-007/008 combined acceptance remains pending.
- **Progress log:**
  - 2026-10-19 — Claimed after mockup approval; inspected model, services, admin and tests.
  - 2026-10-19 — Implemented/migrated actual pickup field, status/date forms and corrections, audit snapshots, elapsed-duration preview and physical-handover availability. Added six backend and four JS regression tests; updated contributor/manual instructions. Moved to Done after final verification, not Success.

### MVP-008F — Admin pickup confirmation before scheduled time

- **Status:** Done — awaiting user manual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-19
- **Progress:** 100% implementation
- **Scope:** User explicitly removed the scheduled-time restriction on admin pickup-status updates. Both pickup choices enabled and service time gate removed; permission, revision, audit and lifecycle protections retained. Status-only change: no dates, price, calendar or model changes. Admin handles early handover coordination.
- **Verification:** `make test`: 209 passed; `node --test backend/reservations/js_tests/*.test.cjs`: 8 passed. Ruff check/format and `git diff --check` passed after fixing an import-order warning. Tests cover both early choices, audit/time, unchanged schedule/price, permissions/stale revisions, no reversal after collection and cancellation/return protection. No authenticated browser visual review; acceptance pending.
- **Manual review:** Refresh the live Django Admin Manage reservation page. Pickup status → ✎ Edit → Car picked up or Car not picked up should save for an approved future booking. Dates and total stay unchanged; after collection the scheduled-return pencil appears.
- **Progress log:**
  - 2026-10-19 — Claimed approved removal of pickup-time restriction; checked UI and service tests.
  - 2026-10-19 — Removed only the timing gate, updated tests/instructions and verified backend/script suites. No migration or existing reservation edits.

### MVP-008E — Discoverable pickup-status pencil

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-19
- **Progress:** 100% implementation
- **Scope:** Show ✎ Edit beside unconfirmed pickup status on approved/outstanding-return reservations, including before pickup time. Explain timing inside the editor and disable unavailable actions. Preserve explicit submission, backend timing/lifecycle guards, models and pricing. Early pickup/date editing remains unimplemented.
- **Verification:** `make test`: 208 passed; `node --test backend/reservations/js_tests/*.test.cjs`: 8 passed. Ruff format/check and `git diff --check` passed. Added boundary regression for visible pencil, disabled/explained future actions, forged early POST rejection, exact-time confirmation and collected-state hiding. No authenticated browser review; user visual acceptance pending.
- **Manual review:** Refresh Manage reservation for an approved future booking. Click ✎ Edit beside Pickup status; verify both choices and the available-from explanation appear. At pickup time, refresh and explicitly choose Car picked up or Car not picked up.
- **Progress log:**
  - 2026-10-19 — Claimed user-approved pickup pencil UI; separated control visibility from permission to confirm pickup.
  - 2026-10-19 — Updated template, tests and instructions. Completed automated checks and moved to Done; no existing reservation or model changes.

### MVP-008D — Simplify actual-return display

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-18
- **Progress:** 100% implementation
- **Scope:** Retained scheduled-return pencil. Moved Record return beside Actual return and removed the separate Return status display/context. Explicit confirmation, actual-date duration, internal verification/blocking, pricing and all lifecycle guards preserved. No model/schema change.
- **Verification:** `make test`: 207 passed. `node --test backend/reservations/js_tests/*.test.cjs`: 8 passed. Ruff check/format and `git diff --check` passed. Added early-return UI/POST regression covering placement, no mutation on viewing, future-date rejection, explicit save, actual duration and unchanged price. Authenticated browser visual review not performed; user acceptance pending.
- **Manual review:** Refresh Manage reservation. Confirm scheduled-return edit remains, Actual return shows Not recorded or saved time, and Return status is absent. After pickup time, use Record return → Confirm return to record physical handover. Confirm Rental days updates without automatic price changes.
- **Progress log:**
  - 2026-10-18 — Claimed approved admin UI simplification; inspected template, context and regression checks.
  - 2026-10-18 — Updated display, labels, guidance and regression tests. Completed automated checks; moved to Done without changing models, existing reservations or production.

### MVP-008C — Shorten or extend scheduled return

- **Status:** Done — awaiting user manual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-18
- **Progress:** 100% implementation
- **Scope:** Admin may shorten or extend an approved collected rental through Edit scheduled return. Keep whole-day/future-return validation, locked conflict checks, revisions, audit and notification controls. Shortening preserves the current total unless explicitly overridden; extensions retain current-total/current-days pricing. Actual handover remains Verify return. No migration or customer date-editing changes.
- **Verification:** `docker compose exec -T api python manage.py test reservations --noinput`: 44 passed. `make test`: 206 passed. `node --test backend/reservations/js_tests/*.test.cjs`: 8 passed. Ruff format/check and `git diff --check` passed. Existing data preserved; no production deployment. Authenticated browser review not performed; manual acceptance remains pending.
- **Manual review:** On an approved collected test rental, use Edit scheduled return to select an earlier future whole-day return; leave total blank and confirm the total stays unchanged while Rental days updates. Test an explicit total override and a later extension. If the car is already back, use Verify return instead. See `docs/reservations.md` step 9.
- **Progress log:**
  - 2026-10-18 — Claimed user-authorized change; inspected service, contextual admin controls, pricing tests and notification handling.
  - 2026-10-18 — Implemented earlier/later scheduled return and retained shortening total/optional override. Added four regression tests covering admin POST, pricing, audit/email, physical-return blocking and invalid/stale/unauthorized edits.
  - 2026-10-18 — Updated guidance and completed 206 backend/8 interaction-script checks; moved to Done pending user acceptance.

### MVP-008B — Contextual reservation controls

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-18
- **Progress:** 100% implementation
- **Scope:** Removed Action dropdown. Inline status/total controls; scheduled-return pencil uses extension rules. Pickup status and Verify pickup; boxed Return with scheduled date, actual date, read-only duration and return status last, Verify return. Expandable cancellation shows optional explanation and explicit confirm only after a reason is selected. Relevant controls only; permissions, CSRF, revisions, audit, pricing and availability rules preserved.
- **Verification:** `make test`: 202 passed, including 40 reservation tests; `node --test backend/reservations/js_tests/*.test.cjs`: 8 passed. Ruff checks/format and `git diff --check` passed. New control script serves HTTP 200. Django HTML/form and script behavior tested; authenticated browser visual acceptance remains pending. Existing data preserved; no migration or production deployment.
- **Manual review:** Open Manage reservation. Check status/price controls, separate scheduled/actual return forms and read-only duration; cancel an edit to discard changes. Expand Cancel reservation, choose a reason, verify optional explanation and red confirmation appear; opening/selecting alone must not cancel. See `docs/reservations.md` for stage-specific workflows.
- **Progress log:**
  - 2026-10-18 — Claimed full user-authorized redesign. Inspected existing forms/template/preview and retained backend rules.
  - 2026-10-18 — Implemented contextual forms and visibility, distinct return dates, boxed summary, independent error recovery and cancellation disclosure. Added five backend tests and three control-script tests; updated duration tests.
  - 2026-10-18 — Completed 202 backend and 8 script checks, updated documentation and moved to Done awaiting user acceptance.

### MVP-008A — Compact reservation administration

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-18
- **Progress:** 100% implementation
- **Scope:** Compact stacked Status/Total/Pickup/Return/Rental days/Collection; original total only when different; collapsed Contact details/Admin help; visible warnings; no timezone sentence or Total ETB helper paragraph. Cancel dropdown and Explanation labels red. No editable day-count field.
- **Behavior:** Authenticated no-store backend preview updates exact days/hours/minutes when Actual return changes; display only until Apply. Saved physical return is shown after reload; booked days remain the pricing basis without automatic late fees. Extension derives whole 24-hour days from submitted return date under the reservation lock, with existing price overrides and conflict checks. No customer changes, database migrations or existing data rewrites.
- **Verification:** `make test`: 197 passed; targeted reservations: 35 passed. `node --test backend/reservations/js_tests/admin-duration.test.cjs`: 4 passed (live update wiring, invalid input, stale responses, expired sessions). Ruff checks/format and `git diff --check` passed; local script serves HTTP 200. Authenticated browser visual review not performed because available admin tabs require login.
- **Progress log:**
  - 2026-10-18 — Implemented approved compact layout, labels and collapsed guidance; 31 reservation tests passed. Deferred ambiguous billing changes.
  - 2026-10-18 — User explicitly confirmed read-only Rental days moves after Pickup/Return and updates with Actual return. Removed editable input, added backend duration preview and date-driven admin extension, preserving manual actual-return pricing. Corrected timezone expectations in new tests; all final checks passed. Moved to Done; manual acceptance still pending.

### MVP-008 — Admin pricing and essential reservation email controls

- **Status:** Done — awaiting combined MVP-007/008 user manual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-18
- **Progress:** 100% implementation
- **Authorization:** User authorized implementation and combined MVP-007/008 manual acceptance while MVP-007 remains Done.
- **Scope:** ETB totals only, no payments. Admin total-only corrections at any stage without another acceptance workflow; preserve original total, audit history, dates/status/holds. Preserve current-total/current-days extension calculation and manual return charges. Global email master/per-type controls default on, warnings against disabling essential mail, no customer opt-out. Existing recipients and authentication email behavior retained.
- **Acceptance evidence:** `make test` passed 193 tests, including 11 new pricing/email tests; `make web-check` passed TypeScript and 55 tests. `make web-vehicle-test` passed real Next/API/PostgreSQL/SeaweedFS flows including approved pre-pickup total correction, unchanged dates/status and original-price preservation; only unique fixtures cleaned. Ruff checks/format and `git diff --check` passed. `makemigrations --check --dry-run`: no changes; migration 0005 applied via separate local migration service. No fresh frontend build/browser visual run for this backend/admin-only change; Django admin rendering/forms covered by tests.
- **Handoff:** Six-step core guide in `docs/reservations.md`; full checklist retained. Existing accounts, cars, reservations, object storage and per-type email choices preserved. No production deployment or Git push. Email remains local/private-file delivery. MVP-007 and MVP-008 are not Success until user acceptance.
- **Progress log:**
  - 2026-10-18 — Claimed authorized MVP-008 and reviewed overlap with MVP-007; reused locked pricing/outbox services.
  - 2026-10-18 — Added audited total corrections, finite/nonnegative money validation, original/current admin display, global email master and per-type retry gates. Disabled types do not starve enabled types in retry batches. No confirmation email for pending price changes; confirmed price updates include previous/new totals.
  - 2026-10-18 — Applied additive migration, completed automated and live integration checks, updated README/AGENTS and combined manual guide. Moved to Done awaiting user tests.

### MVP-013G — Always-visible Find a car link

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-18
- **Progress:** 100%
- **Scope:** Find a car appears in shared header on every customer page, signed in or out, including landing. Links to `/`; no auth/backend changes.
- **Verification:** `make web-check` passed TypeScript and 55 tests; `cd frontend && npm run test:http` passed, including always-visible link assertions across customer pages in both themes. `git diff --check` passed. No new build/browser run for this small link-only follow-up.
- **Progress log:**
  - 2026-10-18 — Claimed and completed authorized update using shared navigation data. Updated instructions/manual guide and regression assertions. Existing local server retained; MVP-007 acceptance still pending.

### MVP-013F — Shared renter-first customer header

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-18
- **Progress:** 100% implementation
- **Scope:** One configurable header across customer pages. Home brand remains; signed out shows Sign in only, signed in shows My reservations and My account. Account overview/My cars/Add a car appear in the My account dropdown. Django Admin/backend rules unchanged.
- **Implementation:** Mounted `SiteHeader` once in root layout; removed duplicate public/auth/search/owner/theme headers and obsolete `OwnerNavigation`. Shared link configuration, real no-store session checks, route/focus/pageshow/visibility refresh, successful-login/redemption/logout signals and 401 invalidation. No credentials/profile data in SSR or persistent browser storage. Retained native links, accessible dropdown, outside-click/focus dismissal, Arrow Down/Escape and both themes. My account content prioritizes reservations.
- **Verification:** `make web-check` passed TypeScript and 55 tests (three new navigation/session cases); `cd frontend && npm run build --workspace @carsharing/web -- --webpack` passed; `cd frontend && npm run test:http` passed, checking exactly one guest header across customer route families and both themes. `git diff --check` passed. Browser verified real test-renter sign-in/logout transitions, one header, My cars/Add a car destinations, home link, keyboard focus/Escape, outside-click dismissal, 320px no-overflow dropdown and both themes. Restored Apple Inspired, original viewport and signed-out state; no reservations/cars/accounts changed. Existing local test account used; temporary browser tab closed after verification. 200% zoom and email-link UI transition remain in the manual checklist (redemption invalidation covered by unit tests).
- **Progress log:**
  - 2026-10-18 — User authorized implementation. Claimed scoped follow-up; preserved unrelated work/data and pending MVP-007 acceptance.
  - 2026-10-18 — Consolidated headers and session behavior; updated README/AGENTS/menu/reservation instructions plus `docs/site-navigation.md`. Completed automated/browser verification. No production deployment, Git push, migrations or MVP-008 work.

### MVP-006E — Compact results pickup and return controls

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-10-03
- **Progress:** 100% implementation
- **Authorization / scope:** User approved results-only date/time layout and starting the local server. Landing search and backend rules unchanged.
- **Implementation:** Reduced date/time padding to 8px vertical / 6px horizontal; retained 16px text and native inputs, reserving 8.5rem for time including picker/AM/PM. Pickup/return share a desktop row; narrow containers wrap to prevent clipping. Full dates retained for unambiguous native editing. Return remains read-only and follows pickup. No data/API changes.
- **Verification:** `make web-check` passed TypeScript and 52 tests; `cd frontend && npm run build --workspace @carsharing/web -- --webpack` passed. Local HTTP suite passed with new results-only/landing/readonly assertions in both themes. Browser at 1280px confirmed all four fields on one row, 16px fonts, 154px dates / 136px times. At 390px AM/PM fits; at 320px controls wrap without document overflow. Native keyboard time change updated return; restored 09:00. Desktop screenshot was clipped by the host panel, so desktop alignment was verified through rendered DOM measurements. User visual acceptance pending.
- **Progress log:**
  - 2026-10-03 — Claimed scoped follow-up and preserved existing work. Corrected HTTP assertion casing (`readOnly`) and reran successfully. API/db/SeaweedFS healthy; started `make web-run` on 127.0.0.1:3000. Updated manual guide. No MVP-008 work or production deployment.

### MVP-007 testing support — Two local renter accounts

- **Status:** Done
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-09-28
- **Progress:** 100% — requested local test accounts created and checked
- **Scope:** Two persistent customer accounts for user manual testing; no application code or MVP-008 implementation.
- **Verification:** Confirmed local Compose development database and absence of existing matching accounts/users. Created `renter@example.com` and `renter2@example.com` atomically, active/email-verified with audit events. Checked requested password hashes, authentication eligibility and reservation eligibility; neither user has staff/superuser/groups/permissions. Existing data preserved. Password is not recorded in project files. Browser sign-in not tested; MVP-007 manual acceptance remains pending.

### MVP-007A — Compact customer reservation pages

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-09-28
- **Progress:** 100% implementation — user visual acceptance pending
- **Authorization:** User requested removing secondary Find a car/Refresh status controls and reducing excess vertical space; main navigation must remain unchanged.
- **Scope:** Customer reservation list/detail layout only; retain booking rules, cancellation, error recovery, readable responsive controls and navigation. No admin/backend changes.
- **Acceptance:**
  - [x] Duplicate page-level controls removed; main navigation unchanged.
  - [x] Compact responsive spacing and reservation information layout.
  - [x] Frontend checks and layout verification recorded (signed-in limitation below).
  - [ ] User visual acceptance.
- **Progress log:**
  - 2026-09-28 — Claimed authorized UI follow-up. MVP-007 manual acceptance remains pending; existing data and unrelated work preserved.
  - 2026-09-28 — Removed list/detail secondary toolbar, retaining the unchanged main navigation. Added opt-in compact shell/card spacing used only here, four summary columns on large screens and two instruction columns on wider screens, stacking on phones. Single-page pagination is hidden; error-only Try again preserves explicit recovery. No backend/authentication/booking changes. Updated `docs/reservations.md` with browser-reload and layout checks.
  - 2026-09-28 — `make web-check` passed TypeScript and 48 tests; production webpack build passed; `cd frontend && npm run test:http` passed including new both-theme list/detail toolbar/nav assertions. Browser confirmed the compact signed-out shell and unchanged navigation. Two isolated vehicle-smoke attempts stopped at login HTTP 500 (Next proxy ECONNRESET); each cleaned only its own fixtures. Fresh populated-card browser verification remains for user acceptance; no existing records were changed and no unrelated authentication fix attempted.
  - 2026-09-28 — Reopened for user-requested removal of the divider between rental details and pickup/return instructions; retain separation between reservation cards.
  - 2026-09-28 — Removed only the instruction section’s top border; retained spacing, outer card borders and all data/actions. `make web-check` passed TypeScript and all 52 tests; manual guide updated. No new browser/build run for this CSS-class-only change.
  - 2026-09-28 — Reopened for authorized removal of leftover instruction padding so all row gaps use 12px.
  - 2026-09-28 — Removed `pt-3` from the instructions wrapper, retaining `mt-3` and `gap-3` for consistent 12px row spacing. TypeScript and all 52 tests passed via `make web-check`; `git diff --check` passed. No other layout or behavior changes; no new browser/build run.


### MVP-007C — Single-line reservation banners

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-09-28
- **Progress:** 100% implementation
- **Scope:** Status followed by a colon and reason in one inline row, with no visible reservation number; preserve highlights, messages and natural wrapping without truncation on narrow screens. No booking/navigation changes.
- **Verification:** `make web-check` passed TypeScript and all 52 frontend tests; `git diff --check` passed. Manual guide updated. No new browser or production build run for this markup-only adjustment.
- **Progress log:**
  - 2026-09-28 — Claimed and completed authorized formatting adjustment: `#4 — Canceled by renter — Car no longer needed`. User visual acceptance pending.
  - 2026-09-28 — Reopened: user requested removing the displayed number and dash separators, using `Canceled by renter: Car no longer needed`.
  - 2026-09-28 — Simplified the label as requested, preserving highlight colors, optional explanation, accessible reservation identifier and wrapping. `make web-check` passed TypeScript and 52 tests. Manual guide updated.


### MVP-007B — Prominent reservation messages

- **Status:** Done — awaiting user visual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-09-28
- **Progress:** 100% implementation — automated checks passed; user visual acceptance pending
- **Scope / authorization:** User approved top-of-card highlighted pending, confirmed, canceled/declined and return messages, with readable labels; remove the Ethiopia-time/payment sentence. Preserve navigation, booking rules and private data boundaries.
- **Acceptance:**
  - [x] Prominent semantic-color banners in list/detail cards, including cancellation actor/reason.
  - [x] Removed redundant sentence; preserved optional explanation and verified-return details.
  - [x] Both-theme contrast, frontend checks/build and documentation verified.
  - [ ] User visual acceptance.
- **Progress log:**
  - 2026-09-28 — Claimed authorized presentation-only follow-up; no backend or data changes planned.
  - 2026-09-28 — Added top-of-card status banners with explicit text labels, live status semantics, wrapping explanations and reservation numbers. Amber pending, green confirmed, soft-red canceled/declined and informational completion/return/office guidance. Canceled rentals retain separate verified-return messages. Highlighted cancellation confirmation guidance too. Added shared warning/info semantic tokens to both themes; no hard-coded screen palette or navigation/booking changes.
  - 2026-09-28 — `make web-check` passed TypeScript and all 52 frontend tests, including four new message tests and 4.5:1 contrast assertions for new token pairs in both themes. Production webpack build and `cd frontend && npm run test:http` passed; `git diff --check` passed. Updated manual guide. No new populated-card browser verification or backend suite run for this presentation-only change; user visual acceptance remains pending.


### MVP-007 — Reservations, admin queues and handover verification

- **Status:** Done — awaiting user manual acceptance
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-09-27
- **Progress:** 100% implementation — automated verification complete; user manual acceptance pending
- **Authorization:** User authorized implementation. Includes basic pickup/return and notifications formerly deferred to MVP-009/010; excludes payments, mileage/trip photos and external deployment.
- **Reservation:** Active verified account, optional phone; whole 24-hour periods, Ethiopia time, ETB total; driver choice; immutable customer dates. Pending holds immediately, no automatic expiry, overdue pending flagged and cannot be approved. Lock accounts then listing then reservation; duplicate/overlap protection and price reconfirmation. Snapshot global preparation gap (12 hours initially).
- **Admin queues:** Pending approval; pickup verification after pickup time; return verification after scheduled return; cancellations unseen by admin. Required pickup/return instructions before approval. Initial pickup grace one hour, configurable; verified no pickup suggests explicit cancellation after grace, releasing without gap. Missing verification never implies no pickup.
- **Return:** Automatically block new bookings after scheduled return until resolved. Prefill scheduled return/current total; admin confirms or edits. Return changes do not automatically charge lateness. Confirmed actual return plus saved gap controls availability. Cancellation after collection/uncertain custody keeps return block. Flag affected future bookings, never auto-cancel. Internal live return-grace configuration initially six hours; no customer disclosure/automatic fee.
- **Extension:** After collection, renter calls office; only admin changes return by whole days and total price. Resolve all conflicts including preparation gaps before save; admin must explicitly cancel conflicts first. Suggested total uses current total/current duration (not original daily rate); admin may override total. Preserve original agreed total and adjustment history. Before collection customers cancel/rebook rather than editing dates.
- **Cancellation:** Renter before pickup, owner at least three hours before pickup, admin until physical return. Required reason and optional explanation for all. One configurable reason table with Active/Renter/Owner/Admin visibility; save reason text on reservation, no reason FK. Cancellation immediate; Seen by admin actor/time is acknowledgment only.
- **Notifications:** Global per-event email toggles. Approval and admin date/price updates email renter; no submission confirmation email. Role-specific cancellation toggles email active staff with reservation-management permission/email. Cancellation queue retained regardless of email settings. Durable email delivery status/retry, existing Django/local mailbox only.
- **Other rules:** Account/listing changes preserve existing bookings with review flags. Customer contact data stays admin-only. No silent rewriting of finalized prices/returns. Production delivery remains operator-configured; SMTP exactly-once delivery is not promised after ambiguous failures.
- **Acceptance:**
  - [x] Backend models/services, admin queues/settings and generated API contracts.
  - [x] Atomic booking/extension protection and real availability integration.
  - [x] Web request/list/cancel and sign-in return flow in both themes.
  - [x] Regression/concurrency/privacy tests, build, integration checks and manual guide.
  - [ ] User acceptance.
- **Progress log:**
  - 2026-09-27 — Claimed authorized implementation. This scope supersedes earlier phone-required, optional admin reason, unchecked-return-not-blocking and original-rate extension decisions. Preserve existing workspace/data; no production deployment or Git push.

  - 2026-09-27 — Added reservation records, audited locked services, private API, admin action/queue screens, configurable reasons/email policy and retryable outbox. Wired availability commitments and optional-phone eligibility. Applied initial additive local migrations. Initial tests found an admin static-storage test setup issue, corrected. Added web confirmation/list/cancel and constrained sign-in return routes; no production deployment.
  - 2026-09-27 — Codex verification: `make test` passed all 182 tests, including 20 reservation tests with concurrent request/replay/extension checks. `make web-check` passed TypeScript and all 48 frontend tests. `cd frontend && npm run build --workspace @carsharing/web -- --webpack` passed. `make web-auth-test`, extended vehicle/reservation HTTP smoke (browser-review mode), and `cd frontend && npm run test:http` passed. Django system checks and `makemigrations --check --dry-run` passed; four additive reservation migrations applied. `git diff --check` passed.
  - 2026-09-27 — Browser verified signed-out reservation return after sign-in, driver/total selection, optional phone, pending request, admin approval/instructions, immediate renter cancellation with Other/blank explanation, and separate admin Seen acknowledgment. Checked phone-width overflow and corrected admin list timezone to Ethiopia. Temporary test users/cars/reservations/storage objects were cleaned by the scoped fixture routine; unrelated development data preserved. Local test email files may remain. Manual checklist and operational limits are in `docs/reservations.md`; user acceptance remains unchecked. Next development server remains running; no commit, push, cloud deployment or payment integration.


### MVP-006B — Results heading, navigation and filter toolbar

- **Status:** Done
- **Owner:** Codex `/root`
- **Started / Last updated:** 2026-09-20
- **Progress:** 100% implementation — awaiting user visual acceptance
- **Authorization:** User approved the final sketch, explicitly cancelling all proposed search-card changes.
- **Scope:** Results page only: remove visible Find your car heading and My cars navigation link; filter labels Price, Type, Driver, More filters, Reset; Sort alongside filters on desktop, responsive wrapping on phones. Preserve original search form/card, landing page, car cards, filtering and total-cost behavior.
- **Acceptance criteria:**
  - [x] Scoped UI changes implemented without search-card/landing changes.
  - [x] Frontend checks, build and responsive/interaction verification recorded.
  - [ ] User visual acceptance.
- **Progress log:**
  - 2026-09-20 — Codex `/root` claimed the approved UI follow-up and read bundled Next.js client/server documentation. No backend/data changes.
  - 2026-09-20 — Removed results My cars link and replaced visible heading with a screen-reader-only Search results heading. Shortened toolbar labels without changing dialog titles, moved existing Sort handler into toolbar, and retained theme tokens/44px targets. Search Card/form confirmed byte-for-byte identical to pre-edit snapshot. Landing rendering conditions unchanged. Updated HTTP assertions and manual instructions in `docs/vehicle-search.md`.
  - 2026-09-20 — `make web-check` passed TypeScript and 42 tests; `cd frontend && npm run build --workspace @carsharing/web -- --webpack` passed; `cd frontend && npm run test:http` passed (both theme shells, landing/account/owner navigation, public API); `git diff --check` passed.
  - 2026-09-20 — Browser screenshots checked desktop, 1024px, 768px and 390px widths. Filters/Sort share a desktop/tablet row; phone controls wrap. Applied maximum total 1300 ETB (10 to 4 results), selected lowest total price (URL and order verified), then Reset (10 results; dates/neighborhood retained). The automation select call reported a transient retention error during navigation; subsequent UI confirmed correct selected value/URL/order. Reset viewport and closed only the temporary test tab. No database mutation, external deployment, commit or push.

### MVP-013E — Manage inside the detail card

- **Status:** Done
- **Owner:** Codex `/root`
- **Started:** 2026-09-19
- **Last updated:** 2026-09-19
- **Progress:** 100% implementation — awaiting user visual acceptance
- **Authorization:** User approved the sketch moving Manage from above/left of the Car details card to its inside top-right corner.
- **Scope:** Detail-page menu placement only. Reuse the existing card-header menu layout; preserve menu actions, feedback, busy guards, photo anchors and the right-hand information card.
- **Acceptance criteria:**
  - [x] Manage is inside the detail card opposite Car details, using the existing right-aligned dropdown and full-width feedback layout.
  - [x] Existing handlers and permissions are unchanged; frontend checks pass.
  - [x] Manual instructions updated.
  - [ ] User visual acceptance.
- **Progress log:**
  - 2026-09-19 — Codex `/root` claimed this bounded UI follow-up. No backend, storage or data changes planned.
  - 2026-09-19 — Moved the existing VehicleManageMenu into a two-column header inside the detail Card, using `placement="card-header"`. Removed the outside wrapper; kept all callbacks, photo guards, anchors and information card. Updated `docs/manage-car-menu.md` step 3.
  - 2026-09-19 — `make web-check` passed TypeScript and 37 tests; `cd frontend && npm run build --workspace @carsharing/web -- --webpack` passed; `git diff --check` passed. Reuses the existing My cars card-header layout; no new browser interaction run for this bounded markup change. User should confirm desktop/phone positioning, dropdown fit and Refresh status feedback. No backend changes, external deployment or commit/push.

### MVP-004B — Simplify photo upload layout

- **Status:** Done
- **Owner:** Codex `/root`
- **Started:** 2026-09-19
- **Last updated:** 2026-09-19
- **Progress:** 100% implementation — awaiting user manual acceptance
- **Authorization:** User approved removing the five suggested photo-view drawings and moving Choose a photo/upload controls above existing photos.
- **Scope:** Photo-section layout and documentation only. Preserve existing photos, five-photo limit, file validation, preview, permissions, cover/delete actions and all backend rules.
- **Acceptance criteria:**
  - [x] Five suggested views are removed and upload controls precede the gallery.
  - [x] Empty/full/suspended states and existing upload/gallery behavior are preserved in code; no mutation handlers or access conditions changed.
  - [x] Frontend checks and updated manual instructions recorded.
  - [ ] User manual acceptance.
- **Progress log:**
  - 2026-09-19 — Codex `/root` claimed the user-authorized UI follow-up; no backend or storage changes planned.
  - 2026-09-19 — Removed PhotoGuides and its unused vector component, moved the existing uploader and feedback before the gallery, and simplified empty-state text so it no longer points below. Kept all size/count/permission checks, preview and gallery actions unchanged. Updated `docs/vehicle-photos.md`.
  - 2026-09-19 — `make web-check` passed TypeScript and 37 tests; `cd frontend && npm run build --workspace @carsharing/web -- --webpack` passed; `git diff --check` passed. Browser verification reached the signed-out gate, so authenticated visual/upload interaction remains a user manual check. Closed only the temporary verification tab. No photos/data deleted, backend changes, external deployment or commit/push.
- **Manual check:** Sign in → My cars → Manage → Photos. Confirm no suggested-view panel; Choose a photo/preview/upload appears before saved photos on desktop and phone. Check preview/cancel/upload, existing cover/delete actions and the unchanged five-photo limit.

### MVP-003B — Three vehicle conditions

- **Status:** Done
- **Owner:** Codex `/root`
- **Started:** 2026-09-19
- **Last updated:** 2026-09-19
- **Progress:** 100% implementation — awaiting user manual acceptance
- **Authorization:** User approved Excellent, Good and Fair; rename the existing Good / serviceable label to Good.
- **Scope:** Shared backend choices, listing/rate model migration, API/admin choices, generated contracts and web form compatibility. Preserve existing excellent/good values and rates. Fair denotes wear but a safe, roadworthy vehicle; no invented prices or changes to approval rules.
- **Acceptance criteria:**
  - [x] API, admin and web expose Excellent, Good, Fair in that order (live API, model-form tests and existing backend-driven web selector).
  - [x] Fair can be saved/edited and used for admin-configured price suggestions; missing Fair rates return no suggestion, never a fabricated fallback.
  - [x] Existing Good records/rates are preserved; migration and automated checks pass.
  - [ ] User manual acceptance.
- **Progress log:**
  - 2026-09-19 — Codex `/root` claimed the bounded condition follow-up. Web choices already come from the backend; update that source of truth rather than hard-code another frontend list. No work on backlog account editing or reservations.
  - 2026-09-19 — Updated shared Condition choices and applied vehicles.0004_vehicle_conditions with `make migrate`; choices-only migration, no record/rate rewrites. Regenerated OpenAPI contracts via `make web-api-generate`. Added Fair create/edit/reapproval, exact options/model-form choices, all six pricing bands, missing-rate and frontend round-trip regressions. README and contributor guidance updated.
  - 2026-09-19 — Verification by Codex: `make test` passed 140 tests; `make web-check` passed TypeScript and 37 tests; `makemigrations --check --dry-run` reported no changes; `spectacular --validate --fail-on-warn` passed; live GET `/api/v1/vehicles/options/` returned the three ordered choices. Ruff lint/format checks for changed Python files and `git diff --check` passed. User visual/manual acceptance remains pending; no new browser interaction test claimed for this follow-up.
- **Manual check:** Open My cars → Add a car → Condition; confirm Excellent / Good / Fair. Save a Fair draft and reopen Edit car to confirm it remains Fair. In Django Admin, both Vehicle listings and Suggested rates offer the same choices. Missing Fair rate should show no suggestion, without preventing an owner-entered price.

### MVP-013D — Per-car Manage menu and listing information

- **Status:** Done
- **Owner:** Codex `/root`
- **Started:** 2026-09-19
- **Last updated:** 2026-09-19
- **Progress:** 100% implementation — awaiting user manual acceptance
- **Authorization:** User approved implementation of the per-car Manage dropdown and informational right-hand card, following sketches. This explicitly permits the UI refinement while MVP-005 manual acceptance remains pending.
- **Scope:** Manage dropdown on each My cars card and on the car detail page; links to car details/edit/photos/availability and existing conditional submit/pause/resume/refresh actions. Right-hand card becomes Listing information (review status, visibility, admin feedback, outstanding requirements), without navigation/action buttons. My cars stays on the left in owner navigation; My account on the right. Preserve both themes, phone/keyboard access, cookie/CSRF, revisions and privacy. No new reservation workflows, backend state transitions, automatic selection, deployment or Git push.
- **Acceptance criteria:**
  - [x] One or multiple cars have clearly scoped Manage menus; detail page retains the same entry point.
  - [x] Informational card has no action/navigation controls; status and requirements remain accurate.
  - [x] Existing actions preserve revision/permission checks, error recovery and photo busy safeguards.
  - [x] Responsive/keyboard/theme behavior, regression checks and manual guide verified.
  - [ ] User manual acceptance.
- **Progress log:**
  - 2026-09-19 — Codex `/root` reopened for the approved navigation mockup: My cars text remains a direct link; a separate dropdown arrow offers View my cars and Add a car. Remove the page-header Add a car button when cars exist; retain a prominent Add your first car button only for a loaded empty collection. Keep per-car Manage, permissions and account navigation unchanged.
  - 2026-09-19 — Implemented the shared navigation disclosure with semantic theme tokens, 44px targets, ArrowDown/Tab/Escape, outside focus/click dismissal and route/link close. Removed the unconditional header Add action; the verified-empty collection retains a primary Add your first car button, full-width on phones. Extended HTTP regressions for the split navigation, closed initial state and no premature empty-state action. `make web-check` passed TypeScript and 36 tests; production webpack build, `npm run test:http`, real-proxy vehicle smoke and `git diff --check` passed. Browser verified one-car (no page Add button) and zero-car (prominent button plus dropdown) fixture accounts, both paths to the existing add form, direct My cars link, account navigation, keyboard focus/dismissal and 320px no overflow. Restored viewport, signed out fixtures, closed test tab; smoke cleanup removed only its disposable accounts/cars/photos/audits. README, contributor guidance and manual checks updated. Done, not Success; no backend changes or external deployment.
  - 2026-09-19 — Codex `/root` reopened for the user's requested persistent My cars link when signed in. Reuse owner navigation on authenticated My Account and password-setup screens; retain signed-out navigation and existing account validation. Account editing remains backlog MVP-017.
  - 2026-09-19 — Extracted shared OwnerNavigation and selected it from the account screen's validated signed-in state for account summary/password setup. My cars stays left and My account right; logged-out account/sign-in navigation is unchanged. `make web-check` passed TypeScript and 36 tests, production webpack build and HTTP smoke passed. Real-proxy vehicle smoke passed and cleaned its exact fixtures. Browser verified My Account → top-nav My cars → My Account, 320px no overflow, and Sign in navigation restored after logout; viewport restored and test tab closed. Password-setup navigation is wired but its no-password browser branch remains a manual check. Updated contributor guidance/manual step 10; Done pending acceptance. No backend, session-policy or profile-editing changes.
  - 2026-09-19 — Codex `/root` reopened the card for the user's request to remove the visible “1 car / 2 cars” count above the cards. Preserve single-car layout, multiple-car pagination, empty state and per-car Manage menus.
  - 2026-09-19 — Removed the car-count line and its spacing, leaving cards directly after the page header. Internal count still controls empty/single/multiple-car layouts; pagination and Manage are unchanged. Manual step 1 updated. `make web-check` passed TypeScript and 36 tests; `git diff --check` passed. No new browser test for this markup-only removal. Returned to Done pending manual acceptance.
  - 2026-09-19 — Codex `/root` reopened this card for the explicitly authorized removal of the standalone My cars Refresh button. Preserve Manage → Refresh status, car count, pagination and error recovery.
  - 2026-09-19 — Removed the page-level Refresh button and its unnecessary layout wrapper; retained the car-count status, per-car refresh, pagination and failed-load retry. Manual step 1 updated. `make web-check` passed TypeScript and 36 tests; `git diff --check` passed. No new browser run for this bounded markup removal. Returned to Done pending manual acceptance.
  - 2026-09-19 — Codex `/root` reopened this card for the user's explicit, single adjustment: left-align Add a car directly below the My cars description. Leave both Refresh controls and other pages' header actions unchanged.
  - 2026-09-19 — Added an opt-in below-description header action placement used only by My cars. Add a car is now left-aligned below the description; both Refresh controls remain unchanged. `make web-check` passed TypeScript and 36 tests; `git diff --check` passed. Browser inspected the desktop header and confirmed left alignment/no overflow at desktop and 320px; restored viewport and closed the temporary tab. Manual step 1 updated. Done pending user acceptance; no backend/data changes.
  - 2026-09-19 — Codex `/root` reopened the card for the explicitly authorized removal of the car make/model/year heading inside Manage. Preserve the title outside the dropdown, accessible car identification, all menu options and existing behavior.
  - 2026-09-19 — Removed only the redundant visible title from the shared dropdown (My cars and car detail page). Preserved car-specific accessibility labels and every navigation/action option. Updated manual step 2. `make web-check` passed TypeScript and all 36 tests; `git diff --check` passed. No browser test rerun for this markup-only removal; returned to Done pending user acceptance.
  - 2026-09-19 — Codex `/root` reopened this card for the user-approved sketch: move each My cars Manage trigger to the top-right beside the title on desktop and phones. Preserve menu actions and detail-page placement; verify wrapping, dropdown alignment and full-width feedback. No backend or data changes.
  - 2026-09-19 — Top-right adjustment complete: card header keeps title left/Manage right, full-width metadata and action feedback below, with right-aligned dropdown. Detail-page placement/actions unchanged. `make web-check` passed TypeScript and 36 tests; `cd frontend && npm run build --workspace @carsharing/web -- --webpack` and `npm run test:http` passed. Real-proxy `scripts.web_vehicle_smoke.run(browser_review=True)` passed and cleaned its exact fixtures. Browser verified desktop and 320/390px layouts, no horizontal overflow, long-title wrapping, dropdown right-edge alignment, ArrowDown focus and refresh feedback spanning the header. Restored viewport, signed out disposable account and closed test tab. Updated manual step 1; returned to Done pending user acceptance. Initial build command from a nested working directory selected legacy Node; rerun from repository root used configured Node 24 successfully. No application data changes, commit or push.
  - 2026-09-19 — Claimed authorized refinement. Asked whether “and video” meant a recorded walkthrough; implementation proceeds independently of that clarification.
  - 2026-09-19 — Added shared per-car menu, same-car photo anchor, left My cars navigation and read-only information card. Publication metadata now comes from the backend public queryset, with owner-only requirement messages; no lifecycle rules or database schema changed. Regenerated contracts. Type-checking caught the existing browser transport declaration omitting PUT; aligned it with the shared Transport type while preserving behavior.
  - 2026-09-19 — Codex verification: `make test` passed 136 tests; `make web-check` passed TypeScript and 36 tests; `npm run build -- --webpack` in frontend/apps/web passed; `npm run test:http` passed account/owner/theme/privacy routes. OpenAPI validation passed without warnings; migration dry-run found no changes; Ruff check/format and git diff whitespace check passed.
  - 2026-09-19 — Disposable real-proxy smoke passed existing vehicle/photo/availability flows and cleaned only its fixture accounts/cars/photo objects/audits. Browser verified single-car menu, pause/resume, refresh, photo fragment/focus, availability link, two-tab conflict recovery, ArrowDown/Escape focus, both themes, 390px/320px no horizontal overflow, read-only information card, and signed-out privacy. Restored Apple Inspired and viewport; closed test tabs.
  - 2026-09-19 — Documentation: `docs/manage-car-menu.md` (10 steps), README, availability guide and AGENTS updated. Multiple-car URL scoping and conditional choices covered by unit tests; user manual acceptance remains pending. No commit/push or external deployment performed. Video clarification unanswered; no recording claimed.





### MVP-003A — Clear admin rental availability control

- **Status:** Success
- **Owner:** Codex `/root`
- **Started:** 2026-09-17
- **Last updated:** 2026-09-17
- **Progress:** 100% implementation and user verification complete
- **Authorization:** User requested replacing the confusing paused field with selectable Available for rental: Yes/No.
- **Scope:** Positive admin label/filter/indicator and explicit Yes/No control. Yes must satisfy existing publication requirements; No pauses the listing. Preserve the internal pause field, owner API, admin permissions, locks, revisions and audit history.
- **Acceptance criteria:**
  - [x] Admin shows positive availability with Yes/No choices and matching green/red indicator.
  - [x] Yes enables an eligible approved listing; No hides it; invalid availability cannot bypass approval, pricing or account requirements.
  - [x] Permissions, stale-write protection, audit evidence and relevant tests verified; instructions updated.
  - [x] User accepts the revised admin control.
- **Verification:** Codex `/root`, 2026-09-17: `make test` passed all 96 Django tests against local PostgreSQL in Docker. Ruff check and format check passed for the three changed Python files. Tests cover admin form rendering, Yes/No publication, filters, audit changes, stale saves, review/price/owner requirements, permission restrictions and existing view-only administration. No schema migration or development-data changes.
- **Manual check:** Open a test listing in Django Admin. On an approved eligible car, keep Decision at Save details/prices only; save No and confirm red/hidden, then Yes and confirm green/public. For a pending car, choose Approve pending listing and Yes together after filling offered prices. Approval with No keeps it paused. Availability does not cover specific rental dates.
- **Progress log:**
  - 2026-09-17 — Codex `/root` claimed the explicit admin follow-up. Existing pause field was read-only, so selectable availability needed a bounded service-backed admin action, not just a text rename.
  - 2026-09-17 — Implemented the control, public-query-backed indicator/filter, locked and audited changes, permission checks and friendly errors. Updated README and contributor instructions. Initial run caught a new test incorrectly expecting a public owner collection for an unverified owner; corrected the assertion to the existing 404 behavior, then all 96 tests passed.
  - 2026-09-17 — User completed manual testing and confirmed the owner pause control is visible. Marked Success.

### MVP-013C — My cars and vehicle management web UI

- **Status:** Done
- **Owner:** Codex `/root`
- **Started:** 2026-09-16
- **Last updated:** 2026-09-16
- **Progress:** 100% implementation and automated verification; user manual acceptance pending
- **Authorization:** User explicitly requested implementation of My cars. This subcard may proceed independently of earlier manual acceptance; do not promote those cards.
- **Scope:** Responsive private owner list, status/review notes, add/edit step-by-step forms, server-supplied choices and optional price suggestions, explicit save/submit/pause/resume, shared typed vehicle operations and same-origin CSRF integration, verification and manual instructions. Retain Apple Inspired and Teal Classic. Photos remain placeholders; no upload, booking, deletion, native app, new lifecycle rules or cloud deployment.
- **Acceptance criteria:**
  - [x] Owner-only list/detail routes handle signed-out, empty, loading, error and pagination states.
  - [x] Add/edit supports all agreed car/location/driver fields and optional ETB pricing; suggestions are opt-in and backend-sourced.
  - [x] Save, submit, pause and resume preserve backend approval rules, review notes and revision conflicts without silent overwrites.
  - [x] Reusable types/operations, cookie/CSRF protection and both themes are retained; no private contacts exposed.
  - [x] Automated checks, production build, live API integration and manual instructions completed.
  - [ ] User accepts browser behavior, both themes, narrow screens and keyboard/zoom checks.
- **Progress log:**
  - 2026-09-17 — Local runtime recovery: user reported website inaccessible. API readiness was healthy, but the confirmed project Next.js process on port 3000 timed out for both home and sign-in. Graceful termination closed the listener but left the hung process/lock; force-stopped only that identified process and restarted `make web-run` with Node 24. Home→sign-in, My cars and vehicle-options proxy each returned HTTP 200. Development server left running. No source fix, database changes, data deletion or acceptance-status change; underlying cause of the hang not established.
  - 2026-09-16 — City follow-up completed: add/edit use the existing accessible themed dropdown with Addis Ababa as the sole city choice/default for new cars. Legacy saved cities remain untouched unless the user explicitly selects a replacement and saves; neighborhood remains free text. A single option list supports future additions. `make web-check`: TypeScript + **26 tests passed**; production build through Sites build wrapper passed; `/my-cars/new` returned HTTP 200. README and AGENTS updated. No backend/schema/data changes or backend test rerun. Returned to **Done**; manual acceptance remains pending.
  - 2026-09-16 — Codex `/root` reopened this card for the user-requested city dropdown: Addis Ababa only for now, neighborhood remains free text. UI-only scope; preserve saved cities and backend data. Reuse the existing themed SelectField and keep one extensible option list.
  - 2026-09-16 — Codex `/root` claimed the explicitly assigned card. Inspected vehicle endpoints and existing account/theme integration. Plan a short Car details → Location → Rental options → Review form; optional user preference question sent. Backend remains authoritative and existing accounts/listings/volumes are preserved.
  - 2026-09-16 — Implemented `/my-cars`, `/my-cars/new`, owner detail and edit routes using shared typed operations and same-origin vehicle proxy. Four-step form saves before separate review submission. Added explicit price suggestions, blank/admin pricing, independent paused status, review notes, reapproval warning/acknowledgment, revision-conflict recovery and ambiguous-save protection. Existing theme controls reused; My account links to My cars. Initial TypeScript/account/theme checks passed and local My cars/proxy returned HTTP 200; preview opening queued. No browser interaction testing performed.
  - 2026-09-16 — Completed implementation and documentation; moved to **Done**, not **Success**. README now includes an 11-step browser checklist; AGENTS and Makefile cover the new routes and scoped integration test. Existing backend application rules/schema are unchanged. No new dependencies, cloud resources or photo implementation. Local web/API services remain running.
- **Verification evidence (Codex `/root`, 2026-09-16):**
  - Final `make web-check` — TypeScript and **25 tests passed**, including six vehicle operation/transport/form/error tests and all existing account/theme/phone tests.
  - Final `make web-build` — production build and TypeScript passed with all four My cars routes. Sites build wrapper also passed using the existing build script; initial wrapper launch selected legacy npm and was interrupted, then corrected to the project's Node 24 PATH without changing global tooling.
  - `npm run test:http` — **16 reported checks passed** on the local dev server: existing account/theme routes, four owner routes in both themes, malformed-ID 404 and private-data-free initial HTML. These are HTTP checks, not browser interaction or visual QA.
  - `make web-vehicle-test` — real Next→Django cookie/CSRF flow passed: empty collection, metadata, validation, nullable prices, suggestions, cross-owner denial, rejection/review/admin pricing, pause/resume, approved edit reapproval, pause persistence, stale revision 409, suspension, 21-car pagination and logout. All unique test accounts/cars/audit events cleaned up; existing data/rates/mail/volumes preserved.
  - `make web-auth-test` — registration, verification, persistent cookie, password setup/login, email link, CSRF rejection and logout regressions passed; only its unique account/emails cleaned up.
  - `make test` — **93 Django tests passed**; temporary test database destroyed normally.
  - Ruff check/format check on `backend/scripts/web_vehicle_smoke.py` and `make help` passed. No migration or production deployment.
- **Next handoff:** User tests My cars at `http://127.0.0.1:3000/my-cars` using README. Keep **Done** until acceptance. Photo upload (MVP-004) requires separate scope/authorization; photos currently remain placeholders.


### MVP-013B — Registration and sign-in web UI

- **Status:** Done
- **Owner:** Codex `/root`
- **Started:** 2026-09-15
- **Last updated:** 2026-09-16
- **Progress:** 100%; nine manual steps passed; password/layout follow-up spot-checks pending
- **Authorization:** User explicitly authorized registration and sign-in UI. May proceed independently of MVP-013A visual acceptance; retain both existing themes.
- **Scope:** Responsive registration (name/email, optional phone), verification by code or explicit link confirmation, optional password setup, password/email sign-in, minimal private account confirmation and explicit sign-out. Shared typed account API operations, same-origin cookie/CSRF integration, local configuration, automated checks and manual instructions. No vehicle/photo UI, mobile app, new recovery policies, cloud deployment or data reset.
- **Acceptance criteria:**
  - [x] Registration and verification work using existing account rules without requiring phone or role selection.
  - [x] Password and email code/link sign-in work, with explicit reactivation confirmation where required.
  - [x] Optional password setup, persistent browser session, private account view and explicit sign-out work.
  - [x] Cookies/CSRF remain enforced; no browser bearer token storage, automatic link redemption, or disclosure of email secrets.
  - [x] Both themes, responsive accessible forms, loading/error states, tests/build and documentation are complete.
  - [x] User completes browser manual acceptance (all nine steps passed, confirmed 2026-09-16).
  - [x] Requested four-character password change verified and handed back for a focused check.
  - [ ] User accepts the final password-policy and form-first layout adjustments before Success.
- **Progress log:**
  - 2026-09-16 — Codex `/root` reopened this card for the authorized shared account-layout reversal: card left/hero right on wide screens, card above hero on narrow screens. Change actual source order to preserve reading and keyboard order. No account behavior, themes or backend changes.
  - 2026-09-16 — Layout reversal complete in shared `AuthShell`, including registration/sign-in/account and their related screens. Card now precedes hero in DOM order; wide-grid column proportions mirrored to preserve card sizing. `make web-check`: TypeScript + **19 tests passed**; `make web-build` passed; `npm run test:http`: **11 checks passed**, including card-before-hero order on all six account routes. README manual layout check updated. No backend tests rerun for this layout-only edit. Returned to **Done**, not Success; visual confirmation remains with the user.
  - 2026-09-16 — User confirmed all nine manual steps passed and requested a four-character minimum password. Codex `/root` reopened this card for customer-password policy, UI hint and regression tests only. Keep other password checks and administrator password policy unchanged; no existing passwords/sessions/data will be reset.
  - 2026-09-16 — Customer minimum now four via separate `ACCOUNT_PASSWORD_VALIDATORS`; staff/admin remains eight. UI hint/native minimum updated, other validators unchanged. `make test`: **93 passed**, including three-character rejection, four-character password setup/login and unchanged common/numeric/similarity/admin checks. `make web-check`: TypeScript + **19 passed**; `make web-build` and Ruff passed. No migration, existing password change, session revocation or data reset. Returned to **Done**; all nine user manual passes recorded, only a focused check of the new password adjustment remains before Success.
  - 2026-09-16 — Codex `/root` reopened this card after clarification: restore selectable country code, keep national phone input free-form, omit phone entirely when blank, and combine code + entered number into the existing string field. Check two digits in the phone input itself, not the country prefix. Preserve relaxed API validation and database values.
  - 2026-09-16 — Clarification implemented: country dropdown restored with Ethiopia default and country/territory choices sourced from installed backend metadata (selection only, no validity checking). Optional phone input is checked before concatenation; blank omits phone, one digit cannot pass using prefix digits, leading zeros/formatting remain intact. WhatsApp prefill uses the combined number and remains hidden for +251. `make web-check`: TypeScript and **19 tests passed**, including five new dropdown/composition checks. `make web-build` and all **11 HTTP smoke checks passed**. README/manual steps and AGENTS aligned. No backend/data changes in this clarification, and backend tests were not rerun. Returned to **Done**, awaiting user manual acceptance.
  - 2026-09-16 — Codex `/root` reopened this card for the user-requested relaxed phone validation: nonblank contact values need at least two digits, without country-code/plus/real-number checks. Preserve entered formatting and existing data, simplify direct phone entry, retain optional signup phone and editable WhatsApp. No SMS or new human-review workflow is being added.
  - 2026-09-16 — Follow-up complete; returned to **Done**, not Success. Phone/WhatsApp API and admin use the same two-digit minimum; formatting is preserved with outer whitespace trimmed. Direct web entry no longer adds/requires a country code. Non-destructive migration expands both contact columns to 64 characters to accommodate entered formatting; existing values untouched. README/manual steps and AGENTS updated. `make migrate` passed; `make test`: **91 passed**; `make web-check`: TypeScript + **14 passed**; `make web-api-generate` and `make web-build` passed; `npm run test:http`: **11 passed**, including direct-entry/no-country-selector assertions. Ruff passed. User browser acceptance remains pending.
  - 2026-09-15 — Codex `/root` claimed the explicitly assigned subcard. Inspected existing account contracts and theme controls. Preserve backend data and API business rules; frontend runtime remains local and separate from Compose.
  - 2026-09-15 — Implemented Apple/Teal responsive registration, code/link confirmation, password/email sign-in, optional password setup, private account summary and explicit logout. Browser calls use a same-origin Next rewrite, HttpOnly Django cookies and fresh CSRF on every write. No auth secrets in browser storage; links require a click and their fragment is removed from history after loading. `/` now temporarily redirects to `/sign-in`.
  - 2026-09-15 — Added generated OpenAPI contracts and a platform-independent account client with a web-specific cookie/CSRF adapter. Optional redemption purpose lets Django resolve verification/login/reactivation only after validating proof; supplied purposes still must match, and reactivation still needs explicit confirmation. Local Compose/native email links target the UI; trusted local origins are explicit, not wildcard CORS.
  - 2026-09-15 — TypeScript plus 14 unit tests passed; 90 Django tests passed. Live HTTP account flow through Next and Django passed. Initial test cleanup encountered deliberate PROTECT relationships; fixed the fixture-only cleanup and removed the exact leftover test account and its two test emails. Rerun passed with automatic cleanup; no existing accounts/volumes altered. Production build passed after moving sandbox-failed generated cache to a temporary backup and rerunning with socket permission. Browser manual acceptance still pending.
  - 2026-09-15 — Final docs, route checks and production preview completed. Moved to **Done**, not **Success**. Native web server left on 3000; temporary production preview on 3001 stopped. Registration page opening requested in-app. No visual/browser-click automation performed; user acceptance remains explicitly unchecked.
- **Verification evidence (Codex `/root`, 2026-09-15):**
  - `make web-check` — route type generation, TypeScript and **14 unit tests passed**; transport CSRF/cookies/no retry, error feedback, fragment validation, shared API operations, both theme token/contrast tests.
  - `make web-build` — production build and TypeScript passed with all six account routes and `/design/themes` generated. Initial restricted build failed on a worker socket; retry after isolating its failed generated cache succeeded.
  - `make test` — **90 Django tests passed**, including optional-purpose proof validation, all three challenge purposes, explicit reactivation and trusted-origin/CSRF regression coverage; temporary test database removed normally.
  - `make web-auth-test` — full Next→Django HTTP flow passed: missing-CSRF/foreign-origin rejection, registration without phone, verification code, HttpOnly persistent cookie, private account, password validation/setup/login, email link, shared single use, logout. Only unique test fixtures/emails removed; final cleanup succeeded.
  - `npm run test:http` on dev 3000 and `npm run test:http -- http://127.0.0.1:3001/` on production preview — **11 checks passed each**: root redirect, six account routes, four theme preference/CSS scenarios. These are HTTP checks, not browser interaction tests.
  - `make web-api-generate` — schema/types regenerated successfully; npm install audit **0 vulnerabilities**. Generator's TypeScript 5 peer dependency isolated to its package; app compiler unchanged.
  - Ruff check and format check on all five changed Python files — passed. README/AGENTS/Makefile updated with configuration, test commands and manual acceptance.
- **Next handoff:** User tests account UI using README. Do not mark Success until acceptance. My cars/vehicle editing and photo upload remain separately authorized work; no frontend container or cloud deployment was added.

### MVP-013A — Web theme foundation and reusable design example

- **Status:** Done
- **Owner:** Codex `/root`
- **Started:** 2026-09-15
- **Last updated:** 2026-09-15
- **Progress:** 100% implementation including route move; user visual/interaction acceptance pending
- **Authorization:** User explicitly requested Apple-inspired theme implementation and keeping Teal Classic as a switchable design example. Bounded prerequisite to customer screens, independent of pending backend manual acceptance.
- **Scope:** Minimal local Next.js/React/TypeScript/Tailwind setup; shared framework-independent theme tokens; Apple Inspired default and Teal Classic alternative; responsive theme-example page and theme selection; local run/build/check commands and documentation. No authentication, vehicle CRUD, upload APIs/UI, Expo app, backend data changes, or external hosting.
- **Acceptance criteria:**
  - [x] Apple Inspired is the default; Teal Classic remains selectable with consistent semantic colors and shapes.
  - [x] Theme tokens live in a shared package usable by web and future mobile, without duplicated palette values in components.
  - [x] Responsive example demonstrates reusable controls, surfaces, typography, and accessible focus/contrast states.
  - [x] Theme selection survives reload without storing authentication data or introducing backend business logic.
  - [x] Locked installation, type checks, theme tests, production build, local HTTP preview, and run instructions verified.
  - [ ] User accepts appearance, browser switching/reload, keyboard interaction, and narrow-screen/200% zoom behavior using README manual steps.
- **Progress log:**
  - 2026-09-15 — Codex `/root` claimed this subcard after explicit authorization. Existing backend/Compose/data preserved. No frontend exists yet. Following site-building responsive/accessibility guidance while preserving the agreed Next.js architecture and local-only deployment boundary; not initializing a hosted Sites/Vinext project.
  - 2026-09-15 — Implemented npm workspace with pinned Next.js/React/TypeScript/Tailwind, shared framework-independent tokens, semantic CSS/Tailwind adapter, server-rendered preference cookie, selectable theme example, reusable controls, and run/test/build documentation. All nine theme/token/contrast tests and TypeScript checks passed; production build passed. Apple hover uses the supplied darker blue #006EDB because #0077ED fails 4.5:1 white-text contrast. The elevated shell initially selected obsolete Node 6/npm 3; recovered that partial generated install to a temporary folder and installed successfully using the existing Node 24 runtime, without changing global tools. Preview HTTP 200; in-app opening requested (queued).
  - 2026-09-15 — Final checks completed; moved to **Done**, not **Success**. Responsive/focus behavior is implemented but browser visual/click QA was not performed; user manual acceptance remains pending. Preview left running at 127.0.0.1:3000; temporary production smoke server on 3001 stopped. Backend code/configuration/data untouched and no backend tests rerun.
- **Verification evidence (Codex `/root`, 2026-09-15):**
  - `make web-setup` using existing Node 24 — locked `npm ci` passed; audit reported 0 vulnerabilities.
  - Final `make web-check` — route type generation, TypeScript and **9 tests passed**. Both palettes, invalid preference fallback, complete tokens, cookie serialization, CSS variables, text contrast >=4.5:1 and focus/input contrast >=3:1 covered.
  - Final `make web-build` — production compilation and TypeScript passed. Generated `next-env.d.ts` ignored and generated via typegen on fresh checkout; separate development/production output directories.
  - `make web-start WEB_PORT=3001` then `npm run test:http -- http://127.0.0.1:3001/` — 4 scenarios passed: fresh visit, Teal Classic, Apple Inspired, invalid cookie. Correct server-rendered theme, initial selected radio and compiled CSS delivery confirmed.
  - `make web-run` then `npm run test:http -- http://127.0.0.1:3000/` — same 4 HTTP checks passed in development.
  - `make help` and Make dry runs — setup/run/check/build/start targets verified. README/AGENTS describe named palettes, switching the default, manual acceptance, and scope boundaries.
- **Next handoff:** Review themes, then authorize registration/sign-in, My cars, and vehicle details/editing API integration. Photo upload remains MVP-004; native Expo and frontend Docker/deployment are later work.
- **Route follow-up:** 2026-09-15 — User authorized moving the theme preview to `/design/themes`. Codex `/root` reopened this card for the move, temporary root redirect, smoke-test coverage, and documentation only. Palette and customer-feature scope unchanged.
- **Route verification:** 2026-09-15 — Moved the unchanged preview to `/design/themes`, with a temporary HTTP 307 redirect from `/`. Updated README/AGENTS and HTTP smoke coverage. `make web-check` passed TypeScript plus 9 tests; `make web-build` passed and lists `/design/themes`; `npm run test:http` passed the redirect and all 4 theme preference/CSS scenarios on the running dev server. Returned to **Done**, not **Success**. No dependencies, palette values, backend data, or customer functionality changed.


### MVP-004A — Local S3-compatible storage runtime

- **Status:** Done
- **Owner:** Codex `/root`
- **Progress:** 100% implementation and automated verification; awaiting user acceptance
- **Started:** 2026-09-14
- **Last updated:** 2026-09-14
- **Scope:** Separate pinned SeaweedFS container, authenticated local S3 access, persistent volume, startup/health checks, `make deploy` integration, repeatable storage smoke test, and documentation. Preserve all existing data. No R2 account/bucket creation, photo model/API/UI, or Kubernetes work.
- **Acceptance criteria:**
  - [x] `make deploy` starts healthy API, database, and SeaweedFS with migrations exited 0.
  - [x] Local S3 supports authenticated upload/read/delete and rejects anonymous access.
  - [x] Test data survives SeaweedFS container recreation; stop/down preserve its volume.
  - [x] Existing application tests pass; commands and results documented.
- **Progress log:**
  - 2026-09-14 — User explicitly authorized local storage setup. Codex `/root` claimed this bounded subcard and inspected the existing runtime and upstream SeaweedFS documentation. Existing untracked files preserved.
  - 2026-09-14 — Added official SeaweedFS 4.47 pinned by digest, local-only S3 credentials, persistent volume, signed bucket health check, Compose dependency, storage commands, development-only SDK smoke test, and runtime documentation. Docker Hub pulls failed authorization even with an empty temporary client configuration; official GHCR release downloaded successfully without changing Docker credentials.
  - 2026-09-14 — Codex `/root` completed verification below and moved the subcard to **Done**, not **Success**. Only unique smoke-test objects were deleted. Existing accounts/listings/database volumes preserved; local services left running. Photo-upload APIs/UI and R2 configuration remain later authorized work.
- **Verification evidence (Codex `/root`, 2026-09-14 local date):**
  - `make deploy` — build/start succeeded; `make status` showed healthy `api`, `db`, `seaweedfs`, with `migrate` exited 0.
  - `make storage-test` — passed before and after recreation: signed upload/read/delete worked; anonymous read/write/delete rejected; unique probe cleaned up.
  - `docker compose exec -T api python scripts/storage_smoke.py write`, followed by `docker compose up --detach --wait --wait-timeout 120 --no-deps --force-recreate seaweedfs`, then `check --id …` — exact content survived recreation. `delete --id …` removed only that probe and verified absence.
  - Reviewed `make stop` / `make down` and named-volume configuration: neither removes volumes. Did not take the user's entire stack down for this check.
  - `make test` — **88 tests passed**, temporary test database teardown completed.
  - `docker compose exec -T api ruff check scripts/storage_smoke.py` and `ruff format --check scripts/storage_smoke.py` — passed after formatting the new script.
  - Mac endpoint `http://localhost:8333/carsharing-local` — unsigned request returned HTTP 403. API `/readyz/` reported database available.
  - `make help` — new storage commands listed; README and AGENTS.md updated with storage, native connection, persistence, and production boundaries.

### MVP-001 — Establish the backend container and application runtime

- **Status:** Done
- **Owner:** Codex `/root`
- **Progress:** 100%
- **Started:** 2026-09-07
- **Last updated:** 2026-09-07
- **Depends on:** None
- **Goal:** Create the reproducible container environment in which the Django backend will be developed, run, tested, and deployed.

#### Scope

- Confirm the supported Python version.
- Create the initial Django backend project with Django REST Framework.
- Package the application as a stateless OCI-compatible Docker image.
- Define separate development and production execution commands.
- Provide a local Docker Compose environment for the backend and PostgreSQL.
- Configure application settings through environment variables.
- Add database migration execution instructions.
- Add health and readiness endpoints suitable for container orchestration.
- Add graceful shutdown behavior.
- Run the application as a non-root container user.
- Document how to build, run, stop, inspect logs, run migrations, and execute tests locally.
- Keep the production image OCI-compatible and suitable for a later Kubernetes deployment task.

#### Acceptance criteria

- [x] A new contributor can build the backend image using one documented command.
- [x] A new contributor can start the backend and PostgreSQL locally using one documented command.
- [x] The API is reachable from the host after startup.
- [x] Database migrations can be executed through the container.
- [x] The OpenAPI schema and API documentation are reachable.
- [x] The health endpoint confirms that the application process is running.
- [x] The readiness endpoint reports whether required services such as PostgreSQL are available.
- [x] The production container does not run as root.
- [x] The container receives configuration and secrets through environment variables rather than baked-in files.
- [x] Automated tests can be executed in a container.
- [x] The image starts correctly with production-oriented settings.
- [x] Production deployment notes document configuration, secrets, startup, migrations, health checks, and image-version rollback without creating Kubernetes resources.
- [x] The image design supports both `linux/arm64` development and later `linux/amd64` production builds.
- [x] Verification evidence and exact commands are recorded below.

#### Decisions made within this task

- Python 3.13.
- `uv` 0.12.10 with a committed lockfile and a container-managed `/opt/venv` environment.
- Gunicorn with Django's WSGI entry point for the current synchronous REST API; the standard ASGI entry point is retained for future needs.
- One multi-stage Dockerfile with separate development and production targets.
- Docker Compose services for PostgreSQL, one-shot migrations, the development API, and an optional production-like profile.
- Migrations run as a separate one-shot operation and never during every application replica's startup.
- Native `linux/arm64` images on the M3 host and Docker Buildx support for `linux/amd64` production images.

#### Progress log

- 2026-09-07 — User reported finishing manual testing and explicitly requested MVP-001 remain in **Done**. Recorded that status without promoting to **Success**; detailed manual test results were not supplied. Next-card discussion only is authorized, with no implementation started.
- 2026-09-07 — User authorized an AGENTS.md documentation follow-up. Codex `/root` reopened MVP-001 as **Doing** to document existing run, deploy, test, and status commands; no runtime changes are in scope.
- 2026-09-07 — Documentation follow-up complete; returned to **Done**, still pending independent acceptance. AGENTS.md now covers Docker/native startup, local deployment boundaries, tests, health checks, service and board status, and database preservation. Codex `/root` checked the documented commands against Makefile and README.md; no application tests were rerun for this documentation-only change.
- 2026-09-07 — User authorized native Django development support. Codex `/root` reopened MVP-001 as **Doing** to add local Python/uv setup, a loopback PostgreSQL port, local run/migrate/test/admin targets, and verification. PostgreSQL remains the shared Compose development database.
- 2026-09-07 — Native development follow-up complete; returned to **Done** pending independent acceptance. Installed project-local uv and a Python 3.13 virtual environment, added `make local-*` commands, and documented configuration/IDE usage. Native smoke-test server stopped with Ctrl+C; existing Docker API and PostgreSQL remain running, with their data preserved.
- 2026-09-05 — Card created. No implementation has started.
- 2026-09-07 — Task authorized and claimed by Codex `/root`. Confirmed Docker CLI 29.7.2 is installed on the Apple M3 host. Implementation limited to Docker Compose; Kubernetes configuration is deferred.
- 2026-09-07 — Implemented the Django/DRF application runtime, PostgreSQL Compose service and persistent volume, one-shot migrations, development and production image targets, Admin, OpenAPI documentation, health probes, structured logs, static assets, tests, and operating documentation.
- 2026-09-07 — Completed owner verification and moved the card to **Done**. Temporary containers and network were removed; the named PostgreSQL development volume was preserved. Independent acceptance is pending before **Success**.
- 2026-09-07 — User authorized a Makefile follow-up. Reopened MVP-001 as **Doing**, owned by Codex `/root`, to add documented build/start/deploy and Compose shortcuts and verify the local deployment command. Kubernetes remains deferred.
- 2026-09-07 — Added Makefile shortcuts and README instructions; owner verification completed and card returned to **Done**, pending independent acceptance. `make deploy` builds and starts local Compose, runs the migration dependency, and waits for service health. API and PostgreSQL are left running for the user; `make down` preserves database data.

#### Notes

- Current architectural direction: Python, Django, Django REST Framework, drf-spectacular, PostgreSQL, and a modular monolith.
- Both mobile and web applications will consume the same versioned REST API.
- PostgreSQL and uploaded media are external services and must not be stored inside the application container.
- Deployment must remain portable across Kubernetes providers.
- Confirmed decisions: project name `carsharing`; Python 3.13; `uv` dependency management; PostgreSQL from the beginning; Docker Compose first; Kubernetes configuration deferred to a separate task.

#### Verification evidence

- Native follow-up: `make local-install-uv` installed uv 0.12.10 into ignored `.tools/`; `make local-test` synced the unchanged lockfile, applied migrations, and passed all 6 tests on native Python 3.13.15 (Darwin arm64). `make local-run` served native Django at port 8002; `/readyz/`, API documentation, and Admin CSS succeeded. The Docker API at port 8000 remained ready after publishing PostgreSQL on loopback port 5433. Ctrl+C stopped the native server. `docker compose config --quiet` and Make dry runs passed.
- Makefile follow-up: `make help` and dry runs of all targets passed with the Mac's GNU Make 3.81. `make deploy` succeeded from a stopped stack, `make build-production` built the production image, `make migrate` reported no pending migrations, `make test` passed all 6 tests, and `make status` showed healthy API/PostgreSQL with migrations exited `0`. Host HTTP check of `/readyz/` returned `ready` with the database available. Stop/down commands were dry-run only; no database volume was deleted.
- `docker compose config` — configuration parsed successfully.
- `docker compose up --build --detach` — PostgreSQL became healthy, migrations exited `0`, and the development API became healthy.
- HTTP checks — `/healthz/`, `/readyz/`, `/api/v1/`, `/api/v1/schema/`, `/api/v1/docs/`, and `/admin/` returned expected success or login-redirect responses.
- `docker compose run --rm api python manage.py test` — 6 tests passed against PostgreSQL.
- `docker compose run --rm api ruff check .` — all checks passed.
- `docker compose run --rm api python manage.py spectacular --validate --file /tmp/schema.yaml` — OpenAPI validation completed successfully.
- Production-like Compose profile — Gunicorn API, readiness, documentation, and Django Admin static assets returned HTTP 200 on port 8001.
- Production image identity — `uid=10001(app) gid=10001(app)`; development-only `ruff` executable absent.
- Graceful shutdown — Gunicorn handled `TERM`, exited both workers, and shut down its master cleanly within the timeout.
- Architecture builds — verified Linux `arm64` image and a successful Linux `amd64` Buildx production image, both configured with user `app`.
- `python manage.py check --deploy` — passed with one intentional warning: HSTS preload is not enabled before a production domain and TLS policy are selected.

### MVP-003 — Define vehicle listings and administrator approval

- **Status:** Done
- **Owner:** Codex `/root`
- **Progress:** 100% — implementation and owner verification complete; user manual acceptance pending
- **Started:** 2026-09-13
- **Last updated:** 2026-09-13
- **Depends on:** MVP-002 (Success)
- **Authorization:** User explicitly authorized implementation of MVP-003. No other card, frontend, external deployment, paid service, or media infrastructure is authorized.

#### Scope and agreed decisions

- Add vehicle listings linked to the existing customer account, with make, model, model year, category, condition, seats, transmission, fuel type, city, and free-text neighborhood. No exact address or new renter/owner role.
- Support without-driver only, with-driver only, or both; maintain separate optional daily ETB prices for the offered options. Owners can enter prices or leave them for an admin; admins can set/change prices. Driver hours/overtime are deferred.
- Require admin approval before public visibility. Support owner pausing and admin rejection/suspension. Proposed publication rule: all offered options need positive prices; blank is not free.
- Provide optional admin-configured suggested rates per category, age band, and condition: newer means current year minus model year is at most 10; older means more than 10. Four base rates per category (two age bands × two conditions), with a configured driver allowance for driver-inclusive suggestions. Do not fabricate market prices or automatically apply suggestions.
- Build owner/private and public listing APIs, public owner vehicle collection, Django Admin, additive migrations, OpenAPI, tests, and manual instructions. Preserve existing account data.
- Photos/storage are MVP-004; bookings, payment fees, and booking price snapshots are later cards. Main/search-page English/Amharic labels and digits 0–9 belong to later frontend work; APIs remain English and owner text remains as entered. No translation implementation here.
- User confirmed categories Economy/Sedan/SUV/Van and conditions Excellent/Good-serviceable. Owner edits to approved listings require reapproval: the listing returns to pending and leaves public view until approved again (no parallel published snapshot). Pausing is immediate; admin edits are trusted and audited.
- Implementation details: use draft/pending/approved/rejected/suspended review states plus an independent pause flag. Restore suspended listings to pending review rather than immediately publishing. Require positive prices on all offered options before approval. A revision number prevents stale owner/admin writes; review reasons and price changes are audited. Transmission choices are manual/automatic; fuel choices petrol/diesel/hybrid/electric. Model years allow 1886 through next year; seats allow 1–99. These are input bounds, not market pricing or vehicle safety certification.

#### Acceptance criteria

- [x] Owners can create/read/update only their own listings; clients cannot set owner, approval, or administrative state.
- [x] Agreed fields, ETB prices, driver options, and year/condition/category validation work, including blank owner pricing.
- [x] Suggested pricing correctly uses the 10-year boundary, condition/category, and driver allowance; missing configured rates remain unavailable without blocking owner-entered prices.
- [x] Admin approval/publication, rejection, suspension, owner pause, and the confirmed edit-review policy are enforced and auditable.
- [x] Only approved, unpaused, fully priced listings of active verified owners appear publicly; owner collections reveal no private contacts.
- [x] Django Admin supports price configuration and listing management with appropriate permissions and safe concurrent updates.
- [x] OpenAPI and manual tests document the lifecycle and pricing; PostgreSQL-backed automated tests pass, including existing account regressions, with commands/results recorded.

#### Progress log

- 2026-09-13 — Codex `/root` claimed MVP-003 following explicit user authorization. Inspected account authentication, models, admin, routing, and runtime configuration. Existing project files are untracked and will be preserved. Asked the user to confirm taxonomy and post-approval edit review before implementing those rules. No application files changed yet.
- 2026-09-13 — User confirmed the proposed categories/conditions and mandatory reapproval for owner edits. Implemented additive vehicle/rate/audit models, authenticated owner APIs, public listings/owner collection, suggested pricing, and admin review with optimistic revision checks and account/listing row locks. No market rates seeded, existing customer data deleted, or frontend/media features added.
- 2026-09-13 — Initial native run found three admin-page test errors from the uncollected static manifest; corrected only the test storage setup. Aligned serializer choice labels to eliminate schema warnings. The next native run passed 84 tests, including three new PostgreSQL concurrency cases. Local Compose rebuilt and started successfully; API/database healthy and migration service exited 0. Additional permission/schema regression tests and documentation are being finalized.
- 2026-09-13 — Codex `/root` completed final verification and moved MVP-003 to **Done**, not **Success**. Both container and native suites passed 88 tests sequentially (46 existing + 42 vehicle tests). Verified the required PATCH revision in OpenAPI, staff/view-only permissions, stale admin forms, pagination/privacy, and concurrent edit/approval/account-suspension behavior. Added README manual steps and AGENTS.md maintenance guidance. API/database remain running for user testing; no local vehicle or suggested-rate fixtures were seeded. User manual acceptance is pending; MVP-004 has not started.

#### Verification evidence

- `DJANGO_LOG_LEVEL=CRITICAL make local-test` — 84 tests passed after the test static-storage fix; PostgreSQL test database teardown succeeded. This includes the 46 existing tests plus vehicle coverage at this stage; final expanded suite results pending.
- `DJANGO_DEBUG=true .venv/bin/python manage.py spectacular --validate --fail-on-warn --file /tmp/carsharing-mvp003-schema.yaml` (from backend) — passed after choice-label alignment; revision-schema regression check added afterward.
- `make deploy` — local Compose build/start passed; separate additive vehicle migration applied, API/database healthy. No external deployment or volume removal.
- Final `make test` (output filtered with `tail`, pipefail enabled) — **88 tests passed** inside Docker, including PostgreSQL concurrency; temporary test database teardown succeeded.
- Final `make local-test` (output filtered with `tail`, pipefail enabled), after Docker tests finished — **88 tests passed** natively; temporary test database teardown succeeded. Existing account/runtime tests remain passing.
- `backend/.venv/bin/ruff check backend` and `backend/.venv/bin/ruff format --check backend/vehicles` — passed.
- `docker compose exec -T api python manage.py makemigrations --check --dry-run` — no changes detected.
- `docker compose exec -T api python manage.py spectacular --validate --fail-on-warn --file /tmp/mvp003-schema.yaml` — passed without warnings/errors.
- `make build-production` — production image built, including successful Admin static-file collection. No push or production deployment.
- Read-only HTTP smoke checks: `/readyz/` reported database available; `/api/v1/vehicles/options/` returned the confirmed choices and ETB/10-year rule; `/api/v1/vehicles/` returned a valid empty paginated collection. `docker compose ps --all` showed API/database healthy and migrations exited 0.

## Success — Completed tasks

### MVP-006D — Compact result sorting dropdown

- **Status:** Success
- **Owner:** Codex `/root`
- **Started:** 2026-09-20
- **Last updated:** 2026-09-26
- **Progress:** 100% — verified and accepted
- **Scope:** Results sort labels Recommended, Total price, Newest year; intrinsic dropdown width fitting the longest label plus padding/arrow. Preserve sorting values/behavior, accessible Sort by label, filters and search card.
- **Acceptance:** Exact labels, compact unclipped control, unchanged sorting and passing frontend checks; user visual acceptance confirmed on 2026-09-26.
- **Verification:** User confirmed UI manual testing and automated tests passed on 2026-09-26. This records user-reported acceptance; no new test run by Codex in this turn.
- **Progress log:**
  - 2026-09-20 — Reopened with user authorization to remove only the stray Markdown fence and `make test` text at search-screen.tsx lines 127–128, restoring the JSX closing expression. Rerun `make web-check` before returning to Done.
  - 2026-09-20 — Removed only the stray text and restored `</>}`. Fresh `make web-check` passed TypeScript and all 45 tests; `git diff --check` passed. Returned to Done, with no other application changes.
  - 2026-09-20 — Claimed the user-authorized label/width-only follow-up. No backend or data changes.
  - 2026-09-20 — Applied the exact three labels and intrinsic select width; preserved option values, Sort by accessible label, handler, 44px height and search card. `make web-check` passed TypeScript and 45 tests; `git diff --check` passed. Browser confirmed labels/value mappings and 147.5px width (previously 192px on desktop); checked desktop screenshot and 390px viewport with no horizontal overflow. Reset viewport and closed only the test tab. Manual note added to `docs/vehicle-search.md`. No backend changes or deployment.

### MVP-006C — Public car details and owner profile

- **Status:** Success
- **Owner:** Codex `/root`
- **Started:** 2026-09-20
- **Last updated:** 2026-09-26
- **Progress:** 100% — verified and accepted
- **Authorization:** User approved implementing the details page first, then reservations separately.
- **Scope:** Clickable search photos/titles/details links; public photo gallery; prominent disabled Make reservation button below photos; read-only pickup/return dates and backend-calculated total ETB costs; vehicle information; public owner profile and cars; preserve search context on return. Both existing themes and responsive accessibility. No reservations, payments or data migration.
- **Acceptance criteria:**
  - [x] Details/owner routes expose only public information and handle unavailable cars/dates.
  - [x] Rental summary shares backend pricing/availability rules; dates are not editable here.
  - [x] Search context, gallery, responsive layout and disabled reservation boundary verified.
  - [x] Automated checks and manual instructions recorded.
  - [x] User manual acceptance.
- **Verification:** User confirmed UI manual testing and automated tests passed on 2026-09-26. This records user-reported acceptance; no new test run by Codex in this turn.
- **Progress log:**
  - 2026-09-20 — Codex `/root` claimed the authorized follow-up; read bundled Next.js server/client and dynamic-route documentation. Existing uncommitted project work and development inventory will be preserved. MVP-007 is not started.
  - 2026-09-20 — Added server-rendered public `/cars/[id]` and `/owners/[id]`, gallery, disabled reservation CTA, read-only summary and whitelisted search navigation. Added public rental-summary GET sharing discovery's existing pricing/schedule evaluation; regenerated OpenAPI types. No migration or booking state changes. `make test` passed 162 tests; `make web-check` passed TypeScript and 45 tests; production webpack build passed. Initial build/HTTP invocations from the frontend working directory picked legacy Node 6; stopped that build and reran from the project-root Node 24 environment successfully. Corrected an HTTP assertion to compare query fields independent of serialization order. Manual guide: `docs/car-details.md`.
  - 2026-09-20 — Final verification: Node 24 `cd frontend && npm run test:http` passed public SSR, both themes, summary/API consistency, unavailable-route UI and existing account/owner/theme regressions. `spectacular --validate --fail-on-warn` passed; Ruff format/check and `git diff --check` passed. Browser verified photo/title links in the same tab, thumbnail selection, public owner name/three public cars, no editable date fields, disabled reservation button, desktop layout and 390px no horizontal overflow with photos → CTA → summary → details. Filtered two-day with-driver search showed the same 2,300 ETB total on details; Back to results retained neighborhood, dates, SUV/max-total filters and price sort (four results). Reset viewport and closed only the temporary test tab. Full keyboard/zoom/theme interaction remains in the user's manual checklist. No sample-data mutation, external deployment, commit or push; removed only the npm debug log generated by the failed legacy-runtime check.

### MVP-006 testing fixture — Search demo cars

- **Status:** Success
- **Accepted:** User confirmed all manual tests passed on 2026-09-20. Existing verification evidence below is historical, not a new test run.
- **Owner:** Codex `/root`
- **Started / completed:** 2026-09-20
- **Progress:** 100%
- **Authorization:** User supplied `/Users/me/Downloads/cars`, numbered test emails, 1,000–2,000 ETB daily prices, mostly with driver and mostly Zone 1.
- **Result:** Three new test owners (`test1@test.com`, `test4@test.com`, `test5@test.com`), 11 approved/unpaused cars, 16 photos uploaded through the application into local SeaweedFS. Eight cars in Zone 1, two in Zone 2, one in Zone 3; six driver-only, two both, three self-drive-only. Default daily availability and zero promotion retained.
- **Evidence:** Live Next-proxied search returned all 11 fixture cars for Any, eight With driver, five Without driver. All 16 public image URLs returned valid JPEG bytes. All three prior cars retained; existing test accounts and source files unchanged. Temporary setup credentials revoked; passwordless audit actor disabled and permissions removed. No outbound email, production deployment or application code changes.
- **Handoff:** `docs/search-demo-data.md` records exact IDs, owner mapping, daily prices, grouping, synthetic specifications and later scoped cleanup guidance. Generated test-only password delivered in conversation, never committed. Small-car collages explicitly labeled generic; missing specifications are demo assumptions. Fixtures intentionally persist for manual testing.
- **Progress log:** Claimed before seed. Preflight initially stopped on an overly narrow email-backend safety check before any writes; verified the project's custom backend is file-only and corrected the check. Seed then completed and public endpoints verified. Overall MVP manual acceptance remains pending.

### MVP-006A UI — Add/Edit neighborhood dropdown

- **Status:** Success
- **Accepted:** User confirmed all manual tests passed on 2026-09-20. Existing verification evidence below is historical, not a new test run.
- **Owner:** Codex `/root`
- **Started / completed:** 2026-09-20
- **Progress:** 100% of authorized UI portion
- **Scope:** Both owner forms now use the search API's active neighborhood list. Existing saved text absent from the list is retained as a labeled current-location option for that car; new cars require an explicit choice. No guessed owner location, bulk database migration or backend contract change.
- **Verification:** `make web-check` passed TypeScript and 42 tests, including active-choice mapping, empty-list handling and legacy-value preservation. `make web-build` passed. README manual My cars step 2 covers selecting, saving, reopening and retaining an older location. No new browser interaction test was run for this bounded change; user manual testing remains pending.
- **Remaining parent scope:** Managed-ID writes, stable rename relationships and migration of existing free-text records are still on MVP-006A's backlog; this UI-only follow-up does not claim those are complete. Current API continues storing neighborhood names.
- **Progress log:** User authorized both Add/Edit dropdowns before finishing manual testing. Implemented shared active-list loading and required dropdown, added preservation regression tests, verified, and moved UI portion to Done without changing existing data.

### MVP-006 follow-up — Default neighborhood

- **Status:** Success
- **Accepted:** User confirmed all manual tests passed on 2026-09-20. Existing verification evidence below is historical, not a new test run.
- **Owner:** Codex `/root`
- **Started / completed:** 2026-09-20
- **Progress:** 100%
- **Scope:** Set existing active Bole (neighborhood 1) as the local search default. No application code, other neighborhood or ranking changes.
- **Verification:** Validated and saved only `SearchPolicy.default_neighborhood` in a transaction; live web-proxied search options returned `defaults.neighborhood: 1` and the Bole choice. Refresh the landing page to load the new default. Overall MVP-006 user manual acceptance remains pending.

### MVP-006 follow-up — Landing navigation

- **Status:** Success
- **Accepted:** User confirmed all manual tests passed on 2026-09-20. Existing verification evidence below is historical, not a new test run.
- **Owner:** Codex `/root`
- **Started / completed:** 2026-09-19
- **Progress:** 100%
- **Scope:** Removed only My cars from the landing page; My account, results navigation and other pages remain unchanged.
- **Verification:** `make web-check` passed TypeScript and 41 tests; `cd frontend && npm run test:http` passed, including landing-link absence and unchanged My account/results navigation assertions.
- **Progress log:** User authorized this limited follow-up; claimed Doing before editing, made the one-line conditional change, verified and returned to Done. Overall MVP-006 manual acceptance remains pending.

### MVP-006 — Search and vehicle discovery

- **Status:** Success
- **Accepted:** User confirmed all manual tests passed on 2026-09-20. Existing verification evidence below is historical, not a new test run.
- **Owner:** Codex `/root`
- **Started / updated:** 2026-09-19
- **Progress:** 100% — accepted
- **Authorization:** User explicitly authorized implementation after search/results UI and ranking discussion. MVP-006A owner dropdown remains separate.
- **Scope:** Public search and results in Apple Inspired/Teal themes, no map or sign-in requirement. Neighborhood dropdown; pickup date/time defaults to Ethiopia today + two days at 09:00; return defaults one day later and shares pickup time. Whole 24-hour periods. Filters: total ETB cost, category, driver Any/with/without, seats, transmission, fuel, condition and minimum model year. Stable pagination and Recommended/Lowest price/Newest model year sorts.
- **Location administration:** Three internal numbered zones, never exposed to renters. Admin-managed neighborhoods with active default, one active default search neighborhood, rename/deactivate/reactivate and protected deletion while referenced. Existing listing free text preserved; owner dropdown and explicit migration remain MVP-006A. Transitional exact normalized-name lookup informs ranking without silently rewriting listings; unmatched names get the other/unknown score and are not excluded. Renaming a managed name can break a legacy free-text match until MVP-006A; documented explicitly.
- **Ranking:** Backend-only 50% location, 35% total cost, 15% condition; admin-editable weights and read-only preview. Location scores same 100 / same zone 70 / other 30; condition Excellent 100 / Good 75 / Fair 50. Price score = cheapest qualifying total / car qualifying total × 100. Per-car admin bonus 0–30, default 0, only Recommended; no paid ads or automatic expiry. Any driver mode uses cheapest available qualifying option for filtering/ranking while displaying available option totals. All publication, availability and filters apply before ranking; no actual reservation enforcement claimed before MVP-007.
- **Acceptance:**
  - [x] Location/ranking/bonus admin controls with validation, protected deletion and read-only ranking preview.
  - [x] Public API defaulting/filtering/ranking/availability/pagination, generated shared contracts and regression tests.
  - [x] Responsive search/results/detail experience, functional filters, no maps or fabricated features; browser checks completed. Full user accessibility/visual acceptance remains in the manual checklist.
  - [x] Documentation, automated verification and manual test instructions (`docs/vehicle-search.md`).
  - [x] User manual acceptance — all manual tests passed, confirmed by user on 2026-09-20.
- **Verification by Codex, 2026-09-19:**
  - `make test`: 159 tests passed; final default-neighborhood/inactive-zone guard then verified by `python manage.py test vehicles.test_discovery` in Compose (19 passed).
  - `make web-check`: TypeScript and 41 tests passed. `make web-build`: production build passed. `cd frontend && npm run test:http`: all public/account/owner/theme HTTP checks passed.
  - Native `scripts.web_vehicle_smoke.run(browser_review=True)` through the real Next proxy: search totals/photos, auth/CSRF, availability, photo storage, review/pause/reapproval, conflicts, pagination and logout passed. Only its exact disposable accounts/cars/photos/audit events were cleaned; existing data preserved.
  - Browser: desktop search/result card, loaded stored cover/detail images, category and seats filters, empty results, 320px layout without horizontal overflow/clipped dates, validation error focus and corrected-date resubmission, return time following pickup. Temporary viewport restored and agent-created tabs closed. Both themes also checked by HTTP/token contrast tests; user 200% zoom/keyboard/theme acceptance remains pending.
  - Ruff, `git diff --check`, Django migration drift check and OpenAPI validation passed. Additive migration applied locally; no cloud deployment, reset, commit or push.
- **Progress log:**
  - 2026-09-19 — Claimed authorized implementation. Preserved dirty workspace and all existing user data. No implementation of MVP-006A, bookings or payments.
  - 2026-09-19 — Added migration/API/admin, generated contracts and web search. Initial suite: 157 backend/41 frontend tests passed. Browser review found clipped dates at 320px; corrected by stacking date/time controls on small screens.
  - 2026-09-19 — Added promotion permission/audit coverage and default-location guard, completed checks/docs, moved to Done. Next step is manual acceptance; MVP-006A is not started. Real neighborhoods/default remain administrator setup, not invented seed data.

### MVP-005 — Define vehicle availability

- **Status:** Success
- **Owner:** Codex `/root`
- **Started:** 2026-09-18
- **Last updated:** 2026-09-19
- **Progress:** 100% implementation and user acceptance complete
- **Notes:** Host calendar, manual blocks, daily rental boundaries, and prevention of overlapping confirmed bookings.
- **Confirmed decision (2026-09-18):** One rental day is 24 hours from pickup. Rentals use whole-day increments, with no half-day or hourly rentals. For example, Monday 10 a.m. to Tuesday 10 a.m. is one rental day. This clarifies rental duration, not owner calendar-block boundaries.
- **Confirmed availability/channel (2026-09-18):** Cars are available by default, subject to existing listing publication requirements, owner blocks, pending reservation holds and confirmed bookings. Renters initiate rentals through the website. This does not cancel the planned mobile client.
- **Confirmed owner controls (2026-09-18):** Available every day (default); available on selected weekdays (recurring, such as Saturday/Sunday); and block specific calendar dates as exceptions to either schedule. Blocked dates, pending reservation holds and confirmed bookings override the recurring schedule. Availability checking must cover the entire requested rental interval, not just the pickup date, and be shared by future search and booking operations.
- **Confirmed timezone (2026-09-18):** Pickup, return, recurring weekdays and blocked dates use Ethiopia local time (`Africa/Addis_Ababa`), regardless of the renter's device timezone.
- **Confirmed cost display (2026-09-18):** No money collection in the MVP. Display the rental duration and calculated rental cost in ETB, using the selected driver option's daily price and the number of whole 24-hour rental days. No payment gateway or checkout collection is authorized.
- **Confirmed reservation holds (2026-09-18):** Admin approves or declines rental requests for the MVP; owner approval is a possible later feature. A submitted request immediately holds the requested rental interval while pending admin approval. Approval retains the reservation; decline releases it. Renter cancellation of a pending request releases its hold immediately. Owner/renter cancellation after approval is allowed within the deadlines in MVP-007, not after pickup. User expects prompt admin decisions. Overlapping requests must not bypass pending holds. Pending requests do not expire automatically under the current agreed MVP policy.
- **Confirmed pickup and turnaround (2026-09-18, clarified):** Renter selects pickup time when reserving. Gap hours are a single admin-configurable setting applying to all cars, not a per-car owner setting or hard-coded duration. Initial agreed gap is 12 hours. For advance availability, next available time = scheduled return time + applicable gap hours. Late returns are handled manually by admin, not automatically rescheduled. Changes to global gap hours apply to new reservations while preserving existing reservations and their previously agreed gap; retain the applicable gap with each reservation. Rental pricing remains based on rental days, not a buffer fee.
- **Confirmed schedule protection (2026-09-18):** Owners cannot block dates or change recurring availability in a way that conflicts with pending or approved reservations without first resolving those reservations. Preserve existing reservations; never silently cancel or invalidate them on a schedule edit.
- **Confirmed return-time rules (2026-09-18):** Without-driver scheduled returns must be between 06:00 and 22:00 Ethiopia local time; no returns after 22:00 or before 06:00. With-driver rentals may return at any time. For either driver option, flag a scheduled return after 20:00 or before 06:00 as unusual for the approving admin; the warning does not override the without-driver restriction. Whole 24-hour rental increments imply the same time of day at pickup and return; explain invalid times rather than silently changing duration or price. Late returns are manually handled by admin.
- **Confirmed owner UI (2026-09-18, clarified):** Add an Availability section in My cars offering Every day (default), Weekends only (Friday 18:00 through the end of Sunday, with driver-specific return limits), and Selected weekdays with weekday checkboxes, plus a calendar to block specific dates. Implementation was subsequently authorized below.
- **Confirmed weekend window (2026-09-18):** Weekend availability begins Friday at 18:00 and ends at the end of Sunday (Monday 00:00), Ethiopia local time. With-driver returns may reach that end-of-Sunday boundary; without-driver weekend returns must be before Sunday 22:00 as specified by the user. This supersedes the earlier Saturday/Sunday-only example and requires time-aware weekend availability rather than whole-weekday checkboxes alone. Other without-driver return rules remain in force. Whole 24-hour rental increments remain agreed; the availability-window end does not itself extend a rental beyond its booked duration.
- **Confirmed return verification (2026-09-18, clarified):** Admin calls to confirm return. Until checked, assume scheduled return and apply the reservation's gap; an unchecked return does not block renting or restart the gap. If admin confirms the car has NOT returned, block new reservations for that car and flag affected existing subsequent pending/approved reservations for admin cancellation. Do not automatically cancel those reservations. Distinguish unchecked, returned and confirmed-not-returned outcomes; this operational block is separate from owner schedule and listing approval/pause. When the car subsequently returns, admin records actual return time, resolves the non-return block, and recalculates next availability as actual return time plus that reservation's applicable gap hours, still subject to recurring availability, date blocks and other reservations. Do not revive canceled reservations automatically.
- **Confirmed gap/schedule interaction (2026-09-18):** The preparation gap may extend outside the owner's recurring availability. Only the rental interval must fit that schedule; the gap still prevents another rental until it ends. A subsequent rental must independently fit the owner's schedule and avoid date blocks, reservations and applicable gaps. For example, a Sunday return may have a gap extending into Monday without making a weekend-only car rentable on Monday.
- **Later booking discussion:** Pending requests whose pickup time has passed and admin handling of emergencies after cancellation deadlines remain for MVP-007. Booking lifecycle and return verification implementations remain MVP-007/MVP-010; their availability implications are recorded here. The later workflows remain deferred; availability implementation was authorized below.
- **Authorization:** User explicitly authorized implementation on 2026-09-18. Implement availability foundation only: owner schedule/date-block UI and API, global admin gap setting, shared availability checks, tests and documentation. No real reservation lifecycle, search, notifications or return verification. Preserve earlier decisions as future integration requirements.
- **Acceptance criteria:**
  - [x] Owner can save every-day/weekend/selected-weekday availability and block/unblock dates with authorization, revision checks and audit history.
  - [x] Backend handles Ethiopia time, whole 24-hour rentals, return restrictions, weekend boundaries and gap overlap rules.
  - [x] Admin can edit one global gap setting, initially 12 hours, with stale-write protection.
  - [x] Future occupied-interval/non-return integration interfaces tested without creating reservation workflows.
  - [x] Web UI, shared generated contracts, migration, regression checks and manual documentation verified.
  - [x] User manual acceptance — user confirmed completed testing includes MVP-005 on 2026-09-19.
- **Progress log:**
  - 2026-09-18 — Claimed authorized MVP-005 implementation. Actual reservations and return verification remain later-card integrations; existing development data will be preserved.
  - 2026-09-18 — Added lazy-default owner schedules, date blocks, seeded global policy, revision/audit-protected API/admin, reusable Ethiopia-time evaluator and responsive owner UI. Initial regression suite passed 131 tests; frontend 31 tests passed. Real proxy checks passed; finishing final run after an additional schedule-protection boundary test.
  - 2026-09-18 — Codex verification: `make test` passed 132 tests; `make web-check` passed TypeScript and 31 tests; `npm run build -- --webpack` in frontend/apps/web passed production build. Changed Python files passed Ruff. Migration dry-run reported no changes and OpenAPI validation passed; migration 0003 applied locally and generated contracts refreshed.
  - 2026-09-18 — Real Next→Django smoke (`scripts.web_vehicle_smoke.run(browser_review=True)`) passed availability persistence/preview, CSRF, owner isolation, stale revisions and existing vehicle/photo flows. Browser verified weekend/date-block saves and reload persistence; 390px viewport had no horizontal overflow. Native datetime-local filling was unreliable in browser automation: picker interaction and full theme/keyboard checks remain for user acceptance; API/proxy preview checks passed. Disposable fixtures were cleaned; existing data preserved.
  - 2026-09-18 — Moved to Done, not Success. Manual guide: `docs/vehicle-availability.md` (11 steps); entry: My cars → Manage car → Availability. No actual reservations/search/return workflows or external deployment introduced.
  - 2026-09-19 — User confirmed completed manual testing includes MVP-005. Recorded user acceptance and moved this card to Success / Completed tasks. No new test run or application changes in this status update. Search, reservation lifecycle and return verification remain separate tasks.

### MVP-016 — Admin queue for unreviewed vehicle photos

- **Status:** Success
- **Owner:** Codex `/root`
- **Started:** 2026-09-17
- **Last updated:** 2026-09-18
- **Progress:** 100% implementation and user acceptance complete
- **Depends on:** MVP-004 photo storage and review metadata
- **Authorization:** User authorized MVP-016 next, before returning to MVP-005. Proceed while MVP-004 manual acceptance remains pending so both photo tasks can be tested together.
- **Scope:** Admin queue across all listings, defaulting to unreviewed photos. Thumbnails/full-size viewing, car/owner and uploader/time, explicit individual review/delete confirmation, reviewed/all filters, search and 25-item pagination. Reuse existing locked/audited services and private image delivery. No bulk actions or generic photo model mutations.
- **Acceptance criteria:**
  - [x] Admin can browse unreviewed vehicle photos across cars and identify associated car, uploader and upload time.
  - [x] Explicit review records admin/time and removes the photo from the unreviewed queue, without hiding it from the car.
  - [x] Admin deletion uses existing photo minimum/visibility rules and durable object cleanup; approval/pause settings are preserved.
  - [x] New uploads start unreviewed and display subject to existing listing visibility, without a new photo-approval gate.
  - [x] User completes combined MVP-004/MVP-016 manual acceptance.
- **Progress log:**
  - 2026-09-17 — Claimed the authorized queue card. Reused existing permission-checked, revision-protected review/deletion services and private image delivery. MVP-005 remains discussion/planning only; its implementation has not begun.
  - 2026-09-17 — Implemented read-only admin queue and service-backed actions. Added six tests covering cross-listing filters/search/pagination, attribution, review/audit, deletion/minimum/cleanup, permissions, CSRF, stale revisions and generic-mutation denial. Initial targeted run caught a wrong service name in the test; corrected it. Full `make test` passed **115 tests** and temporary test database was removed normally.
  - 2026-09-17 — Ruff lint/format passed for both changed Python files; migration drift check reported no changes. Running local queue returns the expected authentication redirect. Updated README, AGENTS and combined manual checklist. Moved to **Done**, not Success. No production deployment, development-data mutations, browser visual QA or frontend build performed for this admin-only change.
- **User acceptance:** 2026-09-18 — User confirmed both photo tasks completed successfully and explicitly authorized marking Success. Codex `/root` recorded acceptance; no code changes or tests rerun for this status update.
- **Next handoff:** Discuss/refine MVP-005 availability; implementation is not yet authorized.

### MVP-004 — Vehicle photo upload and management

- **Status:** Success
- **Owner:** Codex `/root`
- **Started:** 2026-09-17
- **Last updated:** 2026-09-18
- **Progress:** 100% implementation and user acceptance complete
- **Authorization:** User explicitly requested implementing MVP-004 after agreeing on the photo requirements.
- **Scope:** Five photos per vehicle, 10 MB per original upload, JPEG/PNG/WebP/HEIC/HEIF input and normalized display images; private S3-compatible storage using SeaweedFS locally and R2 configuration in production. My cars photo upload/preview/gallery/delete/cover controls and five generic SVG photo-angle guides (front, front passenger angle, rear, driver interior, rear seats). One configurable required photo for approval/publication; owner cannot delete below the minimum on approved cars; admin may delete, hiding insufficient-photo listings. First photo defaults to cover. Record uploader/time and optional reviewer/time; photos start unreviewed and review does not gate display. Individual admin browsing/review/deletion is in scope; the cross-listing unreviewed queue remains MVP-016.
- **Boundaries:** No cloud provisioning, private trip photos, bookings, native app, or MVP-016 queue implementation. Existing accounts/listings/storage preserved. Existing approved cars without photos need photos to become publicly visible under the new rule.
- **Resolution assumption:** No response yet on a hard 1200-by-800 minimum; smaller valid images remain accepted with visible quality guidance. Environment settings can enforce a minimum later. Resize maximum 2400 pixels on the longer side; never upscale.
- **Acceptance criteria:**
  - [x] Validated image upload and normalized metadata-free storage for all five input formats, enforced file/count limits and durable deletion retry.
  - [x] Listing approval/public visibility and owner/admin deletion enforce the agreed photo minimum without changing review/pause state unexpectedly.
  - [x] Owner web upload, preview, gallery, cover/delete controls and five accessible illustrated guides implemented with shared themes and responsive layouts; final user keyboard/theme/zoom acceptance below.
  - [x] Individual photo admin browsing, uploader attribution, review marking and audited deletion implemented with permissions.
  - [x] API contracts, configuration, automated checks, local storage integration and manual instructions verified and documented.
  - [x] User manual acceptance.
- **Progress log:**
  - 2026-09-17 — Claimed the authorized card; inspected existing implementation and asked about the remaining photo-resolution preference.
  - 2026-09-17 — Added private storage, image decoding/normalization, durable deletion retry intents, photo API, upload/gallery/guides and individual admin controls. Local Compose rebuild and additive migration succeeded. `make test`: **109 passed**, including PostgreSQL upload/delete concurrency. `make web-check`: **27 passed** plus TypeScript. `make web-vehicle-test` passed real multipart upload, S3 content, cover/delete and access checks; unique fixtures cleaned without changing existing data.
  - 2026-09-17 — Desktop and 390px phone browser visual checks completed using a disposable fixture. Fixture cleanup completed successfully. Added final async-unmount guard to prevent late photo responses from restoring a dismissed private view. README, AGENTS and the ten-step `docs/vehicle-photos.md` checklist updated. Moved to **Done**, not Success; user acceptance pending.
- **Verification notes:** Production web build passed with `npm run build -- --webpack` (Next's supported alternative compiler). Default Turbopack build was blocked by this environment's compiler-port permission, even on the escalated attempt; do not report the default build as passing. Migration drift check and OpenAPI validation passed. Ruff lint passed; changed Python files formatted (unrelated pre-existing core formatting differences left untouched). Shared API contracts regenerated, not hand-edited. No production R2 provisioning/testing performed.
- **User acceptance:** 2026-09-18 — User confirmed both photo tasks completed successfully and explicitly authorized marking Success. Codex `/root` recorded acceptance; no code changes or tests rerun for this status update.
- **Operations handoff:** Production requires a periodic `cleanup_vehicle_photos` job for failed deletions/abandoned uploads; local command is `make photo-cleanup`.

### MVP-002 — Define accounts, roles, authentication, and permissions

- **Status:** Success
- **Owner:** Codex `/root`
- **Progress:** 100% — implementation complete; user-confirmed manual tests passed
- **Started:** 2026-09-07
- **Last updated:** 2026-09-13
- **Depends on:** MVP-001
- **Acceptance:** User confirmed all manual tests passed on 2026-09-13 and explicitly requested **Success** and placement among completed tasks. MVP-003 discussion is next; no implementation of that card is authorized by this status update.
- **Authorization:** User explicitly assigned and authorized starting MVP-002 on 2026-09-07. This direct assignment permits work to begin with MVP-001 still **Done**; it does not promote MVP-001 to **Success** or authorize other cards, frontend implementation, paid services, or external deployment.
- **Goal:** Build the shared Django account model, account APIs, authentication, account lifecycle, and account administration used by both mobile and web. This is backend work, not customer-facing frontend implementation.

#### Agreed scope and behavior

**Registration and sign-in**

- Registration requires name and email; phone is optional. Do not ask users to choose renter or owner, or require a password during initial registration.
- Create the account with email verification false, then send an email verification code. A valid code verifies the email and signs the user in. An unverified account cannot book or publish listings. New email codes/links expire after 30 minutes, per the 2026-09-08 update; existing issued challenges retain their stored expiration.
- After verification, the planned UI prompts the user to set a password, with a skip option. Password setup is optional and remains available later through account settings.
- Support email/password login and an alternative email-only login. The login email contains both a sign-in link and a code: the link can be used on the receiving device, or the code entered on a different device. Both methods access the same account.
- Provide logout and authenticated access to the account holder's own profile. Keep one shared versioned API contract under `/api/v1` for mobile and web.
- User-confirmed persistence policy: no server-side inactivity/age expiry for customer login sessions. Browser cookies are persistent and renewed during use, subject to browser retention limits; mobile credentials remain valid until revoked. Explicit logout, self-deactivation, and admin suspension revoke access; restoration never resurrects revoked credentials. Email verification/login challenges still expire quickly. Device storage loss or browser deletion can require signing in again.
- Abandoned registration must be resumable through verification. Repeated registration must not overwrite an existing account's name, profile, password, or status, or create a duplicate account for the same email.
- Codes and links must be short-lived, single-use, purpose-bound, and protected against guessing and excessive sends. Redeeming either credential in a login email must invalidate the other for that login request. Do not expose credentials in ordinary logs or expose account existence through unauthenticated responses.

**Account data, contacts, and privacy**

- Agreed business fields are name, email, optional phone number, optional WhatsApp number, email-verification state, and account lifecycle state. Include the authentication, identifiers, timestamps, and administrative permission data required to support these behaviors. Do not invent additional personal-information fields under the earlier request for a “full” model.
- Phone is optional for account creation but required before submitting a rental booking. No phone/SMS verification, driver's-license verification, or identity-verification workflow is in this MVP.
- Planned phone UI uses a country/calling-code dropdown and a separate national-number input. Store the complete normalized phone number in one text field using E.164, with a separate optional WhatsApp field in the same format. Backend formatting checks do not prove ownership or reachability.
- For Ethiopian numbers (`+251`), do not prompt for WhatsApp. For other calling codes, show an optional WhatsApp field prefilled from the phone number, which the user can change or clear. Do not infer a WhatsApp contact for an Ethiopian number when no WhatsApp field was offered. No WhatsApp messaging integration is included.
- Email, phone, and WhatsApp are private to the account holder and authorized administrators, not other customers, including during bookings. Public/customer-facing account representations must not disclose these fields.
- The future owner profile displays the owner's name and all their publicly available car listings. Renter representations display name and an optional profile picture if one exists. Profile-image storage/upload and vehicle aggregation are follow-up integrations, not permission to build media or vehicle features in this card.

**Permissions and lifecycle**

- One customer account can rent cars and own listings. Do not add a mutually exclusive renter/owner account role or signup selection. Ownership and rental permissions derive from relationships to individual vehicles and bookings; view switching in a client grants no permissions.
- Administrator access is explicitly assigned, never self-selected through registration or profile updates. Configure account management in Django Admin; wider vehicle and booking administration stays in its respective cards.
- Deactivation retains the account and its existing records. Distinguish self-deactivation from administrator suspension while enforcing that inactive accounts cannot perform normal authenticated marketplace actions, including through previously issued sessions/tokens.
- A self-deactivated user can reactivate the existing account after proving email ownership and explicitly confirming reactivation. Re-registering with the same email must guide this flow without replacing the account.
- An administrator-suspended account can only be restored by an authorized administrator. Email verification, password login, and re-registration must not bypass suspension. Record important administrative status changes and their actor/time.
- Users who lose access to their email may create a new account with another email. Do not implement account recovery through support, merge accounts, or automatically transfer existing bookings/listings. Different-email registration is not identity verification and cannot prevent a suspended person from creating another account.

#### Acceptance criteria

- [x] Account models and migrations support the agreed fields, optional contacts/password, independent email verification, and distinguishable self-deactivation/admin suspension without a permanent renter/owner role.
- [x] Name/email registration creates one unverified account; verification succeeds with a valid code, and repeated/abandoned registration is handled without overwriting an existing account.
- [x] Verification signs the user in and exposes enough account state for clients to offer optional password setup; accounts without a password can still use email login.
- [x] Email/password login, email-link login, cross-device code login, password setup, and logout work through documented APIs. Expired, incorrect, reused, or wrong-purpose credentials are rejected; link/code redemption cannot grant access twice for one request.
- [x] Authentication resend/attempt limits and non-disclosing responses have automated tests. Exact expiry values and limits are documented when implemented.
- [x] Authenticated users can read/update allowed fields on their own profiles but cannot read another customer's private contacts, grant themselves admin privileges, or change verification/suspension state through profile updates.
- [x] Phone and WhatsApp storage/validation handle international input and optional values. Account-level rental eligibility reports a missing phone; enforcement at actual booking submission is explicitly handed off to MVP-007 rather than implementing bookings here.
- [x] Self-deactivation blocks existing and new normal authenticated access; email-verified confirmation restores the same self-deactivated account and preserves its records.
- [x] Admin suspension cannot be bypassed through any customer login, registration, or reactivation flow; authorized admin restoration and audit evidence are tested.
- [x] Django Admin supports account inspection and authorized lifecycle management; customer APIs never return password hashes or authentication secrets.
- [x] OpenAPI documentation and local testing instructions cover registration, email/code delivery during development, both login methods, optional password setup, profile privacy, logout, and lifecycle behavior.
- [x] Container and native PostgreSQL-backed tests pass sequentially, existing runtime checks remain passing, and exact commands/results are recorded. Preserve existing development data; any account-model migration requiring data loss needs separate authorization.

#### Scope boundaries and handoffs

- MVP-003 / MVP-006: integrate the owner profile's public car listings once vehicle models and visibility rules exist; do not expose private contacts through listings.
- MVP-004 / MVP-011: support optional profile pictures through external object storage. Vehicle photos become visible immediately after upload; admins may delete a single photo without affecting the other photos or retaining approved/rejected photo status. This photo rule does not decide the vehicle listing's approval lifecycle.
- MVP-007: require a verified, active account and a supplied phone number before booking; enforce renter/owner relationship permissions in actual booking workflows. Define handling of existing trips when an account is deactivated or suspended before those workflows are implemented.
- MVP-013 / MVP-014: implement the agreed registration/password prompt, alternate login, split phone inputs, conditional WhatsApp input, and profile displays later. No customer-facing web/mobile screens are implemented by MVP-002.
- Email authentication delivery belongs to this card, while booking-notification emails remain MVP-009. No email provider, paid service, SMS service, or production credentials have been selected or authorized by this planning update.
- Before implementation, resolve security-sensitive technical choices such as browser/mobile credential storage and email delivery configuration. Do not silently choose a paid provider or start an external deployment. Email-address changes and a dedicated password-reset flow have not been scoped; do not introduce an unverified email-change path through generic profile editing.
- No hard account deletion, identity checks, account merging, frontend application, vehicle/booking implementation, or Kubernetes configuration in this card.

#### Progress log

- 2026-09-13 — User confirmed all manual tests passed and explicitly requested **Success**. Codex `/root` moved MVP-002 from **Undone** to **Success — Completed tasks** and recorded user acceptance. Board-only update; no tests rerun or application changes. MVP-003 remains in **Backlog** for scope discussion, with no implementation started.

- 2026-09-07 — Codex `/root` completed owner verification and moved MVP-002 to **Done**, not **Success**. `make local-test` and `make test` each pass 44 tests including PostgreSQL concurrency tests; migrations, OpenAPI validation, lint, local HTTP probes, and production image build pass. Fixed unsupported-field error responses and worker-thread connection cleanup found during testing. The failed test teardown left only `test_carsharing`; after confirming no active connections, Django replaced that temporary test database and subsequent suites cleaned up normally. No development data or volumes were deleted. Local API/PostgreSQL are left running for manual testing.

- 2026-09-08 — User approved the simplified confirmation-email wording and changed expiry from 10 to 30 minutes. Codex `/root` temporarily reopened MVP-002 as **Doing** for this bounded follow-up: update confirmation text/HTML, new-challenge lifetime, regression tests, and documentation. Manual acceptance remains pending; return to **Undone** after verifying the follow-up. No customer verification screen or external email delivery is authorized.
- 2026-09-08 — Email follow-up verified by Codex `/root` and returned to **Undone**, per the user's manual-testing hold. Confirmation messages now use the approved subject, welcome, labeled HTML confirmation link, signup-screen code instructions, and 30-minute expiry notice, with a plain-text fallback. No separate technical purpose/request lines in confirmation copy. New challenges use 1,800 seconds; existing issued deadlines are unchanged. `make test` and then `make local-test` each passed 46 tests, including code/link validity at 29:59 and rejection at 30:00; Ruff passed. Documentation updated. No real email sent, customer screen built, or manual acceptance recorded.

- 2026-09-07 — Corrected the prior transcription/interpretation: the user explicitly meant **Undone** (U-N-D-O-N-E), not **Done**. Moved MVP-002 to **Undone** because manual testing is unfinished. Existing implementation and automated test evidence are preserved; wait for the user's results. No code changes or new tests were performed.

- 2026-09-07 — Implemented additive account/profile models, database-backed revocable logins, local private email files, code/link redemption, optional passwords, self-only profile editing, public name-only representations, and audited lifecycle administration. Initial native run executed 38 tests and found two errors in unsupported-field error formatting; fixing that path before rerunning. Existing development database contained zero auth users before migration; no tables or records were removed. Link tokens are API-ready; actual link-handling customer screens remain a frontend handoff.
- 2026-09-07 — User approved the local email and browser/mobile authentication setup and requested no routine session expiry. Resumed **Doing**. Preserve the default Django user table with an additive account profile; customer credentials are revocable, database-backed, and checked against current account/user status on every request. No external email provider or frontend application is being created.
- 2026-09-07 — User explicitly authorized starting MVP-002. Codex `/root` claimed the card and inspected the existing Django settings, routes, dependency declarations, and Compose setup. The project uses Django's default user model, and no email delivery or customer API authentication configuration exists yet. Existing files are untracked and will be preserved. Docker status inspection was denied by the sandbox socket boundary; no containers or data were changed. Confirm the email-development workflow and browser/mobile authentication approach before implementing those security-sensitive choices, as required by this card.
- 2026-09-07 — Paused as **Blocked** for the technical-choice confirmation above, following the user's request not to decide material setup details silently. No application code or dependencies changed. Django email and DRF authentication documentation were reviewed; no real emails sent or service accounts created.
- 2026-09-07 — Codex `/root` recorded the user's account-planning decisions and acceptance criteria and moved MVP-002 from **Backlog** to **Ready**. The user's “Go ahead” authorized the offered board documentation step, not implementation. MVP-001 remains **Done**; no application files, dependencies, infrastructure, or running services were changed.

#### Verification evidence

- User acceptance, 2026-09-13: user confirmed all manual tests passed and explicitly requested MVP-002 be marked **Success** and moved to completed tasks. Codex `/root` recorded acceptance and updated the board only; no tests were rerun or application code changed for this update.
- Owner verification by Codex `/root`, 2026-09-07 (local date); automated verification evidence follows.
- `make local-test` — 44 tests passed on native Python/PostgreSQL, including concurrent code/link redemption (exactly one login), duplicate registration (one account/user), and atomic rate limiting. Temporary test database teardown succeeded.
- `make test` — 44 tests passed inside Docker, run after the native suite finished. Temporary test database teardown succeeded.
- `backend/.venv/bin/ruff check backend` and format checks for accounts/configuration — passed.
- `docker compose exec -T api python manage.py makemigrations --check --dry-run` — no changes detected.
- `docker compose exec -T api python manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yaml` — passed without warnings/errors.
- `make deploy` and `docker compose config --quiet` — passed; API/PostgreSQL healthy, separate migration service exited 0.
- `make build-production` — production image built successfully with the accounts app. No registry push or external deployment.
- Host HTTP: `/readyz/` returned ready/database available; API docs returned 200; unauthenticated `/api/v1/accounts/me/` returned 401.
- Runtime local-email smoke check: asserted the configured backend is the private file backend, then wrote a harmless smoke-test email without an account or credential. No external email sent. Tests verify file/directory permissions and code/link contents.
- Data preservation: development auth-user count was 0 before migration and remains 0; development account count remains 0 after testing. Only additive account tables were created, and no test database remained after the successful suites.
- Handoff: customer-facing sign-in/link-confirmation UI, profile images, owner vehicle collections, and booking enforcement remain later-card integrations. This card implements and tests link-token redemption via API, not a clickable customer login screen. Real production email delivery/provider, client secure storage, trusted ingress/client-IP policy, and production end-to-end testing remain deployment/frontend setup work. README.md and AGENTS.md document current behavior, session persistence tradeoffs, exact limits, and manual account testing.

---

## Backlog

These are provisional MVP components. They must be discussed and refined before being moved to **Ready**.



### MVP-006A — Owner neighborhood dropdown

- **Status:** Backlog — remaining managed-reference migration; UI portion tracked below
- **Owner:** Unassigned
- **Progress:** UI portion Success; managed-reference migration not started
- **Depends on:** MVP-006 admin-managed zones/neighborhoods and renter search dropdown; user authorized this UI change before completing MVP-006 manual testing.
- **Sequence:** Complete before launch. User authorized the owner dropdown UI before finishing MVP-006 testing; that portion is Done. Storage/API reference migration still needs an agreed transition plan.
- **Scope:** Replace neighborhood free-text entry in owner add/edit car forms with a dropdown using the same managed neighborhood list as renter search. Do not create a separate owner list.
- **Location rules:** New neighborhoods are active by default. Admin can rename, activate or deactivate them. Inactive neighborhoods cannot be newly selected; existing car references remain valid. Deletion always checks references and is allowed only when unused, regardless of how long a neighborhood has been inactive.
- **Migration planning:** Resolve existing free-text car locations before launch without guessing matches, deleting cars or losing their original location data. Exact transition procedure remains to be agreed before implementation.
- **Acceptance criteria:**
  - [x] Owner add/edit forms use the same active neighborhood choice list as renter search (UI portion).
  - [ ] New selections respect active status; existing references survive deactivation/renaming.
  - [ ] Existing free-text locations are handled through an explicitly agreed migration process.
  - [ ] API validation, frontend tests and user manual acceptance recorded before launch.
- **Progress log:**
  - 2026-09-19 — User named the agreed post-MVP-006, pre-launch owner dropdown requirement MVP-006A. Recorded planning only; no implementation authorized or performed.
  - 2026-09-20 — User authorized dropdowns in Add and Edit car. Completed bounded UI portion with 42 frontend tests and production build passing; see Done card. Bulk managed-reference migration remains a separately agreed pre-launch step; no guessing or rewriting existing locations.

### MVP-007 — Earlier booking decisions (implementation card in Done)

- **Status:** Superseded planning notes; see the authorized Doing card below.
- **Confirmed decision (2026-09-18):** Admin approval/decline for MVP; owner approval may be introduced later. Pending requests immediately block their rental intervals. Approval keeps dates reserved; decline releases them. Renters may cancel their own pending requests, immediately releasing the held interval. User expects quick admin decisions. Reject overlapping requests against both pending and approved reservations, including concurrent submissions, and account for the admin-configurable global post-return gap in MVP-005 (initially 12 hours). Pending requests do not expire automatically; handling requests still pending after scheduled pickup remains to be discussed. Renter chooses pickup time when reserving.
- **Confirmed cancellation policy / Terms of Service requirement (2026-09-18, clarified):** Owners may cancel only at least three hours before scheduled pickup/delivery (the exact three-hour cutoff is allowed). Renters may cancel any time strictly before scheduled pickup, including after approval. Neither may use cancellation after the rental starts. Example: pickup tomorrow at 12:00 noon Ethiopia local time means owner cancellation through 09:00 inclusive; renter cancellation before 12:00, not at or after 12:00. This replaces the earlier “at any time” wording. Include these deadlines in the future Terms of Service; no Terms page or application behavior is implemented by this planning update. Handling owner emergencies inside the three-hour window remains to be discussed; no admin exception is assumed.
- **Confirmed cancellation history (2026-09-18):** Retain canceled reservation records, including reservation identifier, canceling actor/role (renter or owner) and cancellation time, in a list for admin review. Do not delete the reservation when canceled. Admin review is after cancellation, not permission to cancel. Whether review needs an explicit reviewed marker remains to be clarified.

### MVP-009 — Define notifications

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Notes:** Email events for booking requests, decisions, cancellations, pickup, and return. Push and SMS remain deferred unless required.
- **Confirmed cancellation notifications (2026-09-18):** Notify admin through both in-app notifications and email when a reservation is canceled by either renter or owner, as allowed under MVP-007. Include the reservation identifier and canceling role, linking to its retained record for review. Admin recipients and production email delivery configuration remain to be decided; implementation is not authorized yet.

### MVP-010 — Define pickup, return, and trip completion

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Notes:** Pickup confirmation, mileage, optional condition photos, return confirmation, and trip completion.
- **Confirmed return verification (2026-09-18, clarified):** Admin calls to verify return and records the outcome. Unchecked returns do not block renting; normally use scheduled return plus the applicable gap. However, when admin confirms NOT returned, block new reservations and visibly flag existing affected subsequent pending/approved reservations so admin can cancel them. No automatic cancellation or silent deletion of reservations. Distinguish unchecked, returned and confirmed-not-returned outcomes. When that car returns, admin records actual return time, resolves the non-return block, and recalculates availability using actual return plus that reservation's gap, respecting all other availability rules. Canceled reservations are not automatically revived. Planning only; implementation is not authorized.

### MVP-011 — Configure internal administration

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Notes:** Django Admin configuration for users, vehicles, approvals, availability, bookings, pricing, cancellations, and trip records.

### MVP-012 — Establish API quality and observability

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Notes:** `/api/v1`, OpenAPI contract, consistent errors, pagination, structured logging, audit fields, and critical-rule tests.

### MVP-013 — Define and build the web client

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Notes:** Next.js, React, TypeScript, and Tailwind CSS are confirmed. Apple Inspired is the default theme; Teal Classic is the alternative. Theme foundation/example is MVP-013A. Next customer screens discussed: registration/sign-in, My cars, vehicle details/editing; API integration remains separate work. It must consume the same public API as the mobile client.

### MVP-014 — Define and build the mobile client

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Notes:** Framework and platform scope remain undecided. It must consume the same public API as the web client.

### MVP-015 — Create provider-neutral Kubernetes deployment configuration

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Depends on:** MVP-001
- **Notes:** Select manifests or Helm after the production container is verified. Cover registry images, configuration, secrets, migration jobs, probes, scaling, rollout, and rollback without provider-specific assumptions.

### MVP-017 — Edit account information and manage passwords

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Last updated:** 2026-09-19
- **Authorization:** User requested a future task only. Discuss remaining choices and obtain implementation approval before moving to Doing.
- **Scope:** Add account editing from My Account: update name, add/change phone and optional WhatsApp details, set up a password if none exists, and change an existing password. Reuse the existing account API and password-setup flow where appropriate; add backend support only where needed. Mobile and web must share the same backend rules.
- **Preserve agreed behavior:** Country-code dropdown plus free-form phone input, stored together as a string. Retain permissive validation, optional phone at registration, required phone before renting, conditional WhatsApp behavior, and no SMS verification. Contact details remain private. Preserve the current four-character customer password minimum and other validators; staff/admin policy is unchanged.
- **Discuss before implementation:** Password-change confirmation (current password and/or verified email proof), handling accounts that sign in by email without a password, and whether password changes revoke other device sessions. Email-address changes and dedicated forgotten-password reset are not automatically included; define verification/recovery separately if requested. No generic edits to account state, verification or permissions.
- **Proposed acceptance criteria:**
  - [ ] Users can edit only their own permitted account information, with prefilled fields, save/cancel, useful errors and persisted changes after reload.
  - [ ] Users without passwords can set one; users with passwords can change it through the agreed confirmation flow.
  - [ ] Existing phone/WhatsApp rules, private contact handling, authentication and CSRF protections remain intact.
  - [ ] Both themes, phone-sized layouts, keyboard access and automated/manual tests cover editing and password flows.
- **Progress log:**
  - 2026-09-19 — Codex `/root` recorded the requested future account-editing task. Planning only; no application changes or tests run.

---

## Ready

No ready cards.

## Doing

No cards in Doing.

## Blocked

No blocked cards.

## Undone

No cards in Undone. MVP-005 is in Success after user manual acceptance.
