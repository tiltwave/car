# Car Sharing

API-first car-sharing marketplace. Django/PostgreSQL, shared web/mobile APIs, customer accounts, vehicle listings/photos, availability, search and reservation workflows. The web client uses Next.js with Apple Inspired and Teal Classic themes. No online payment collection.

## Reservations and pricing — MVP-007 / MVP-008

Search → car details → **Make reservation** → review dates, driver option and total → send for admin approval. Phone is recommended but optional; verified email is required. Requests and owner bookings appear under [My reservations](http://127.0.0.1:3000/reservations). Admin has approval, pickup, return and unseen-cancellation queues, configurable reasons and email settings. Start with the [six-step combined MVP-007/008 manual test](docs/reservations.md#short-combined-manual-test--mvp-007-and-mvp-008); the full checklist and operations guide follow it. Local email uses private files, not real inboxes; no production deployment has been performed.

MVP-008 keeps prices in ETB with **no payment collection**. Admin can correct the total at any stage, retaining the original agreed total and change history without another acceptance workflow. Whole-day extensions use current total/current days; late returns never add an automatic fee. Essential reservation emails have no customer opt-out; global master/per-type switches live in Django Admin → Reservation settings, enabled by default with warnings against disabling. These controls do not affect account verification/sign-in emails.

## Search and vehicle discovery — MVP-006

Public **car details and owner profiles (MVP-006C)** are linked from search photos, titles and View details. Rental dates are read-only; backend-calculated totals and availability use the same rules as search. Make reservation now connects to MVP-007. See the [9-step car-details regression test](docs/car-details.md).

Open [Search](http://127.0.0.1:3000/) or [Results](http://127.0.0.1:3000/search) without signing in. Search uses neighborhood, pickup date/time and return date, with total-rental-cost filters and admin-managed ranking. Start the backend with `make deploy` and Next.js with `make web-run`. See [admin setup and the 11-step manual test](docs/vehicle-search.md). Configure real neighborhoods/defaults in Django Admin; none are invented. Owner Add/Edit uses the same active neighborhood list; stable-reference migration remains under MVP-006A. Actual reservation commitments are integrated under MVP-007.

## Vehicle availability — MVP-005

Open [My cars](http://127.0.0.1:3000/my-cars) → your car's **Manage ▾ → Availability** to choose Every day, Weekends only or Selected weekdays, block dates and preview a rental in Ethiopia time. Admin controls the global preparation gap (initially 12 hours). See [the availability guide](docs/vehicle-availability.md). MVP-007 integrates real reservation holds and return blocks; previews remain advisory, with final checks repeated atomically on request/approval/extension.

## Manage menu — MVP-013D

Each My cars card and car detail page has a **Manage ▾** menu for Car details, Edit car, Photos, Availability and the applicable listing actions. The detail page's right-hand card is **Listing information**, without action buttons. All customer pages use one [shared header](docs/site-navigation.md): signed out shows Sign in; signed in shows My reservations and My account. The My account arrow contains My cars/Add a car (not top-level owner links). See the [10-step menu checklist](docs/manage-car-menu.md). In older checklists, “Manage car” means **Manage → Car details**, and Pause/Resume/Submit/Refresh are inside **Manage**. Photo upload/cover/delete controls remain in the photo section.

## Vehicle photos — MVP-004

**MVP-016 admin review queue:** Open **http://localhost:8000/admin/vehicles/vehiclephoto/** to browse all unreviewed photos across cars, mark individual photos reviewed, or delete inappropriate ones. It defaults to unreviewed photos; filters also show reviewed/all photos. See the [combined manual checklist](docs/vehicle-photos.md#admin-photo-queue--mvp-016) to test this together with MVP-004.

Open **http://127.0.0.1:3000/my-cars** → **Manage car** → **Car photos**. Save a draft car first. Upload/preview photos, choose a cover and delete photos, with five illustrated photo suggestions. Each car allows five photos of up to 10 MB each; at least one is required for approval/publication. Owners cannot delete the last required photo of an approved car. Admins can review/delete photos and see uploader information on the listing's admin page.

See [Vehicle photos: manual tests, API and operations](docs/vehicle-photos.md) for the complete **10-step manual checklist**, supported formats, quality settings, SeaweedFS/R2 configuration and cleanup instructions. Start locally with `make deploy`, then `make web-run` in another terminal. Existing approved cars without photos are hidden until enough photos are added; their records and approval status are preserved.

## My cars web UI — MVP-013C

Open **http://127.0.0.1:3000/my-cars** after signing in. Your private account screen also has a **My cars** button. Use the same hostname for signing in and managing cars; no API token copying is needed.

If the local servers are stopped, run these from the repository root (Docker Desktop and Node.js 24 required):

```bash
make deploy
```

In another terminal, keep the web server running:

```bash
make web-run
```

Use `make web-setup` only for a first installation or changed dependencies, with the web server stopped. Existing database/storage volumes are preserved.

| Screen | Path |
| --- | --- |
| Your own cars, including drafts and review status | `/my-cars` |
| Add a car in four short steps | `/my-cars/new` |
| Details, review notes, submit/pause/resume | `/my-cars/<listing-id>` — use **Manage car** |
| Edit a car | `/my-cars/<listing-id>/edit` — use **Edit car** |

The form saves a draft first; **Submit for review** is a separate action on the detail screen. Prices are ETB per day. Offer without a driver, with a driver, or both. Blank prices mean **Admin to set price**, not free. Suggestions come only from existing admin-configured rates and apply only when you click **Use … suggestion**. No rates are invented or seeded. Unselected driver options are saved with no price.

Review status and **Paused** are separate: for example, **Approved + Paused** still means hidden. Editing an approved listing hides the entire listing until admin reapproves it; the review step requires acknowledgment. Reapproval alone does not remove an existing pause. Only approved cars with enough photos can be resumed. Suspended cars cannot be edited until admin restores them. Photo controls are documented above under MVP-004.

### Manual My cars test

Use test listings, not any real listing you want to keep publicly available. Admin tests use **http://localhost:8000/admin/** (a separate staff login). If needed, run `make admin` once to create an administrator.

1. Sign in, open **My cars** from `/account`, and check your list. A new account should see **Share your first car**. Existing accounts should see only their own cars. No owner/renter selection or phone requirement is added for listing a car.
2. Select **Add a car** from the arrow beside **My account** in the main navigation, or **Add your first car** in the empty state if you have no cars. Owners with existing cars no longer see a page-level Add button. Try **Continue** with empty fields; required fields should be identified. Fill a test car (for example Toyota / Corolla / 2020 / Sedan / Excellent / 5 / Automatic / Petrol). Continue to **Location**: City offers only **Addis Ababa**, selected by default for new cars. Neighborhood is a required dropdown using the active admin-managed list, without a guessed initial selection. Select a neighborhood, save, then reopen **Edit car** and confirm it remains selected. A saved neighborhood no longer in the active list is shown as **current saved location**, so editing another field does not erase it; only active names are offered as replacements. **Back** should preserve inputs. Existing saved cities are not changed automatically: an older listing outside the available choices asks you to select Addis Ababa explicitly or cancel without saving.
3. In **Rental options**, try unchecking both options; continuing should fail. Choose both, leave one price blank, and enter a positive price for the other. Zero/negative prices should fail. Select **Check suggested prices**. If no matching rates exist, expect **No suggested price configured yet**; that does not prevent saving. If a rate exists, it must not replace your price until you explicitly use the suggestion. Changing category/year/condition/options clears stale suggestions.
4. Review, select **Save draft**, and confirm the detail page shows **Draft**, your values and **Admin to set price** for the blank option. Reload and check persistence. Select **Submit for review** once; expect **Pending review**, not Approved. Resume must not be offered yet. This car is not public during review.
5. In Django Admin → **Vehicle listings**, open only your test car. Select the review action **Reject**, keep **Available for rental: No**, supply a reason and save. Back in My cars, select **Refresh status**; expect **Rejected** and the admin note. Edit the details, save, then **Submit for review** again. Expect **Pending review**.
6. In My cars → Manage car → Car photos, upload at least one photo before approval (MVP-004 requirement). Then reload the admin form, fill positive daily prices for every offered driver option, select **Approve** and **Available for rental: Yes**, and save. Refresh My cars; expect **Approved** and the admin-set prices. **Pause listing** should add **Paused** while retaining **Approved**; **Resume listing** removes the pause. Do not approve an already approved car again—only pending cars can be approved.
7. Pause the approved test car, then **Edit car**. Change its neighborhood or price; on **Review**, acknowledge reapproval and save. Expect **Pending review + Paused**. Reapprove in admin with **Available for rental: No**, refresh, and confirm **Approved + Paused** remains until **Resume listing** is selected. Also try a driver-only edit: remove the without-driver option and confirm its price disappears after saving.
8. Check stale edits: open the same car’s **Edit car** page in two tabs before saving either. Save a change in the first tab, then a different change in the second. The second must show a conflict, keep your entered values, and not overwrite the first. **Load latest version** asks before replacing unsaved inputs. Reload after accepting and verify the first change remains.
9. In admin, suspend the test car with a reason and **Available for rental: No**. Refresh its page: expect **Suspended**, the note, and no **Edit car** or **Resume listing** action. Directly visiting its edit URL must explain that admin restoration is needed. Restoring in admin (keep availability **No**) returns it to **Pending review**, not directly to Approved.
10. Sign out via **My account**, then revisit My cars and a saved detail/edit URL: expect sign-in guidance, not private car details. Sign in with a second test account and try the first account’s car URL: it must be unavailable and absent from that account’s list. Contact information must not appear on the car pages. If you already have over 20 test cars, check **Next/Previous** (automated integration checks cover this without needing 21 manual entries).
11. Try Apple Inspired and Teal Classic, a phone-width window, 200% zoom, Tab/Shift+Tab, Enter to continue/submit, checkbox Space, and error focus. Confirm the task/form appears before supporting text on a narrow screen, controls do not clip, and both themes remain readable. Return to Apple Inspired if preferred. **Cancel** should warn about unsaved changes; a tab reload/close uses the browser’s unsaved-change warning. Other route navigation can discard inputs as explained on the page.

No form draft is kept in browser storage. If a save is interrupted, check My cars before creating another draft: the server may already have saved it. The UI never retries writes automatically. A revision conflict must be resolved by explicitly loading the latest saved version, not silently overwriting it. Server-side ownership, validation and lifecycle rules remain authoritative even if a displayed button is stale.

### My cars automated checks

```bash
make web-check
make web-build
make web-vehicle-test
```

`web-vehicle-test` requires Next on 3000, the API, local PostgreSQL and native Python setup. It makes real HTTP requests through the Next proxy using cookie/CSRF authentication. It creates unique temporary customer/admin fixtures and cars, exercises ownership, blank prices, suggestions, rejection/approval, pause/resume, reapproval, suspension, revision conflicts, pagination and logout. It removes only those exact fixtures and their audit events; existing users, listings, rates, mail and volumes are preserved. No real emails are sent. This is API integration testing, not browser clicking or visual acceptance.

The shared generated contracts and vehicle operations live in `frontend/packages/api-client/src/vehicles.ts`; browser-only cookie/CSRF transport stays in the web app. Both POST and PATCH obtain fresh CSRF from the account endpoint. List/detail data is loaded privately with `no-store`, not embedded in SSR or browser storage. Editor focus checks the signed-in account without replacing unsaved form values; saves use the original listing revision to catch concurrent changes.

## Registration and sign-in UI — MVP-013B

Run the backend and web client from the repository root (Docker Desktop and Node.js 24 required):

```bash
make deploy
make web-setup
make web-run
```

Stop an already-running web server before `make web-setup`. `make deploy` starts the local backend/storage stack, not the web server. Existing database and object-storage volumes are preserved.

| Page | Local URL |
| --- | --- |
| Create an account | http://127.0.0.1:3000/register |
| Sign in with password | http://127.0.0.1:3000/sign-in |
| Request an email / confirm an emailed link | http://127.0.0.1:3000/sign-in/email |
| Enter the emailed code | `/verify-email` — opened automatically with the request ID |
| Private account summary | http://127.0.0.1:3000/account |
| Optional password setup | http://127.0.0.1:3000/account/password |
| Switch the theme | http://127.0.0.1:3000/design/themes |

`/` serves public search. Apple Inspired is the default; Teal Classic applies to account screens too. These are real API-connected forms with no renter/owner selection. Under MVP-007, phone is optional at registration and reservation, but recommended for handover arrangements. Select a country code (Ethiopia +251 default), then enter the phone freely. At least two digits are needed if supplied; no real-number verification. Code and phone combine into one string, preserving formatting/leading zeros, trimmed outside, maximum 64 characters. Blank phone saves no country code. Outside +251, optional WhatsApp defaults to the combined number and can be changed or cleared. Contact verification is human.

### Manual browser test

Customer passwords have a **four-character minimum**. Common passwords, all-numeric passwords and passwords too similar to personal details are still rejected. Django administrator passwords retain their existing eight-character minimum. For a focused check, use an account without a password: confirm three characters fail, then set a non-common four-character password and sign in with it. Existing passwords and sessions are unchanged.

1. Open `/register`. Enter your name and a **new test email**, leave phone blank, and continue. You should reach the six-digit-code screen; an unverified account already exists at this point.
2. Development emails are **saved locally, not delivered**. On your Mac, run `open backend/.local-emails` from the repository root and open the newest `.log` file in a text editor. Find the six-digit code in the plain-text section. Keep emails and credentials private. Raw files may show MIME/quoted-printable formatting; **the six-digit code needs no decoding**.
3. Enter that code on the web screen—no challenge ID or API token copying. Expect the optional **Add a password** screen. First try mismatched or weak passwords to check feedback, then save a strong password, or select **Skip for now**. The account page shows your name, verified email, and a reminder that phone is recommended but optional for renting under MVP-007.
4. Reload `/account`: you should stay signed in. Select **Sign out on this device**. Visiting `/account` should now ask you to sign in. Test a wrong password, then the correct password. If you skipped password setup, use email sign-in instead.
5. On `/sign-in`, choose **Sign in with email**. Enter the existing account email, open the new local email, and enter its code. The response is intentionally generic for unknown/suspended addresses too; receiving the screen alone does not prove an email was sent.
6. Test a **fresh emailed link** separately: request another email, decode its quoted-printable link if reading the raw file, then open it. It must show **Confirm and sign in** and must **not** redeem automatically. Click to sign in. The code and link are alternatives: using one makes the other invalid. They expire after 30 minutes. Reopen the original link or request a new email if you refresh after its fragment has been cleared.
7. Optional phone check with another fresh address: expand **Add a phone number** and select a country code. Blank phone remains allowed and must not save the country code alone. `1` or text without digits should fail, even with +251 selected; `12`, `0912345678` or a spaced number should pass. Selecting +251 and entering `912345678` saves `+251912345678`. Selecting another country shows optional WhatsApp prefilled with the combined number; edit or clear it. There is no automated phone-verification step.
8. If testing a previously self-deactivated account, request an email and submit valid proof. Expect an explicit reactivation checkbox; do not reactivate until selected. Admin-suspended accounts must not sign in. Deactivation controls themselves are not part of this UI slice.
9. Try both themes, a narrow phone-sized window, 200% zoom, Tab navigation, Enter submission, show/hide password, and error focus. On wide screens the form/account card should be on the left and the hero message on the right; on narrow screens the card must appear first, above the hero. This order is shared by registration, sign-in, account and their confirmation/password screens. Return to Apple Inspired afterwards if preferred. Confirm contact details appear only on your private account screen.

If a request is interrupted after submitting a code, first visit `/account` to see whether sign-in completed. Otherwise request a new email; single-use submissions are not automatically retried. Repeated requests are rate-limited (including five sends per address per hour). Leave time between repeated manual test runs.

### Integration, configuration, and automated checks

- Browser requests go to same-origin `/api/v1/accounts/...` via a Next rewrite to Django. The web adapter fetches fresh CSRF before every write; Django issues the existing HttpOnly persistent cookie. No bearer token, password, or link proof is saved to localStorage/sessionStorage. Account responses use `no-store`; private data is loaded only through the authenticated API. The account screen checks again on reload/window focus, not an automatic logout timer.
- Local Compose and native defaults use `ACCOUNT_EMAIL_LINK_URL=http://127.0.0.1:3000/sign-in/email` and explicit trusted origins for localhost/127.0.0.1 port 3000. Use one hostname consistently—cookies are hostname-specific. Previously issued emails retain their old callback URL; request a fresh email.
- For native Django on 8002, run `BACKEND_ORIGIN=http://127.0.0.1:8002 make web-run`. Alternatively copy `frontend/apps/web/.env.example` to `.env.local` in that **same directory** and set the server-only origin. Restart Next after changes. Do not expose it with a `NEXT_PUBLIC_` prefix. The build records rewrite destinations; rebuild for a different production backend.
- For a different web port/host, change `DJANGO_CSRF_TRUSTED_ORIGINS` and `ACCOUNT_EMAIL_LINK_URL` in the root `.env`, restart the API with `make deploy`, and start the web client with `WEB_PORT=...`. Do not disable CSRF or use wildcard origins. Production requires explicit HTTPS callback/trusted origins, secure cookies, real email delivery and a private trusted ingress. The current backend's direct-IP rate limit aggregates requests through a proxy; production ingress/client-IP handling remains a deployment concern, not a reason to trust arbitrary forwarding headers.
- Shared operations and generated OpenAPI types: `frontend/packages/api-client`. Run `make web-api-generate` after API changes with Docker API running; commit the schema/types/lockfile together. The generator has its own compatible TypeScript 5 dependency; the web app remains on TypeScript 7. Mobile will supply its own secure transport instead of reusing browser-cookie code.
- Redemption `purpose` is now optional for code entry. Django determines it only after valid proof; supplied values still must match. Account existence/purpose are not exposed in the email-request response. Existing mobile/manual calls remain compatible.

```bash
make web-check
make web-build
make test
# With Next on 3000 and the API running:
make web-auth-test
cd frontend
npm run test:http
```

`web-auth-test` uses native Python and the same local PostgreSQL/mailbox as the running API. It creates a unique temporary test account, verifies the real Next→Django cookie/CSRF/code/link/password/logout flow, and removes only that fixture and its emails. It never prints secrets. It does not replace browser interaction/visual testing. Other users' data and the shared IP rate-limit bucket are preserved. A production-build HTTP preview can be checked with `make web-start WEB_PORT=3001` and `npm run test:http -- http://127.0.0.1:3001/`; authentication on that port also needs its trusted-origin configuration.

## Web theme preview — MVP-013A

The first frontend slice is a **theme/component example**, built with Next.js, React, TypeScript, and Tailwind CSS. It is not a live sign-in or registration page. No example form data is saved or sent to the backend.

With Node.js **24** and npm available, run from the repository root:

```bash
make web-setup
make web-run
```

Open [the theme preview](http://127.0.0.1:3000/design/themes). The stable preview path is `/design/themes`; `/` now redirects to `/sign-in`. Select **Apple Inspired** or **Teal Classic** to see the same controls, cards, typography, and feedback change together. Apple Inspired is the default. Your choice is remembered on this browser/hostname; use the same `127.0.0.1` or `localhost` host consistently when testing. Clearing browser cookies returns to the default.

The theme preview itself requires no Docker, database, S3 credentials, or backend connection. Connected account screens do require Django/PostgreSQL. Press Ctrl+C to stop the web server. `make deploy` remains backend/SeaweedFS-only and does **not** start this frontend. A frontend container remains later work.

If you use nvm, run `cd frontend`, `nvm install`, `nvm use`, then return to the repository root. `frontend/.nvmrc` selects Node 24. Do not use an older system Node/npm; `node --version` and `npm --version` show the active commands. `make web-setup` installs the exact lockfile; stop the web server before running setup again.

| Command | Purpose |
| --- | --- |
| `make web-setup` | Install locked frontend dependencies |
| `make web-run` | Start the local development preview, port 3000 |
| `make web-check` | TypeScript checks and theme/token/contrast tests |
| `make web-build` | Build the web client locally; no deployment |
| `make web-start WEB_PORT=3001` | Serve the production build for a local smoke test |

### Theme design example

| Theme | Primary | Surfaces / text | Buttons / accents |
| --- | --- | --- | --- |
| **Apple Inspired** (default) | `#0071E3` | White, `#F5F5F7` gray bands, `#FAFAFC` cards, `#1D1D1F` text | Pill buttons, charcoal highlights |
| **Teal Classic** | `#0F766E` | Off-white `#F8FAFC`, white cards, dark slate `#0F172A` | Rounded buttons, amber `#F59E0B` highlights |

The shared source of truth is `frontend/packages/design/src/themes.ts`. It contains semantic colors and numeric corner radii, not React or browser code, so the future Expo app can reuse the values. The web adapter converts them into CSS variables; Tailwind utilities and reusable `Button`, `Card`, and `TextField` components consume those variables. The native app will still need its own components and theme-preference storage.

To switch the default for new visitors, change **only** `defaultThemeId` in that file to `"teal-classic"` or `"apple-inspired"`. Existing saved preferences deliberately win. To change a color, edit its semantic token in the same file, not every button. Run `make web-check` after palette edits. Every theme must expose the same tokens.

The browser stores only the theme ID in `carsharing-ui-theme` (one-year preference cookie, SameSite=Lax, Secure on HTTPS). Server rendering reads the validated preference before rendering, avoiding an initial wrong-color flash. Unknown values fall back to Apple Inspired. No auth token or account data uses this cookie, and it is not synced between devices. If browser cookies are disabled, the current-page selection works but cannot persist.

Accessibility details: explicit form labels, native radio/checkbox keyboard behavior, visible focus rings, minimum 44px button targets, responsive layouts, reduced-motion support, and tested text contrast. The brighter reference hover `#0077ED` gives only about 4.32:1 with white text, so Apple Inspired uses the supplied `#006EDB` variant (about 4.94:1) instead. Both themes retain the selected primary colors. This is palette/component verification, not a claim of a full accessibility audit.

### Manual theme acceptance

1. Open the preview in a fresh/private window: Apple Inspired should be selected, with blue pill buttons.
2. Select Teal Classic: confirm colors, card corners, buttons, and the cover-photo badge change together. Reload: Teal Classic should remain selected. Switch back and reload again.
3. Tab through controls. Use arrow keys within the theme radio group; confirm the selection and focus ring remain clear. Try the example error checkbox, feedback button, and reset button. The disabled action should not activate.
4. Try a narrow phone-sized browser window and 200% zoom: labels and controls should remain usable without horizontal scrolling. No real account should be created and no data should reach Django.
5. Run `make web-check` and `make web-build`. Report any visual or interaction issues before the card is accepted as Success.

For a non-browser HTTP smoke test, keep the preview running and execute `cd frontend && npm run test:http`. To test the production smoke server instead, use `npm run test:http -- http://127.0.0.1:3001/`. This checks the temporary root redirect, `/design/themes`, server-rendered default/saved/invalid preferences, matching initial radio selection, and compiled CSS delivery; it does not replace the manual responsive/keyboard checks above.

This follows the official [Next.js installation](https://nextjs.org/docs/app/getting-started/installation), [Tailwind PostCSS setup](https://tailwindcss.com/docs/installation/using-postcss), and [server cookie-reading](https://nextjs.org/docs/app/api-reference/functions/cookies) guidance. The Apple Inspired name describes visual inspiration; the product is Car Sharing, not an Apple product.

## Prerequisites

- Docker Desktop for Mac, Windows, or Linux
- Docker Compose (included with Docker Desktop)
- Make for the command shortcuts below (on macOS, available with Xcode Command Line Tools)

For the fully containerized workflow, Python, PostgreSQL, Django, and `uv` do not need to be installed on the host.

## Run Django directly on your Mac

This alternative runs Python and Django natively, using the same PostgreSQL database and persistent volume as the Docker workflow. Docker Desktop must be running for PostgreSQL, but the Django container does not need to run.

Install `uv` once if it is not already on your PATH:

```bash
make local-install-uv
```

This downloads the pinned official uv installer and installs uv into the ignored `.tools/` directory without changing your shell configuration. You can instead use an existing uv installation on your PATH. See the [official uv installation documentation](https://docs.astral.sh/uv/getting-started/installation/).

Start the native application:

```bash
make local-run
```

This command downloads Python 3.13 if needed, installs the locked dependencies into `backend/.venv`, starts only PostgreSQL through Compose, applies migrations using native Python, and runs Django with automatic reload. Initial setup requires internet access. The system Python is not replaced.

- Native API: http://localhost:8002/api/v1/
- Native API documentation: http://localhost:8002/api/v1/docs/
- Native Admin: http://localhost:8002/admin/

Native Django uses port 8002 so it can coexist with the Docker API on 8000 and the production smoke test on 8001. Override it with `make local-run LOCAL_PORT=8010`.

Press **Ctrl+C** to stop native Django. PostgreSQL remains running; `make stop` stops the project's Docker services when you are finished. `make down` preserves the database volume. If you previously started the container API, stop it separately with `docker compose stop api` when it is no longer needed.

| Command | Purpose |
| --- | --- |
| `make local-setup` | Create/sync the native virtual environment only |
| `make local-db` | Start PostgreSQL only |
| `make local-run` | Set up dependencies and database, migrate, and run native Django |
| `make local-migrate` | Set up prerequisites and apply migrations natively |
| `make local-test` | Set up prerequisites and run Django tests natively |
| `make local-admin` | Set up prerequisites and create an administrator interactively |

Native commands load `.env.example`, then your optional root `.env` using uv's dotenv support; existing environment variables take precedence. They explicitly set development mode and connect to `127.0.0.1:5433`, while container applications continue to use `db:5432`. Database credentials are shared with Compose. For a different host database port, use `make local-run LOCAL_DB_PORT=5543` and pass the same override to subsequent local commands. Changing that mapping recreates the database container but preserves its volume. Both modes use the same development data; migrations and edits affect both. Do not run their test suites simultaneously, since both use the same test database name.

For IDE debugging, select `backend/.venv/bin/python` as the interpreter. Use the `backend` working directory, `carsharing.settings`, development mode, and the PostgreSQL connection settings described above.

## Start development

From the project directory, build the images, initialize PostgreSQL, apply migrations, and start Django in the background:

```bash
make deploy
```

`make deploy`, `make up`, and `make run` perform the same **local Docker Compose deployment**. They rebuild changed images, start the API and its PostgreSQL, migration, and SeaweedFS dependencies, and wait for service health before reporting success. Expect healthy `api`, `db`, and `seaweedfs`; the one-shot `migrate` container exits with code 0. A failed build, migration, or health check causes the command to fail. Allow a longer startup window with `make deploy WAIT_TIMEOUT=180`.

These commands use your active Docker context, which should be Docker Desktop (`desktop-linux`) for local development. They do not publish an image or deploy to Kubernetes. The existing production profile is optional and is not started by `make deploy`.

Run `make` or `make help` to see the available commands:

| Command | Purpose |
| --- | --- |
| `make build` | Build Compose development and migration images only |
| `make deploy` | Build and start the local Compose application |
| `make build-production` | Build `carsharing-backend:local` from the production Docker target |
| `make status` | Show running and stopped project services |
| `make logs` | Follow API logs; Ctrl+C exits the log viewer |
| `make stop` | Stop services while keeping containers and data |
| `make down` | Remove containers and network while keeping database and object-storage data |
| `make storage-test` | Test authenticated local S3 upload/read/delete and anonymous rejection |
| `make storage-logs` | Follow SeaweedFS logs |
| `make local-storage` | Start only SeaweedFS, for use with native Django development |
| `make migrate` | Apply migrations in the running development API |
| `make test` | Run Django tests in the running development API |
| `make admin` | Create an administrator interactively |

Run `make deploy` before `make migrate`, `make test`, or `make admin`. Override the standalone production image tag with `make build-production IMAGE=carsharing-backend:review`.

Without Make, the equivalent startup command is:

```bash
docker compose up --build --detach --wait --wait-timeout 120 api
```

The development services are then available at:

- API root: http://localhost:8000/api/v1/
- OpenAPI schema: http://localhost:8000/api/v1/schema/
- Swagger UI: http://localhost:8000/api/v1/docs/
- ReDoc: http://localhost:8000/api/v1/redoc/
- Django Admin: http://localhost:8000/admin/
- Liveness: http://localhost:8000/healthz/
- Readiness: http://localhost:8000/readyz/

Stop and remove the services while preserving database data:

```bash
make down
```

PostgreSQL and SeaweedFS data remain in the named `postgres_data` and `seaweedfs_data` volumes (Compose prefixes their actual names with `carsharing_`). Do not use `down --volumes`: it would erase both database and uploaded-object data. Deleting volumes requires explicit authorization.

## Local object storage — MVP-004A

SeaweedFS runs in its **own container**, separate from Django and PostgreSQL. Its pinned official 4.47 image supports Apple Silicon. The lightweight `mini` mode runs the storage components together, with all persistent metadata and objects in `/data` on a named volume. Telemetry, the admin UI, WebDAV, and table catalogs are disabled. Only the S3 port is published, bound to Mac loopback; internal filer/master interfaces are not published. This is a trusted local development service, not a production storage deployment.

```bash
make deploy
make status
make storage-test
```

The storage test uses a development-only boto3 dependency, writes a unique `_storage-smoke/` object, verifies its contents, checks that unsigned reads/writes/deletes fail, and deletes only its own object. It does not change vehicle data or delete buckets. Success prints `PASS: authenticated upload/read/delete; anonymous read/write/delete rejected`.

Connection settings (development defaults only):

| Setting | Value |
| --- | --- |
| S3 endpoint from containers | `http://seaweedfs:8333` |
| S3 endpoint from the Mac | `http://localhost:8333` |
| Bucket | `carsharing-local` |
| Access key | `carsharing-local` |
| Secret key | `local-storage-only-change-me` |
| Signing / addressing | AWS Signature V4, region `us-east-1`, path-style |

Override local credentials, bucket, or published port using the `LOCAL_S3_*` settings in `.env.example`, copied to the optional root `.env`. **Never use production R2 credentials here.** Credentials are passed explicitly rather than inherited from an AWS profile. The bucket is created on startup if absent, without clearing existing data. Credentials must be nonempty: SeaweedFS can allow anonymous access if started without credentials. The health check performs a signed request to the bucket. A browser opening the S3 URL without credentials should receive an access error, not an upload page.

For native development, run `make local-storage` alongside `make local-run`; the latter continues to start only its existing database dependency. Native S3 tools should use the Mac endpoint above (adjust the port if overridden). MVP-004 now uses these settings for vehicle photo storage.

### Optional persistence test

Run the following after `make deploy`. It briefly recreates **only** the storage container; its named volume is preserved. Avoid running during other uploads.

```bash
docker compose exec -T api python scripts/storage_smoke.py write
```

Copy the printed UUID, then run:

```bash
MVP_STORAGE_TEST_ID='PASTE_PRINTED_UUID_HERE'
docker compose up --detach --wait --wait-timeout 120 --no-deps --force-recreate seaweedfs
docker compose exec -T api python scripts/storage_smoke.py check --id "$MVP_STORAGE_TEST_ID"
docker compose exec -T api python scripts/storage_smoke.py delete --id "$MVP_STORAGE_TEST_ID"
```

The check must report that the saved object survived container recreation. The final command removes only that test object. `make stop` and `make down` also preserve this volume.

### Production boundary

Production will use Cloudflare R2 through S3-compatible application storage configuration; SeaweedFS is local only. R2 endpoint, bucket, credentials, access rules, and delivery URLs will be separate deployment settings. No R2 resources are created here, and local credentials are not injected into the production API service. This step does **not** implement vehicle photo uploads or their UI. Provider compatibility and real R2 upload behavior must be tested when that integration is authorized.

## Account API — MVP-002

Start with `make deploy` (Docker, port 8000) or `make local-run` (native, port 8002). All endpoints below share the `/api/v1/accounts/` prefix and accept JSON. OpenAPI is available at `/api/v1/docs/`.

| Endpoint | Purpose |
| --- | --- |
| `GET csrf/` | Obtain browser CSRF token and cookie before authentication POSTs |
| `POST register/` | Name/email required; phone/WhatsApp optional; create unverified account and request email |
| `POST email/request/` | Resend verification, request email login, or begin reactivation for an existing email |
| `POST email/redeem/` | Redeem a verification/login/reactivation code or link token |
| `POST login/` | Email/password login after verification and optional password setup |
| `GET/PATCH me/` | Read own account or edit name/phone/WhatsApp only |
| `POST me/password/` | Set a password; changing an existing password also requires `current_password` |
| `POST logout/` | Explicitly revoke the current device login |
| `POST me/deactivate/` | Self-deactivate with `{"confirm": true}` and revoke all customer logins |
| `GET profiles/{account_id}/` | Public active/verified account representation: ID and name only |

### Email delivery during local testing

Development emails are **not sent to real inboxes**. They are saved as private files in `backend/.local-emails/`, which is ignored by Git and excluded from Docker builds. Confirmation emails use simple text and an HTML alternative with a labeled confirmation link, a six-digit code, and a 30-minute expiry notice. Technical challenge ID/purpose remain in the link fragment, not displayed as separate confirmation-email fields. The local mailbox is testing infrastructure, not production application storage. Do not paste these files or credentials into logs, commits, or support messages.

The `.log` files contain raw MIME email. Open them in an email viewer to see the HTML link label; raw text can show quoted-printable encoding such as `=3D` and wrapped lines. New challenges last 30 minutes; already-issued challenges retain their original expiration. Request a new email to test the changed wording and lifetime. The approved signup-screen wording describes the planned frontend, which has not yet been built.

The container and native server share this local mailbox through the development bind mount. `make local-run` generates links for its native port; Docker defaults to port 8000. View the relevant email file locally to retrieve its code. A successful API request returning HTTP 202 deliberately does not reveal whether an email belongs to an account, is suspended, or has reached its resend limit.

**Frontend integration:** Next.js now implements `/sign-in/email`: it reads the fragment, clears it from history, obtains explicit confirmation, then POSTs to `email/redeem/`. The legacy backend `email/confirm/` GET remains explanatory and does not consume a credential. Configure `ACCOUNT_EMAIL_LINK_URL` to the web callback; Expo integration is later work. Never put login credentials in URL query parameters or consume them automatically on a GET (email scanners can follow links).

### Manual account test using a terminal or API client

These examples use the mobile/API-testing mode to avoid browser cookie handling. They create a real **local development account**; repeat signup with the same email resumes the existing account rather than resetting it. Replace port 8000 with 8002 for native testing.

1. Register:

   ```sh
   curl -sS http://localhost:8000/api/v1/accounts/register/ \
     -H 'Content-Type: application/json' -H 'X-Client-Type: mobile' \
     -d '{"name":"Local Tester","email":"tester@example.test"}'
   ```

2. Open the latest email for that address in `backend/.local-emails/`. Copy the code and use the `challenge_id` from the registration/email-request API response. For initial email confirmation the purpose is `verify`; login and reactivation use `login` and `reactivate`. These values also appear in the decoded link fragment, but the confirmation email no longer displays technical request/purpose lines:

   ```sh
   curl -sS http://localhost:8000/api/v1/accounts/email/redeem/ \
     -H 'Content-Type: application/json' -H 'X-Client-Type: mobile' \
     -d '{"challenge_id":"REPLACE_WITH_REQUEST_ID","purpose":"verify","code":"REPLACE_WITH_CODE","client":"mobile"}'
   ```

   The response contains the account and a private bearer token. Using a link instead requires the same request ID/purpose and `"token":"LINK_FRAGMENT_TOKEN"` **instead of** `code`. Redeeming either invalidates both for that request.

3. In your API client, set `Authorization: Bearer YOUR_TOKEN`. Call `GET me/`; expect `email_verified: true`, `has_password: false`, and rental eligibility true for an active account, even without a phone.
4. `POST me/password/` with `{"password":"YOUR_STRONG_PASSWORD"}`. Then test `POST login/` with email, that password, and `client: mobile` plus the `X-Client-Type: mobile` header. Password setup is optional; email login remains available. Don't save real passwords or bearer tokens in shell history.
5. `PATCH me/` with `{"phone_number":"+251912345678"}`; expect the contact to persist. Phone is optional for eligibility under MVP-007. This is contact formatting only, not SMS verification. `GET profiles/{id}/` must omit email, phone, WhatsApp, and authentication data.
6. `POST email/request/` with the email, then redeem the new code on a different client/device; this signs into the same account. Local file delivery means you read the code locally rather than in a real phone inbox.
7. `POST me/deactivate/` with `{"confirm":true}`. Previous bearer tokens and browser sessions must fail. Request another email and redeem with purpose `reactivate` and `confirm_reactivation: true`. Without that confirmation, valid proof returns HTTP 409. Reactivation preserves account ID/data but does not revive old tokens.
8. Use `make admin` or `make local-admin` if you need a Django administrator. Under **Accounts**, test the **Suspend selected accounts** and **Restore selected accounts** actions. Suspension must block customer logins and existing sessions; only an authorized admin can restore it. **Account events** records actor/action/time. Existing Django admin login remains separate from customer email login.

For repeat tests, email requests are limited to five per address per hour. HTTP 202 does not guarantee a new email when that limit is reached. Use another test address or wait for the hourly window; do not delete database volumes to reset tests.

### Authentication and account rules

- **Persistent customer login:** Server-side customer credentials have no inactivity/age expiration, per the product decision. Browser sessions use HttpOnly, SameSite=Lax cookies (Secure in production) with a requested 400-day lifetime, renewed on authenticated account API responses. Browser limits, clearing cookies, or losing device storage can still require sign-in. This policy increases the lifetime of a stolen credential; tokens remain revocable. It does not lengthen Django Admin sessions.
- **Browser requests:** Fetch `csrf/`, retain its cookie, and send the returned value in `X-CSRFToken` on authentication POSTs and authenticated unsafe requests. A successful browser login rotates CSRF and returns the new CSRF token but no bearer token. Keep backend/browser access same-origin via the web deployment proxy; cross-origin CORS is not configured. Never store browser login credentials in localStorage.
- **Native requests:** Send `X-Client-Type: mobile` on public authentication POSTs and select `client: mobile` when redeeming or using passwords. Store returned bearer tokens in iOS/Android secure storage, not plain application storage. Use the Authorization header for authenticated requests. Browser cookies cannot be reused as mobile bearer tokens, or vice versa.
- **Revocation:** Explicit logout revokes one device. Self-deactivation/admin suspension revoke all customer credentials and pending email challenges. Access also checks current account/user state on each request. Restoration requires a new login; never use direct bulk updates to bypass the lifecycle service. An already-running request may finish before a concurrent suspension; new requests are denied.
- **Codes/links:** Thirty-minute expiry for new challenges; five redemption attempts per challenge; one successful use across both code and link. Email sends: five per normalized email per hour. Password attempts: ten per email per hour. All public authentication POSTs: sixty per direct client IP per hour. PostgreSQL row locks make limits and redemption shared across replicas. A trusted-proxy client-IP policy and edge abuse protection must be configured for production; forwarded headers are not blindly trusted. Rate-limit records do not contain raw emails or IPs.
- **Data:** Additive account profiles extend Django's user table without replacing it. New customer users have generated internal usernames and no usable password until set. Email is matched case-insensitively. Existing Django-only/admin users are preserved and are not silently enrolled/claimed through customer signup. General profile updates cannot change email, permissions, verification, or lifecycle state.
- **Contacts:** Country dropdown plus free-form input combine into one stored string. Blank phone is omitted; the two-digit minimum applies before adding the country code. API validation remains permissive: no country-code/plus/real-number verification or E.164 normalization, maximum 64 characters. Phone is optional at signup and for rental eligibility under MVP-007. WhatsApp remains optional/editable outside +251. Contact verification is human.
- **Privacy/handoffs:** Public profiles expose ID/name only. Account web screens are MVP-013B, public owner/car screens MVP-006C and booking enforcement MVP-007. Name/email/phone/WhatsApp are not renter/owner roles. Booking services enforce active verified accounts and object ownership on the backend.
- **No lost-email recovery/merging:** A new email creates a separate account with no transfer of prior records. No driver-license checks, SMS verification, hard account deletion, unverified email editing, or dedicated password reset flow in this card.

### Account verification and production boundary

Run `make test` for Docker or `make local-test` natively, **sequentially** because they share the PostgreSQL test database name. Tests cover codes/links, concurrency, duplicate registration, private fields, permissions, CSRF, optional passwords, persistent logins, and suspension/reactivation. Negative-case HTTP 400/401/403/409/429 messages in test output are expected; use the final test summary to determine success.

Production email is disabled by default. `.env.example` lists the future provider-neutral SMTP settings; no provider has been chosen or contacted. Production enabling requires explicit configuration of a delivery backend, a verified sending domain/address, TLS and credentials through the deployment environment, `ACCOUNT_EMAIL_ENABLED=true`, and an HTTPS client callback URL. These must be supplied to the deployed container; root `.env` variables are not automatically passed through Compose unless mapped. Local file email and the debug server are not a production delivery solution. Do not enable production sending without authorization.

## Vehicle listings API — MVP-003

This card implements the shared backend and Django Admin, **not customer screens**. All vehicle endpoints begin with `/api/v1/vehicles/`. JSON fields and choice values remain English. ETB is the only currency; money is returned as decimal strings (for example `"1200.00"`), never floating-point totals. No actual rental-market rates are seeded.

### Listing data and rules

- Required car details: `make`, `model`, `model_year`, `category`, `condition`, `seats`, `transmission`, `fuel_type`, `city`, and `neighborhood`. Make/model/city/neighborhood are text; neighborhood may be entered in English or Amharic and is not automatically translated. No exact pickup address is collected here.
- Categories: `economy`, `sedan`, `suv`, `van`. Conditions: `excellent` (Excellent), `good` (Good), `fair` (Fair), in that order. Fair describes greater wear, not permission to list an unsafe vehicle. Transmission: `manual`, `automatic`. Fuel: `petrol`, `diesel`, `hybrid`, `electric`. `GET options/` provides the choices used by the web editor and other clients. Existing `good` values remain unchanged.
- Model years must be from 1886 through next year. Seats must be 1–99. The suggested-pricing age boundary is **10 years inclusive**, calculated using the current server calendar year and model year: in 2026, 2016 onward is newer. This classification changes with the year, but existing listing prices do not change automatically.
- Driver options: `offers_without_driver` and `offers_with_driver`; at least one must be true. Defaults are self-drive only. `price_without_driver` and `price_with_driver` can be omitted or `null` while drafting/submitting. An unavailable option must have a null price; when disabling an option, clear its old price in the same PATCH. Offered options require positive prices before admin approval. Driver hours, overtime, fuel inclusion, and other service specifications remain deferred; no 12-hour promise is published.
- Owners may enter prices or leave them to the admin. Admins may edit prices, including on approved listings. Valid prices have at most two decimal places, from 0.01 to 99,999,999.99 ETB; these are technical limits, not suggested market rates.
- Verified active accounts can manage their own listings without a separate owner role. Phone remains a rental requirement, not a listing-creation requirement. Customers cannot select another owner or modify administrative fields through the API. No hard-delete endpoint is provided.

### Review and publication

New listings start `draft`. The owner submits them to `pending`, even if prices are blank. An authorized admin fills in any missing offered prices and approves or rejects the listing. Rejection and suspension require an owner-visible reason. Rejected listings can be edited and resubmitted.

Owner edits to approved car details, location, driver options, or prices return the **entire listing** to `pending` and remove it from public view until reapproved. There is no separate published snapshot. No-op updates leave approval unchanged. Admin edits are trusted and audited; they do not themselves require another reviewer.

`is_paused` is independent of the review state. Owners can pause immediately and resume approved listings without reapproval. Approval alone preserves an owner's pause; an authorized admin can explicitly choose **Available for rental: Yes** to remove it. Admin suspension blocks owner edits/submission/resume; restoring a suspended listing returns it to `pending`, not directly to public view.

Only approved, unpaused, fully priced listings belonging to active, verified owners are public. Inactive owners' listings disappear from public lists/detail/owner collections; their stored listing state is preserved. Public responses include owner ID/name, never contact details, review notes, or audit records. These are listing-visibility checks, **not date availability or booking eligibility**.

Every successful change returns an incremented `revision`. PATCH and owner actions require the latest revision. Stale writes return **409**; GET the latest private listing and review changes before retrying. Admin forms carry the same revision protection, so a stale review cannot approve unseen edits or overwrite a newer price. Changes and decisions are recorded in **Listing events**, with actor, timestamp, revision, and old/new values. Use the lifecycle services rather than bulk/direct database updates.

### Endpoints

| Method and path | Access / purpose |
| --- | --- |
| `GET /` | Public approved listings, paginated at 20 per page |
| `GET /{id}/` | Public listing detail; hidden/missing listings return 404 |
| `GET /owners/{account_id}/` | That owner's public listings, paginated; private contacts excluded |
| `GET /options/` | Public field choices, currency, and newer-age cutoff |
| `POST /suggested-prices/` | Authenticated pricing suggestion from category, condition, model year, and driver options |
| `GET /mine/` | Signed-in owner's listings in all states, paginated |
| `POST /mine/` | Create a draft; owner inferred from authentication |
| `GET /mine/{id}/` | Own listing including status, pause, review note, and revision |
| `PATCH /mine/{id}/` | Own editable fields plus required `revision` |
| `POST /mine/{id}/submit/` | Draft/rejected → pending, body `{"revision": N}` |
| `POST /mine/{id}/pause/` | Pause immediately, body `{"revision": N}` |
| `POST /mine/{id}/resume/` | Resume only if approved, body `{"revision": N}` |

Owner endpoints use the same account bearer-token or cookie/CSRF authentication as MVP-002. Browser unsafe requests require CSRF. Collections return `count`, `next`, `previous`, and `results`; follow `next` for all cars. Public search/date filters use the separate MVP-006 search endpoint. Admin review is through Django Admin, not a customer API permission override.

### Suggested rates and admin permissions

Under **Vehicles → Suggested rates**, an admin can enter one base daily rate for each `(category, age_band, condition)` combination: six rows per category cover two age bands and three conditions. Each row has an optional daily `driver_allowance`. The driver-inclusive suggestion is the base plus allowance. A blank allowance means no driver-inclusive suggestion; zero is an explicit zero allowance. Fair rates must be configured explicitly; missing Fair rates return no suggestion rather than using a Good rate.

The suggestion endpoint returns null for unoffered options and for missing recommendations; it does not block owners/admins entering their own price. Editing/deleting suggested rates never modifies existing listing prices. This is a manually configured table, not AI/automatic market pricing.

Under **Vehicles → Vehicle listings**, open a listing, change details/prices as needed, choose a **Decision**, then Save. **Available for rental** uses a Yes/No dropdown and a matching green/red list indicator. **Yes** publishes an approved, fully priced car with an active, verified owner; **No** pauses/hides it. To publish a pending car, select **Approve pending listing** and **Yes** together. Choose **No** to approve but keep it paused, or when rejecting, suspending or restoring to pending. This describes listing visibility, not availability for specific dates. For an already approved car, keep the decision **Save details/prices only** when changing availability.

Superusers can manage everything. Delegated staff need `vehicles.change_vehiclelisting` to edit prices/details and additionally `vehicles.manage_listings` to approve/reject/suspend/restore or change availability. Price-only staff see a disabled availability control. View-only users cannot save. Suggested-rate permissions are separate standard Django model permissions. Listings and audit events cannot be deleted through Admin. Suggested-rate edits have Django's standard admin history; listing decisions, availability and price changes also have dedicated **Listing events**.

### Manual vehicle test

Run from the repository root with Docker Desktop running. These commands create a real **local test listing**; they do not publish anything externally. Reuse a verified active test account from MVP-002. The sample prices below are test fixtures, not Ethiopian market recommendations.

1. Start Docker with `make deploy`. If you need an admin, use `make admin`. Use the same zsh terminal for the remaining steps:

   ```sh
   MVP3_API="http://localhost:8000/api/v1/vehicles"
   read -r -s "MVP3_TOKEN?Paste your account API token, then press Enter: "
   echo "Token length: ${#MVP3_TOKEN}"
   ```

   The token comes from account verification/login, **not** the email link. Hidden input is expected; do not paste credentials into chat or commit them. For native Django use `make local-run` and change the URL port to 8002.

2. Inspect choices and request a suggestion (initially prices will be null until rates are configured):

   ```sh
   curl -sS "$MVP3_API/options/"
   curl -sS "$MVP3_API/suggested-prices/" \
     -H "Authorization: Bearer $MVP3_TOKEN" \
     -H 'Content-Type: application/json' \
     -d '{"category":"sedan","condition":"good","model_year":2020,"offers_without_driver":true,"offers_with_driver":true}'
   ```

   In Admin, add a suggested rate for sedan/newer/good: base 1200 ETB, driver allowance 500 ETB. Repeat: expect `1200.00` / `1700.00`. Test the 10-year boundary using model years equal to the current year minus 10 and minus 11. The older result uses its own row or null when unconfigured. No listing is created or updated by this request.

3. Create a draft offering both options, leaving both prices to the admin:

   ```sh
   curl -sS "$MVP3_API/mine/" \
     -H "Authorization: Bearer $MVP3_TOKEN" \
     -H 'Content-Type: application/json' \
     -d '{
       "make":"Toyota","model":"Corolla","model_year":2020,
       "category":"sedan","condition":"good","seats":5,
       "transmission":"automatic","fuel_type":"petrol",
       "city":"Addis Ababa","neighborhood":"Bole",
       "offers_without_driver":true,"offers_with_driver":true
     }'
   ```

   Expect HTTP 201, `status: draft`, `revision: 1`, null prices, and your owner ID/name. Copy the returned listing `id`:

   ```sh
   read -r "MVP3_ID?Paste the listing ID: "
   MVP3_REV=1
   curl -i -sS "$MVP3_API/$MVP3_ID/"
   ```

   The public GET must return 404 while the listing is a draft.

4. Submit for review:

   ```sh
   curl -sS "$MVP3_API/mine/$MVP3_ID/submit/" \
     -H "Authorization: Bearer $MVP3_TOKEN" \
     -H 'Content-Type: application/json' \
     -d "{\"revision\":$MVP3_REV}"
   ```

   Expect `status: pending`, `revision: 2`; public detail still returns 404. Repeating with revision 1 should return 409.

5. First upload at least one photo to this car using My cars → Manage car → Car photos (or the [photo API](docs/vehicle-photos.md#api)); MVP-004 requires photos before approval. Open a fresh `http://localhost:8000/admin/` → Vehicles → Vehicle listings → your listing form. Choose **Approve pending listing** and **Available for rental: Yes** with prices blank and Save: expect a validation error, not publication. Then fill `price_without_driver` with 1200 and `price_with_driver` with 1700, keep approval and availability **Yes**, and Save. Expect approved and available. No rate is copied automatically from the suggestion table. Uploads increment the revision; use the current returned revision for later mutations.

6. Check public detail and the public list:

   ```sh
   curl -sS "$MVP3_API/$MVP3_ID/"
   curl -sS "$MVP3_API/"
   ```

   Expect your listing, both prices, and owner ID/name only. Test `GET /owners/{owner_id}/` with the owner ID from this response. No email, phone, WhatsApp, review notes, or tokens should appear.

7. Read the private listing to get its **current** revision; do this again after any admin/owner save:

   ```sh
   curl -sS "$MVP3_API/mine/$MVP3_ID/" \
     -H "Authorization: Bearer $MVP3_TOKEN"
   read -r "MVP3_REV?Paste the current revision number: "
   curl -sS "$MVP3_API/mine/$MVP3_ID/" \
     -X PATCH \
     -H "Authorization: Bearer $MVP3_TOKEN" \
     -H 'Content-Type: application/json' \
     -d "{\"revision\":$MVP3_REV,\"price_without_driver\":\"1300.00\"}"
   ```

   Expect pending and a new revision. Public detail must return 404 until the admin approves again. Trying to send `owner`, `status`, or `currency` in the PATCH must return 400. Reusing the old revision must return 409 without overwriting the new price.

8. After reapproval, refresh the revision as in step 7, then pause:

   ```sh
   curl -sS "$MVP3_API/mine/$MVP3_ID/pause/" \
     -H "Authorization: Bearer $MVP3_TOKEN" \
     -H 'Content-Type: application/json' \
     -d "{\"revision\":$MVP3_REV}"
   ```

   Expect `is_paused: true`, still approved, and no public visibility. Refresh the revision and repeat this command with `/resume/` instead of `/pause/`: it should become public without new approval.

9. In Admin, suspend the listing with a reason. Expect public 404 and owner edit/resume denial. Choose restore: expect pending and still hidden. Reapprove to publish. Check **Listing events** for actor/time, decisions, and old/new prices. Open the listing in two admin tabs, save in one, then save the stale other tab: expect a reload/conflict error, not an overwrite.

10. Additional checks: reject a pending listing with a reason, edit/resubmit as owner; try another account's private listing (404); test driver-only and self-drive-only listings; reject zero/negative prices or prices on unavailable options; verify inactive/unverified owners cannot publish and their listings are not public. Finish with `make test` or `make local-test`, sequentially. `make stop` preserves local data when finished.

Photo storage/upload and per-photo admin deletion are implemented under [MVP-004](docs/vehicle-photos.md). Booking availability, payments/fees, booking price snapshots, public customer browsing screens, and production deployment remain later work. Future frontend localization is limited to main/search-page labels in English/Amharic with digits 0–9; other screens, emails, and Admin remain English for now.

## Common operations

Run migrations as a separate one-off operation:

```bash
docker compose run --rm api python manage.py migrate
```

Create a local administrator:

```bash
docker compose run --rm api python manage.py createsuperuser
```

Run automated tests:

```bash
docker compose run --rm api python manage.py test
```

Validate Django configuration and the OpenAPI contract:

```bash
docker compose run --rm api python manage.py check --deploy
docker compose run --rm api python manage.py spectacular --validate --file /tmp/schema.yaml
```

View service status and logs:

```bash
docker compose ps
docker compose logs --follow api
```

## Configuration

Docker Compose provides safe local defaults. Copy `.env.example` to `.env` only when you need to override them. Never commit `.env` or real secrets.

Production requires at least:

- `DJANGO_SECRET_KEY`: a unique, secret value
- `DJANGO_DEBUG=false`
- `DJANGO_ALLOWED_HOSTS`: comma-separated public hostnames
- `POSTGRES_DB`, `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_HOST`, and `POSTGRES_PORT`
- `DJANGO_CSRF_TRUSTED_ORIGINS`: comma-separated HTTPS origins when the admin is exposed through a proxy
- `DJANGO_SECURE_SSL_REDIRECT` and `DJANGO_SECURE_COOKIES`: keep enabled behind a TLS ingress

## Production image

Build the production target:

```bash
docker build --target production --tag carsharing-backend:local ./backend
```

The image runs Gunicorn, listens on port 8000, logs to standard output, supports graceful termination, includes a liveness health check, and runs as the non-root `app` user (UID 10001). It does not run migrations automatically.

For a production-like local smoke test using the Compose database:

```bash
DJANGO_SECRET_KEY=replace-with-a-long-random-value \
docker compose --profile production up --build api-production
```

The production-like API is available at http://localhost:8001. Run migrations as a separate operation before starting new application versions.

## Deployment model

The production image is OCI-compatible and can be built for `linux/arm64` and `linux/amd64`. A later task will add provider-neutral Kubernetes resources.

For the eventual Kubernetes deployment:

1. Build and tag an immutable production image.
2. Push the image to a container registry.
3. Supply configuration with ConfigMaps and secrets with Kubernetes Secrets or an external secret manager.
4. Run migrations once as a separate job using the same immutable image.
5. Deploy application replicas only after migrations succeed.
6. Configure liveness with `/healthz/` and readiness with `/readyz/`.
7. Roll back by redeploying the previously known-good immutable image tag. Database migrations must be designed to remain backward-compatible during rollouts.

Kubernetes manifests, Helm packaging, registry selection, ingress, TLS, autoscaling, and managed PostgreSQL selection are intentionally deferred.
