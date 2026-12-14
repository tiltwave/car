# Per-car Manage menu — MVP-013D

Open [My cars](http://127.0.0.1:3000/my-cars) through **My account → My cars**. Each car has one **Manage ▾** dropdown beside its identity, above its cover photo. A single car uses a wider card; multiple cars retain their own menus. There is no global selected-car state or extra car-selection step. All customer pages now use the [shared renter-first header](site-navigation.md); account form/hero layouts are unchanged.

Choose **Car details**, **Edit car**, **Photos** or **Availability** inside that car's menu. Photos goes to the existing photo section, not a new photo page. On the detail page, Manage sits inside the Car details card at the top right, opposite its heading, with the dropdown aligned to the right. Listing actions below a divider are **Submit for review**, **Pause listing**, **Resume listing** (as applicable), and **Refresh status**. Suspended cars have read-only destinations and refresh, not edit or lifecycle actions. Menu entries are UI affordances; the backend remains authoritative.

In the main navigation, the **My account** arrow opens **Account overview**, **My cars** and **Add a car**. There is no top-level My cars link or general Add a car button in the page heading. Only a successfully loaded empty collection shows the prominent **Add your first car** button (full-width on phones); loading/error states must not pretend there are no cars.

The detail page's right-hand **Listing information** card is informational only: review status, rental visibility, admin feedback and outstanding publication requirements. On phones it follows the main content. Approval alone does not imply visibility: the owner API's read-only `publication` field uses the same public queryset as renter browsing and returns explanatory requirements. Visibility is not a guarantee of availability for particular dates. No database migration or change to lifecycle rules was introduced.

Photo upload, cover and deletion controls remain inside the photo section. While a photo operation runs, Manage is disabled; while a Manage request runs, photo operations are disabled. Submit/edit/photo permission and revision rules are unchanged. No automatic retries occur. After a failed/uncertain action, use **Manage → Refresh status** before another action. Navigation remains possible, but leaving during an in-flight mutation is not encouraged.

## Manual testing

Start Docker Desktop, run `make deploy`, and keep `make web-run` running in another terminal. Use a test car and future dates when opening availability. Never change another owner's data.

1. Open My account → My cars with one car. Confirm no page-level Add a car button, car-count label or Refresh button appears above the cards. My account's arrow offers My cars and Add a car. With a separate test account that has no cars, confirm a prominent Add your first car button appears in the empty state as well as Add a car in the dropdown. Both go to the existing new-car form. Confirm Manage appears in each card's top-right corner beside its title, with status/photo below. On phones, long titles wrap without moving Manage underneath; dropdowns fit on screen and action feedback spans the card header. Manage → Refresh status remains available. The main-navigation dropdown is not a selected-car Manage menu.
2. With two or more test cars, open each card's menu. The dropdown starts with Car details; it does not repeat the car name/year already shown on the card. Edit, Photos and Availability must target the correct car, never the last car you viewed. Opening another menu or clicking outside closes the previous one. Screen-reader labels still identify the car.
3. Choose Car details. Confirm Manage is inside the Car details card at its top-right corner, opposite the heading, not outside/above the card. Open it and confirm the dropdown aligns right without clipping on phone widths; action feedback spans the header below the title/menu. The right-hand Listing information card must contain no buttons or navigation links. Confirm review status, paused/visible state, admin feedback when present, and missing photos/prices/approval when relevant. Refresh status is inside Manage.
4. Choose Photos from My cars, then from the detail page. It should move to and focus that car's photo section. Choose Edit car and Availability; confirm the existing forms work and unsaved-edit behavior is unchanged. This refinement does not add action menus to editors.
5. On an approved test car, use Manage → Pause listing. Expect a success message and Paused. On its detail page, visibility must say Hidden from renters. Use Manage → Resume listing: the pause disappears. Resume must not be offered for a pending, rejected or suspended listing. A missing-photo approved car must still report hidden even after resuming.
6. A draft/rejected car offers Submit for review. Submit a ready test draft: expect Pending review, not Approved, and the submit option disappears. Suspended cars must not offer Edit car, Submit, Pause or Resume. Read-only Photos/Availability links remain available.
7. Open the same approved car detail in two tabs before changing either. Pause it in the first, then attempt Pause in the second. The second must show a revision conflict and focus the error. Open Manage: mutation buttons are disabled, but Refresh status remains enabled. Refresh explicitly, then check the updated Resume option. No second write should happen automatically.
8. Start an upload on a test car: Manage should be disabled while uploading. During a menu request, photo mutations should be disabled. After completion/failure, normal controls recover. The latest returned car revision must be used for the next operation.
9. Use keyboard Enter/Space on Manage, Tab through links/actions, and Escape to close and return focus to Manage. Arrow Down on Manage opens and focuses Car details. Test the main-navigation My account arrow the same way: Arrow Down focuses Account overview, Escape returns to the arrow, and Tab/outside click closes the dropdown when leaving it. Following a dropdown link closes it. Test 320–390px width, 200% zoom and both Apple Inspired and Teal Classic; no clipped menu, covered focus or horizontal overflow. Restore Apple Inspired if preferred.
10. Open My account while signed in: its dropdown offers My cars. Check the same navigation on Add a password for an account without a password. Sign out: every customer page reverts to home/Find a car/Sign in navigation. Revisit the owner pages: no private menu/car data should remain. A second account cannot access the first account's car URLs. Confirm you can still create a new car from My account → Add a car.

Report failures by step number. This refinement and MVP-005 are separate acceptance items; neither is automatically accepted by testing the other.

## Verification commands

```bash
make test
make web-check
make web-build
make web-vehicle-test
```

API contracts are generated with `make web-api-generate`. Owner metadata is read-only and absent from public listing responses. Server tests cover publication, pause/resume, account requirements and owner isolation; frontend tests cover per-car URLs, conditional choices and transport/revision behavior. Browser verification uses a disposable local smoke account/car and does not modify existing cars.
