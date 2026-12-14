# Shared customer header — MVP-013F

`SiteHeader` is mounted once by `frontend/apps/web/app/layout.tsx`. All customer
pages use it, including search, details, reservations, accounts, car management
and the theme preview. Django Admin is unchanged.

Customize the link data in `frontend/apps/web/lib/site-navigation.ts`:

- Signed out: Car Sharing (home), Find a car and Sign in.
- Signed in: Car Sharing, Find a car, My reservations and My account.
- Find a car always links to the home search form, including on the landing page.
- My account links directly to the account page. Its arrow opens Account overview,
  My cars and Add a car. Car management is not a top-level navigation item.

The initial server-rendered header contains no private data or assumed login.
The browser checks the real session through the existing no-store account API.
Successful password/email sign-in and logout trigger a new check; unauthorized
responses clear the account menu. Route changes, returning to a tab and browser
back/forward also recheck. No token or login flag is stored in browser storage.
API authorization remains authoritative; navigation does not grant permissions.

## Quick manual check

1. Signed out, visit `/`, `/search`, `/sign-in` and `/reservations`. Each has one
   identical header with the home brand, Find a car and Sign in, without My cars/My account.
2. Sign in. Confirm My reservations and My account appear without a reload.
   Open the account arrow: My cars and Add a car go to their existing screens.
   The account label itself still opens your private account page.
3. Use Tab, Enter/Space, Arrow Down and Escape. Arrow Down opens and focuses the
   first dropdown link; Escape closes it and returns focus to the arrow. Clicking
   outside, tabbing outside or following a link closes it.
4. Sign out from My account. Confirm the header returns to Sign in. In another
   previously signed-in tab, returning focus must also update the header.
5. Check phone width, 200% zoom and both themes. Links may wrap on narrow screens;
   the dropdown must stay on screen. Return to Apple Inspired if preferred.

Verification: `make web-check`, `make web-build`, and, with web/API running,
`cd frontend && npm run test:http`. Header-only changes do not require migrations.
MVP-007 reservation manual acceptance remains separate.
