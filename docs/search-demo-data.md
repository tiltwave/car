# Local search test data — 2026-09-20

User-authorized persistent demo data from `/Users/me/Downloads/cars`. This is **local development only**, not real rental inventory. Original photos and existing accounts/listings were preserved. No external email was sent.

Created three verified test owners: **Test Owner 1** (`test1@test.com`), **Test Owner 4** (`test4@test.com`), **Test Owner 5** (`test5@test.com`). Existing `test@test.com`, `test2@test.com` and `test3@test.com` were not changed. The generated local-only password was delivered in the task conversation, not saved in the repository. The one-time setup actor is disabled, has no usable password or remaining permissions, and is retained only for audit history. Temporary seed login credentials were revoked.

All 11 listings are approved, unpaused, available every day, and have one or more real uploaded photos in local SeaweedFS. Photos remain unreviewed so the admin photo queue can also be tested. Promotion bonuses remain zero. Prices below are **daily ETB**; search displays the total for the selected number of days.

| Car | Owner | Neighborhood / internal zone | Without driver | With driver | Photos | Listing ID |
| --- | --- | --- | ---: | ---: | ---: | --- |
| BYD Seagull Dolphin Mini 2024 | Test Owner 1 | Bole / 1 | — | 2,000 | 2 | c539ee1a-9d2d-434d-8914-44f140053e90 |
| Demo Small car sample 2010 | Test Owner 4 | Kazanchis / 1 | 1,200 | — | 2 | ff544ff7-f02c-4aa5-ab10-0e2f2fa6c6c2 |
| Hyundai i30 2020 | Test Owner 5 | Bole Medhanialem / 1 | — | 1,700 | 1 | b62b7a88-a436-4434-a4ce-5f0a28a7742d |
| Toyota Hilux pickup 2000 | Test Owner 1 | Gerji / 1 | — | 1,550 | 1 | 01754df7-7c8d-4d61-bb18-41df082b3275 |
| Toyota Land Cruiser 1989 | Test Owner 4 | Megenagna / 1 | — | 1,700 | 1 | 469eb7c1-0d27-46b9-b08b-b23a36dfd648 |
| Lifan X60 2015 | Test Owner 5 | Bole / 1 | 1,000 | 1,200 | 4 | 0ed0168b-43a8-4394-9554-a570d476fa10 |
| Suzuki Dzire 2022 | Test Owner 1 | Wollo Sefer / 1 | 1,450 | — | 1 | 7c611609-955a-4768-aaed-d0d3ff73d5b4 |
| Toyota HiAce 2004 | Test Owner 4 | Urael / 1 | — | 1,750 | 1 | 813384ee-9760-446b-aa56-93b391403138 |
| Toyota Land Cruiser 2007 | Test Owner 5 | CMC / 2 | 1,100 | 1,150 | 1 | b0605819-41cd-4cb1-b478-36f11f5577b5 |
| Toyota Corolla 1982 | Test Owner 1 | Piazza / 2 | 1,300 | — | 1 | 7d786176-037d-48ce-b594-b2c53a1ca8ae |
| Toyota Avanza 2014 | Test Owner 4 | Ayat / 3 | — | 1,650 | 1 | 0da536d9-f40b-4706-a057-e8be4747f50f |

## Test assumptions and grouping

- The two BYD images are one car; all four Lifan images are one car, with the larger front image as cover. The two Land Cruisers are separate because their filename model years differ.
- `CAR-SMALL.jpg` and `CAE-SMALL-2.jpg` are multi-car collages, grouped as one explicitly generic **Demo Small car sample**, not presented as a verified single make/model.
- Years not provided by filenames (small sample, Hyundai, Hilux, Lifan, Corolla), seats, condition, transmission and fuel are synthetic test values. Even filename-provided years/models are not verified against the depicted vehicle. Pickup is temporarily classified SUV because the current category list has no pickup option; Avanza is classified Van for filter variety. Do not use these fixtures as real inventory or production specifications.
- Some source images are low-resolution. They were accepted through the existing upload pipeline without upscaling or changing originals. Review quality separately before any real publication.
- Locations are stored with the existing owner name-string contract, matching the current managed list. No bulk neighborhood migration was introduced by this data setup.

Open [Search](http://127.0.0.1:3000/search) with default dates. The fixtures contribute 11 results under Any, 8 under With driver and 5 under Without driver (two offer both), subject to later edits. There are 8 cars in Zone 1, 2 in Zone 2 and 1 in Zone 3. Existing non-fixture cars may add to the result counts.

These fixtures intentionally remain for manual testing. If cleanup is requested later, target only the exact IDs/owner usernames above through the application's photo/lifecycle cleanup workflow; never clear the database or storage volume.
