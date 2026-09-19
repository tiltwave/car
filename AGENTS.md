# Contributor instructions

## Agreed project architecture

This project is an API-first car-sharing marketplace. Mobile and web clients must use the same public backend API, and important business rules must not be duplicated in either client.

### Backend

- Language: Python.
- Application framework: Django.
- REST API: Django REST Framework.
- API schema and documentation: OpenAPI generated with drf-spectacular.
- Database: PostgreSQL.
- Internal operations interface: Django Admin.
- Application architecture: modular monolith.
- Public API namespace: begin with `/api/v1`.
- Business rules—including availability, pricing, permissions, and booking-state transitions—belong in the backend.
- Uploaded vehicle and trip images must use external object storage rather than the application filesystem.
- Application configuration and secrets must be supplied through environment variables or the deployment platform's secret mechanism.

### Backend packaging and deployment

- Package the backend as a stateless OCI-compatible Docker container.
- The production container must be portable across conventional Kubernetes providers.
- PostgreSQL and object storage are external services and must not run inside the application container.
- The container must support multiple replicas, graceful shutdown, structured standard-output logging, and non-root execution.
- Provide liveness and readiness endpoints suitable for Kubernetes.
- Run database migrations as a separate deployment operation rather than independently in every application replica.
- Keep Kubernetes resources provider-neutral unless a later board card explicitly introduces a provider-specific requirement.

### Mobile client

- Language: TypeScript.
- Framework: React Native with Expo.
- Routing: Expo Router.
- The mobile application is the primary customer experience and targets iOS and Android from one codebase.

### Web client

- Language: TypeScript.
- UI library: React.
- Framework: Next.js.
- Styling: Tailwind CSS. Default theme: **Apple Inspired** (`#0071E3`); retained alternative: **Teal Classic** (`#0F766E`).
- The web client should use browser-appropriate layouts, navigation, accessibility behavior, shareable URLs, and searchable public vehicle pages.

### Shared theme implementation

- Source of truth: `frontend/packages/design/src/themes.ts`. Theme IDs are `apple-inspired` and `teal-classic`; `defaultThemeId` controls the default for visitors with no saved preference.
- Keep colors semantic and framework-independent, with unitless radius values for future Expo use. Do not hard-code palette hex values into individual screens. Add any necessary semantic token to both themes.
- The web adapter in `frontend/apps/web/lib/theme.ts` generates CSS custom properties, and Tailwind maps those properties to utilities such as `bg-primary`, `text-muted`, and `rounded-card`. Reuse `components/ui.tsx` controls.
- A non-sensitive `carsharing-ui-theme` cookie stores the local browser preference; SSR reads and validates it so the first render uses the right theme. This is not an account setting and never stores auth data. The future Expo app needs its own preference-storage adapter.
- The `/design/themes` page remains a theme/component example. Its example inputs are not persisted or sent to Django. `/` temporarily redirects to `/sign-in`; real account forms are implemented under MVP-013B. Vehicle/photo screens require their own authorized cards.
- Preserve readable contrast and focus states across both themes. Apple Inspired uses `#006EDB` hover instead of brighter `#0077ED` to preserve 4.5:1 contrast with small white text.

### Frontend sharing policy

Mobile and web should share the important non-visual logic without forcing identical interfaces across platforms.

Share whenever practical:

- A generated TypeScript API client and types produced from the backend OpenAPI schema.
- API query, mutation, caching, and error-handling logic.
- Domain types, validation, formatting, and business-facing utilities.
- Authentication API operations.
- Appropriate application state, analytics definitions, and design tokens.

Keep platform-specific when it improves the experience:

- Screen layouts and visual components.
- Navigation and routing integrations.
- Mobile gestures, native capabilities, and secure device storage.
- Browser URLs, metadata, keyboard interaction, and server-rendering concerns.

Planning assumptions are that approximately 70–85% of non-visual frontend logic and 40–55% of total frontend code can be shared. These are targets, not quotas; maintainability and platform quality take precedence.

### Planned repository organization

The intended high-level structure is:

```text
project/
├── backend/                 Django application
├── frontend/
│   ├── apps/
│   │   ├── mobile/          Expo and React Native
│   │   └── web/             Next.js
│   └── packages/
│       ├── api-client/      Generated from OpenAPI
│       ├── domain/          Shared types and rules
│       ├── data/            Shared API operations
│       └── design/          Shared design tokens
├── deployment/              Docker and Kubernetes resources
├── KANBAN.md
└── AGENTS.md
```

Do not create this structure merely because it is documented here. Create only the directories and files required by an authorized **Doing** card.

## Run, deploy, test, and inspect status

Run all `make` commands from the repository root. Docker Desktop must be running, including for native development because PostgreSQL runs in Docker. Use `make help` to list targets. See [README.md](README.md) for detailed configuration and deployment instructions; keep these instructions consistent with the Makefile.

### Run the web client and theme preview

- Frontend commands need Node.js 24 and npm; `frontend/.nvmrc` records the major version. Existing backend-only commands are unchanged. Docker is not required for the theme preview.
- `make web-setup` installs `frontend/package-lock.json` with `npm ci`. Run once and after dependency changes, with the frontend server stopped.
- `make web-run` starts the native Next.js development server; open `http://127.0.0.1:3000/register` or `/sign-in`. `/design/themes` remains the theme example. Ctrl+C stops it. Override with `WEB_PORT=3001` (also configure Django trusted origins/email callback for auth on a different port).
- `make web-check` performs TypeScript and account/vehicle/theme tests. `make web-build` creates the local production build; `make web-start` serves it. No upload or external deployment occurs.
- Account screens require `make deploy` first. The same-origin Next rewrite targets `BACKEND_ORIGIN` (default `http://127.0.0.1:8000`; use 8002 for native Django). Server-only overrides belong in `frontend/apps/web/.env.local`. Cookies are hostname-specific; use 127.0.0.1 consistently with default emailed links.
- `make web-auth-test` uses the running web/API servers, native Python and local PostgreSQL/mailbox. It creates/removes only a unique smoke account and its emails; never broaden its fixture cleanup. Existing data is preserved. `cd frontend && npm run test:http` checks routes/theme CSS without browser interaction.
- `make web-vehicle-test` checks real owner vehicle flows through the running Next proxy with native Python/local PostgreSQL. It creates unique temporary customer/admin accounts and cars, then removes only those exact fixtures and audit events. It never changes existing cars, rates, mail or volumes. See README “My cars web UI — MVP-013C” for the manual checklist.
- `make web-api-generate` exports the running Django schema and regenerates the shared contracts in `frontend/packages/api-client`. Do not hand-edit generated types. Shared account operations take an injected transport; browser CSRF/cookies belong only in the web adapter.
- Development and production outputs are separate (`.next-dev` and `.next`). Generated Next.js agent instructions are retained; read relevant bundled framework docs before editing web code.
- `make deploy` still starts the backend/SeaweedFS Compose stack only. It does not start Next.js yet; the frontend container is a later runtime step.

### Run in Docker

```sh
make deploy
make status
make test
```

- `make deploy` builds and starts the local Compose stack (API, PostgreSQL, and separate SeaweedFS) in the background, runs the separate migration service, and waits for healthy services. `make up` and `make run` are equivalent.
- Open `http://localhost:8000/api/v1/`, `/api/v1/docs/`, or `/admin/` on the same host and port.
- `make logs` follows API logs; Ctrl+C exits the viewer without stopping the application.
- `make migrate`, `make test`, and `make admin` require the development API container to be running. `make admin` interactively creates an administrator.
- `make stop` stops services. `make down` removes project containers and the network but preserves PostgreSQL and SeaweedFS volumes.
- `make storage-test` requires the running development API and SeaweedFS; it checks authenticated S3 upload/read/delete and anonymous rejection, removing only its unique probe object. `make storage-logs` follows SeaweedFS logs.
- `make local-storage` starts SeaweedFS alone for native development. Native tools use `http://localhost:8333`; container tools use `http://seaweedfs:8333`. Local-only bucket/credentials/port are configured with `LOCAL_S3_*` environment variables. Never substitute real R2 credentials into local settings. See README for the optional container-recreation persistence test.

### Run Django natively on the Mac

```sh
# Only if uv is not already available:
make local-install-uv
make local-run
```

`make local-run` prepares Python 3.13 and `backend/.venv` using the locked uv dependencies, starts Docker PostgreSQL, applies migrations, and runs Django at `http://localhost:8002/api/v1/`. Python runs from the local virtual environment, not inside the application container. Ctrl+C stops this foreground Django server; PostgreSQL remains running.

- `make local-setup`: prepare the local Python environment without starting Django.
- `make local-test`: prepare the environment/database, apply migrations, and run Django tests natively.
- `make local-admin`: prepare the environment/database and interactively create an administrator.
- Override the server port with `make local-run LOCAL_PORT=8003` if needed. PostgreSQL is exposed on loopback port 5433 by default.
- Native commands load `.env.example` and optional root `.env` settings, with local database host/port and debug mode set by the Makefile. Never commit secrets or the local virtual environment.
- Native and container development share the same PostgreSQL development data. Do not run their test suites simultaneously because they use the same test database.

### Build and deployment boundaries

- `make build` builds development images without starting services.
- `make build-production` builds the production image; optionally set `IMAGE=name:tag`.
- `make deploy` means **local Docker Compose deployment only**. It does not publish an image or deploy to a remote host or Kubernetes.
- Kubernetes configuration remains deferred. Follow the README production notes for configuration, secrets, and separate migration execution; do not initiate a production deployment without authorization.

### Verification and status reporting

- `make status` reports Compose services, not a natively running Django process. After local Compose deployment, expect healthy `api`, `db`, and `seaweedfs` services and the one-shot `migrate` service to show exit code `0`; a successfully exited migration service is normal.
- Check `/healthz/` for process liveness and `/readyz/` for database readiness on the relevant application port (8000 for Docker, 8002 for native). For example: `curl --fail http://localhost:8000/readyz/`.
- Run `make test` for container tests or `make local-test` for native tests. Record the actual command and result on the relevant board card; do not report earlier results as a new test run.
- Read `KANBAN.md` for current project status, outstanding acceptance, and next authorized work. Keep status there rather than duplicating a changing snapshot here. **Done** means implementation is complete; **Success** requires recorded verification/acceptance under the board rules below.
- Preserve development data. Never delete the PostgreSQL or SeaweedFS volume or use `docker compose down --volumes` without explicit user authorization.

## Account implementation notes

- Customer passwords have a four-character minimum (user decision 2026-09-16), configured in `ACCOUNT_PASSWORD_VALIDATORS`. Other validators remain enabled. Django staff/admin continue using `AUTH_PASSWORD_VALIDATORS` with the existing eight-character minimum. Do not weaken the admin policy or reset existing credentials when changing the customer UI.
- Phone/WhatsApp validation is deliberately permissive (user decision 2026-09-16): blank allowed, otherwise at least two decimal digits; no country-code, leading-plus or real-number validation. Preserve formatting after outer-whitespace trimming, maximum 64 characters. Phone stays optional at registration and required before renting. Contact verification is human; do not introduce SMS, E.164 normalization or stronger checks without authorization.
- Clarified web UX: country-code dropdown (Ethiopia +251 default) plus free-form phone input. Combine into the existing single string field only when phone is supplied. Check the phone input's two-digit minimum before adding the country code so a prefix alone cannot satisfy it. Keep leading zeros/formatting. Dropdown metadata is selection data, not phone verification; WhatsApp remains optional, prefilled with the combined value and hidden for +251.
- Account API details and manual tests are in README.md under “Account API — MVP-002”. Development emails are private files in `backend/.local-emails/`, never real outbound email; never commit, log, or bake them into images.
- Customer accounts extend Django's existing user table through `accounts.Account`. Preserve existing users and migrations; do not swap the user model or reset the database to simplify changes.
- Customer sessions intentionally have no server-side inactivity/age expiry. Cookies are persistent and renewed, subject to device/browser retention. New email codes/links expire after thirty minutes. Explicit logout, self-deactivation, and admin suspension revoke access; restoration must not revive old credentials.
- Use the account lifecycle service with an account row lock for state transitions. Do not use bulk updates or generic profile serializers to change lifecycle/verification/permissions. Browser logins and unsafe cookie requests require CSRF; mobile tokens must not be stored in browser localStorage.
- Code and link redemption share a single-use challenge. Test their concurrency against PostgreSQL; close all worker-thread connections before temporary test-database teardown.
- The web `/sign-in/email` confirmation screen reads proof from the fragment, removes it from browser history, and requires an explicit click to redeem. No password/token/link proof in localStorage/sessionStorage. Browser writes fetch fresh CSRF, including after login rotation; never automatically retry single-use redemption.
- Code redemption may omit `purpose`; the backend resolves it only after proof validation. An explicitly supplied purpose must still match. Reactivation always needs explicit confirmation. Do not disclose account purpose/existence before proof.
- Pictures, public owner-profile UI, profile editing UI, and actual booking eligibility enforcement remain later-card integrations. Private owner vehicle management is MVP-013C.

## Vehicle implementation notes

- MVP-003 endpoints and manual checks are documented in README.md under “Vehicle listings API — MVP-003”. Customer/API choice identifiers remain English; only future main/search-page labels are scoped for English/Amharic localization, with digits 0–9. Do not add translation infrastructure or frontend screens to vehicle work.
- Use `vehicles.services` for owner edits and admin lifecycle/price changes. Lock the owner account before the listing; preserve revision checks, audit events, and customer cookie/CSRF authentication. No generic serializer/admin bulk state updates or ownership reassignment.
- Owner edits to approved listings return the entire listing to pending review; public access must consistently use `VehicleListing.objects.public()`. Preserve the independent pause flag across admin review. Suspended listings restore to pending, not directly to approved.
- Django Admin presents **Available for rental: Yes/No** instead of the internal `is_paused` field. Its indicator/filter reflect the public queryset. Yes explicitly removes the pause only for approved, fully priced listings with active verified owners (approval and Yes can be saved together); No pauses/hides. Availability changes require `manage_listings` and use the locked, revision-checked, audited lifecycle service. Approval without an explicit availability choice preserves the pause. This is publication availability, not date-specific booking availability.
- ETB only. Offered driver options need positive prices before approval, but blank draft/submission prices are allowed. Recommendations use the 10-year-inclusive newer band and admin-configured category/condition rates; no invented production rates or automatic price replacement.
- Vehicle photo uploads/storage/deletion are implemented under MVP-004, with the cross-listing admin queue under MVP-016; see `docs/vehicle-photos.md`. Keep booking/date availability, driver-hour details and payments on their later cards. Never delete existing accounts/listings or reset the development database to simplify migrations.

### My cars web integration

- Routes: `/my-cars`, `/my-cars/new`, `/my-cars/[id]`, `/my-cars/[id]/edit`. Reuse semantic theme tokens and the owner workspace layout; no marketing hero before the primary task.
- City is a dropdown offering only Addis Ababa for now (`cityOptions` in `frontend/apps/web/lib/vehicle-form.ts`); extend that list for future web choices. Neighborhood remains free text. Do not silently rewrite existing saved city values; a legacy unsupported city requires an explicit selection before saving through the form. This UI change does not restrict or migrate existing backend/API city strings.
- Share generated vehicle types and injected-transport operations from `@carsharing/api-client/vehicles`. No client-side pricing algorithm or independent lifecycle state machine. Choice labels and price recommendations come from the existing backend.
- The Next rewrite covers `/api/v1/vehicles/...` as well as accounts. POST/PATCH use fresh account CSRF and existing HttpOnly cookies; never expose native bearer tokens or follow absolute pagination links to the backend host.
- Save a draft before the separate submit-for-review action. Preserve nullable ETB prices, explicit suggestion adoption, independent paused state and admin notes. Clear prices for unselected driver options. Approved edits require a visible reapproval warning/acknowledgment.
- Keep the loaded revision for editor saves; show conflicts without overwriting unsaved inputs. Refresh only on explicit conflict recovery. Ambiguous save responses must not cause automatic retries/duplicate creates. Editor account checks must not replace unsaved inputs on window focus.
- Private data is fetched with `no-store`, not embedded in SSR or persisted in browser storage. Sign-out/revocation or account changes clear private editor access. MVP-004 adds actual cover photos and upload/gallery controls on the owner detail page; never add fake photos/rates.

### Vehicle photos

- Follow `docs/vehicle-photos.md` for the ten-step manual checklist, API, settings and operations. Five photos maximum; 10,000,000 bytes per original. Decode JPEG/PNG/WebP/HEIC/HEIF and normalize to metadata-free JPEG, max 2400-pixel long edge, without upscaling. Smaller photos are accepted with quality guidance; do not add a mandatory resolution minimum without confirmation.
- Use `vehicles.photo_services` for revision-checked owner/admin mutations, preserving account-before-listing locks and audit events. Approved cars require the configured minimum (default one) for public visibility; owners cannot delete below it. Admin may delete any photo, hiding insufficient-photo cars while preserving approval/pause. Photo changes do not force listing reapproval.
- Photos start unreviewed and display subject to listing visibility; explicit individual admin review records reviewer/time. Keep uploader/reviewer identities admin-only. Viewing an image does not automatically mark it reviewed. MVP-016 adds `/admin/vehicles/vehiclephoto/`, defaulting to unreviewed with reviewed/all filters, search and pagination. Queue actions delegate to the existing listing photo confirmation/service and return to the default queue. Do not enable generic model saves, deletes or bulk actions that bypass listing locks, revisions, minimum-photo rules, audit events or storage cleanup. Queue browsing uses listing view/change permission; review/delete requires change-listing plus manage-listings.
- Use private S3-compatible storage, never the application filesystem for retained images. Local uses SeaweedFS; production requires `PHOTO_S3_*` settings. Backend image reads recheck visibility/ownership and use `no-store`; do not expose bucket keys or bypass access through public storage URLs.
- Preserve durable `PhotoObject` upload/deletion intents. `make photo-cleanup` retries failed deletion and cleans unattached uploads older than one hour; production needs a periodic `cleanup_vehicle_photos` job. Never sweep arbitrary bucket keys. `make web-vehicle-test` now performs real multipart upload/read/delete through Next and SeaweedFS and cleans only its unique fixtures and objects.

## Availability foundation — MVP-005

- Owner route: `/my-cars/[id]/availability`; GET/PUT `/api/v1/vehicles/mine/<uuid>/availability/` and POST `availability/check/`. The full PUT snapshot requires the loaded listing revision. Reuse `vehicles.availability`, generated contracts and existing cookie/CSRF transport; do not duplicate scheduling rules in web/mobile.
- All times use `Africa/Addis_Ababa`. Every day is the implicit default; weekends run Friday 18:00 to Monday 00:00; selected weekdays and whole-date blocks cover the full rental interval. Rental days are whole 24-hour increments. Preserve return-hour restrictions and unusual-time warnings documented in `docs/vehicle-availability.md`.
- Global `AvailabilityPolicy` starts at 12 preparation hours and is admin-only, revision protected. Future bookings must snapshot gap hours, not look up current policy when interpreting existing reservations. Gaps may extend outside the owner calendar.
- Owner schedule writes lock account then listing, preserve approval/pause state, reject suspended listings and audit revisions. `get_commitments()` remains a deferred adapter: API results honestly report `reservation_checks_integrated: false`. Actual reservation/return tables and atomic booking enforcement belong to MVP-007/MVP-010; do not claim live overlap protection until integrated.
- Manual acceptance is in `docs/vehicle-availability.md`. The real `web-vehicle-test` includes availability persistence, blocked-date preview, stale revisions, CSRF and owner isolation using only disposable fixtures.

## Persistent work tracking

`KANBAN.md` is the authoritative shared project state for all human contributors and AI agents.

Before beginning implementation:

1. Read `KANBAN.md`.
2. Select only a card in **Ready**, unless the user explicitly assigns another card.
3. Move the card to **Doing** and record your owner name, start date, progress, and an initial progress-log entry.
4. Work only within that card's scope. Do not begin another card without explicit authorization.

While working:

- Update the card directly with meaningful progress, decisions, blockers, deviations, and handoff notes.
- Keep the percentage credible; it is a concise estimate, not a substitute for notes.
- Coordinate through the board when another agent contributes.
- Never mark your own work **Success** merely because implementation is finished.

On completion:

1. Check each acceptance criterion that is actually satisfied.
2. Record commands, test results, or other concrete verification evidence.
3. Move the card to **Done** when implementation is complete.
4. Move it to **Success** only after acceptance criteria are verified. Record who performed verification and when.
5. If verification fails, return the card to **Doing** with the failure and next action documented.

Do not create application code, install frameworks, or initialize infrastructure unless the relevant card is in **Doing** and the user has authorized implementation.
