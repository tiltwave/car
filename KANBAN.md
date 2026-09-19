# Car Sharing MVP — Kanban Board

This board is the persistent source of truth for project work. Every AI agent or human contributor must update the relevant card directly while working.

## Current handoff — MVP-005 implemented; manual acceptance pending

- **MVP-016 is Success**: user confirmed manual acceptance on 2026-09-18. The admin photo review queue is complete; card moved to completed tasks. Prior verification: 115 backend tests passed.

- **MVP-004 is Success**: user confirmed manual acceptance on 2026-09-18. Vehicle photo upload/management is complete; card moved to completed tasks. No cloud deployment was performed.
- **MVP-005 is Done, awaiting user manual acceptance**: owner schedules/date blocks, global admin gap and shared availability preview are implemented. Backend: 132 tests passed; frontend: 31 tests passed; production build and real proxy smoke passed. Start at My cars → Manage car → Availability; `docs/vehicle-availability.md` has the 11-step checklist. Actual reservations/search/return verification remain later integrations; preview reports that reservation checks are not connected yet.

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

### MVP-005 — Define vehicle availability

- **Status:** Done
- **Owner:** Codex `/root`
- **Started:** 2026-09-18
- **Last updated:** 2026-09-18
- **Progress:** 100% implementation — awaiting user manual acceptance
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
  - [ ] User manual acceptance.
- **Progress log:**
  - 2026-09-18 — Claimed authorized MVP-005 implementation. Actual reservations and return verification remain later-card integrations; existing development data will be preserved.
  - 2026-09-18 — Added lazy-default owner schedules, date blocks, seeded global policy, revision/audit-protected API/admin, reusable Ethiopia-time evaluator and responsive owner UI. Initial regression suite passed 131 tests; frontend 31 tests passed. Real proxy checks passed; finishing final run after an additional schedule-protection boundary test.
  - 2026-09-18 — Codex verification: `make test` passed 132 tests; `make web-check` passed TypeScript and 31 tests; `npm run build -- --webpack` in frontend/apps/web passed production build. Changed Python files passed Ruff. Migration dry-run reported no changes and OpenAPI validation passed; migration 0003 applied locally and generated contracts refreshed.
  - 2026-09-18 — Real Next→Django smoke (`scripts.web_vehicle_smoke.run(browser_review=True)`) passed availability persistence/preview, CSRF, owner isolation, stale revisions and existing vehicle/photo flows. Browser verified weekend/date-block saves and reload persistence; 390px viewport had no horizontal overflow. Native datetime-local filling was unreliable in browser automation: picker interaction and full theme/keyboard checks remain for user acceptance; API/proxy preview checks passed. Disposable fixtures were cleaned; existing data preserved.
  - 2026-09-18 — Moved to Done, not Success. Manual guide: `docs/vehicle-availability.md` (11 steps); entry: My cars → Manage car → Availability. No actual reservations/search/return workflows or external deployment introduced.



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


### MVP-006 — Define search and vehicle discovery

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Notes:** Location and date search, approved/available inventory, minimal filters, sorting, pagination, and address privacy.
- **Confirmed neighborhood preference (2026-09-18):** Renter can select a preferred neighborhood during the search/reservation journey. Prioritize cars in that neighborhood, then nearby neighborhoods, while preserving availability filtering. This is a ranking preference, not an agreed exclusion of cars elsewhere. Current listing neighborhoods are free text, so actual proximity cannot be inferred reliably from names alone. Discuss a managed neighborhood list with nearby-area ordering versus geographic coordinates before implementation; do not invent distances, silently migrate owner-entered locations or implement search under MVP-005.
- **Confirmed ranking (2026-09-18):** Filter eligible inventory first using publication/availability, selected driver option, and renter-selected seats/category/price requirements. Default Recommended order: neighborhood match/proximity, then lower total rental cost for the selected duration and driver option, then better stated condition when location and cost tie, then a stable deterministic tie-breaker. Offer Recommended, Lowest price and Newest model year sorting. Keep ranking transparent; no AI scoring or invented quality/reliability metrics. Ratings, owner cancellation rate and successful-rental history may inform a later ranking once real data exists. User accepted this ranking proposal; neighborhood proximity data/method remains unresolved and is not authorized by this acceptance. Planning only; no search implementation yet.

### MVP-007 — Define booking lifecycle and business rules

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Notes:** Request, accept, decline, expire, cancel, start, complete, and enforce valid transitions in the backend.
- **Confirmed decision (2026-09-18):** Admin approval/decline for MVP; owner approval may be introduced later. Pending requests immediately block their rental intervals. Approval keeps dates reserved; decline releases them. Renters may cancel their own pending requests, immediately releasing the held interval. User expects quick admin decisions. Reject overlapping requests against both pending and approved reservations, including concurrent submissions, and account for the admin-configurable global post-return gap in MVP-005 (initially 12 hours). Pending requests do not expire automatically; handling requests still pending after scheduled pickup remains to be discussed. Renter chooses pickup time when reserving.
- **Confirmed cancellation policy / Terms of Service requirement (2026-09-18, clarified):** Owners may cancel only at least three hours before scheduled pickup/delivery (the exact three-hour cutoff is allowed). Renters may cancel any time strictly before scheduled pickup, including after approval. Neither may use cancellation after the rental starts. Example: pickup tomorrow at 12:00 noon Ethiopia local time means owner cancellation through 09:00 inclusive; renter cancellation before 12:00, not at or after 12:00. This replaces the earlier “at any time” wording. Include these deadlines in the future Terms of Service; no Terms page or application behavior is implemented by this planning update. Handling owner emergencies inside the three-hour window remains to be discussed; no admin exception is assumed.
- **Confirmed cancellation history (2026-09-18):** Retain canceled reservation records, including reservation identifier, canceling actor/role (renter or owner) and cancellation time, in a list for admin review. Do not delete the reservation when canceled. Admin review is after cancellation, not permission to cancel. Whether review needs an explicit reviewed marker remains to be clarified.

### MVP-008 — Decide MVP payments and pricing

- **Status:** Backlog
- **Owner:** Unassigned
- **Progress:** 0%
- **Confirmed decision (2026-09-18):** No money collection in the MVP; display rental duration and calculated ETB cost only. Do not implement a payment gateway, card collection or simulated payment flow. Payment arrangements outside the platform have not been specified.
- **Notes:** Refine cost-display and booking price-snapshot rules with the booking plan. No fees, deposits, refunds or external payment workflow have been authorized.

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

---

## Ready

No ready cards.

## Doing

No cards in progress.

## Blocked

No blocked cards.

## Undone

No cards in Undone. MVP-005 is in Done awaiting user manual acceptance.
