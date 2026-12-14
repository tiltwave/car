# Vehicle photos — MVP-004

## Start and manual testing

Start the backend from the repository root with Docker Desktop running:

```sh
make deploy
```

In another terminal:

```sh
make web-run
```

Use a test car you own, signed in at **http://127.0.0.1:3000/my-cars**. Select **Manage car** to reach **Car photos**. Use **http://localhost:8000/admin/** separately for the administrator. These tests change only the test car you select.

1. Create/save a draft car or open a test car. Confirm **Choose a photo** and the upload controls appear above existing photos, with no suggested-view drawings. Photo-count, size and format limits remain visible. With no photos, submit the car and try approving in admin: approval must fail with the minimum-photo message.
2. Choose a JPEG or PNG under 10 MB. Check the preview, cancel once, then choose it again and upload. Confirm **1 / 5 photos**, **Cover photo**, and persistence after refresh. Check the My cars list shows the cover.
3. Upload WebP and, if available, HEIC/HEIF. The image should display after conversion even if the browser could not preview the original. Try a corrupt/unsupported file and one over 10 MB; expect an error and no additional saved photo.
4. Add photos until there are five. Confirm another upload is unavailable. Choose **Make cover** on another photo; it should appear first and on My cars. Open a photo full size.
5. In admin, open the test listing. Confirm thumbnails, uploader/time and **Reviewed by admin: No**. Open **Mark reviewed**, confirm, and check the reviewing admin/time. Other photos remain unreviewed. Fill all offered prices, select **Approve pending listing** and **Available for rental: Yes**, then save.
6. In My cars, delete photos until only the required minimum remains. Confirm deletion prompts first, the last required photo cannot be deleted, and guidance says to upload a replacement. Upload a replacement, then delete the older photo. Approval should remain intact.
7. In admin, delete the last remaining photo. The listing remains Approved but **Available for rental** shows No; public listing/photo URLs return 404. As owner, add a new photo. The car becomes public again if it was unpaused and the owner is active/verified. If paused, adding a photo must not resume it.
8. Open the car in two tabs. Upload/change cover in one and attempt a change in the stale tab. Expect a conflict and **Load latest photos**, without duplicates or overwriting. After a network interruption, load the latest photos before deciding to retry.
9. Sign out and check the private photo URL: it must require authentication. Another owner's account must not see it. Public photo URLs work only while the listing is public; pause the car and check they become unavailable.
10. Try both themes, a phone-width window, 200% zoom, keyboard navigation and error focus. Confirm the gallery and file chooser fit. Restore Apple Inspired if preferred.

## Admin photo queue — MVP-016

You can test MVP-004 and MVP-016 together. Complete the ten steps above, plus the following queue checks. Use only your own test cars/photos; deleting a photo removes its stored image.

Open **http://localhost:8000/admin/vehicles/vehiclephoto/**, or Django Admin → **Vehicles → Vehicle photos**.

1. Upload photos to two test cars in My cars. Open the admin queue. It defaults to **Reviewed by admin: No — awaiting review**, oldest uploads first. Confirm thumbnails, car/owner links, uploader and upload time. Opening a thumbnail or car must not mark it reviewed.
2. Select **Mark reviewed** beside one test photo. Confirm the large image and uploader, then **Mark reviewed by admin**. You return to the unreviewed queue and that photo disappears. The photo remains visible on its car; review is not publication approval.
3. In the right-hand filter, choose **Yes — reviewed**. Confirm the reviewing admin and review time. Choose **All photos** to see both groups. Search by car make/model, owner name or uploader username; clearing the search restores results within the selected filter.
4. From the queue choose **Delete photo** on a test photo. Follow its confirmation. It should disappear from the queue and car. If it was the approved car's last required photo, the car must become hidden without changing approval/pause. Upload a replacement as owner; it starts unreviewed and restores visibility if all other publication conditions hold. Use this to also cover MVP-004 step 7.
5. Open a photo's **Mark reviewed** confirmation in one tab. Change that car in another tab (for example, upload a second photo). Submit the old confirmation: expect a conflict without applying the review. Return to the queue and open a fresh confirmation before retrying.
6. If you have a view-only staff test account, confirm it can browse photos but cannot review/delete. Actions require both **Can change vehicle listing** and **Can manage listings**. Customers/non-staff cannot access the queue. Check keyboard navigation, full-size images and the empty queue after reviewing your test photos.

The queue shows 25 photos per page and supports pagination. Actions operate on one photo at a time with confirmation; bulk marking/deletion and automatic marking on view are deliberately absent. Returning from an action resets the list to its default unreviewed view. No database migration or new public API is needed for this queue.

## Agreed behavior

- Up to **five photos**, **10 MB (10,000,000 bytes) per original file**. Accept JPEG, PNG, WebP, HEIC and HEIF by decoded content, not the claimed filename/MIME type. Still images only; reject corrupted files, unsupported formats and images over 50 megapixels.
- Upload one photo at a time. Preview before upload where supported. Browsers that cannot preview HEIC/HEIF explain that the converted image will appear after upload.
- First photo defaults to cover. Owners can choose another. Deleting the cover selects the oldest remaining photo. No drag ordering is included.
- At least **one photo** is required for approval/publication. Owners cannot delete below the minimum on currently approved cars, including paused cars. Admins may remove any inappropriate photo; insufficient-photo cars become hidden until enough photos are restored. Approval/pause values are preserved.
- Photo changes do not send the entire listing back to review. New photos are unreviewed but display immediately subject to listing visibility. Review records reviewer/time. Admin deletion, cover changes and uploads record audit events. Uploader/reviewer identities are admin-only.
- Admin photo review/deletion requires change-vehicle and manage-listings permissions. Actions are on the car's Django Admin page and the **MVP-016 Vehicle photos queue**; viewing a photo does not automatically mark it reviewed. View-vehicle or change-vehicle permission grants read-only browsing; it does not by itself grant review/deletion.
- Upload controls appear above the existing photo gallery; the five suggested-view drawings were removed at the user's request. There are no required photo-angle categories. Automatic blur/content scoring and private trip photos remain later work.

## Image processing and settings

The backend checks size/content, corrects orientation, removes metadata including EXIF/GPS, and saves JPEG quality 88 with a maximum 2,400-pixel long edge. It preserves proportions and never upscales; the original is not retained.

Smaller images are currently accepted, with guidance recommending 1,200 pixels on the longer side and 800 on the shorter side. A mandatory resolution minimum was proposed but has not been confirmed. Configure the following environment variables and restart/redeploy the backend:

| Variable | Default | Purpose |
| --- | --- | --- |
| `VEHICLE_PHOTO_MIN_COUNT` | `1` | Raise to `3` or `4` later for approval/publication and owner deletion protection |
| `VEHICLE_PHOTO_MIN_LONG_EDGE` | `0` | Set `1200` to enforce the proposed long-edge minimum on new uploads |
| `VEHICLE_PHOTO_MIN_SHORT_EDGE` | `0` | Set `800` to enforce the proposed short-edge minimum on new uploads |

Changing the count does not delete photos; public availability reflects the configured minimum. Existing approved cars with no photos are hidden, not deleted or silently unapproved. Adding photos can restore public visibility if all other conditions hold. The API options endpoint exposes the policy to clients.

## Storage and operations

Local Compose uses its private SeaweedFS bucket. Native Django uses `LOCAL_S3_ENDPOINT_URL` (default `http://localhost:8333`) and local credentials/bucket; start it with `make local-storage` if needed. Production supplies `PHOTO_S3_ENDPOINT`, `PHOTO_S3_BUCKET`, `PHOTO_S3_ACCESS_KEY`, `PHOTO_S3_SECRET_KEY` and `PHOTO_S3_REGION` through environment/secrets. For R2, use its HTTPS S3 endpoint and region `auto`. Keep the bucket private. No public bucket/CORS setup is required because the backend mediates upload/read. R2 provisioning and testing against a cloud account remain deferred.

Bytes live in object storage; database rows keep object IDs, dimensions/size, cover and uploader/reviewer metadata. API image reads check current listing visibility or authenticated ownership and return `no-store`. A copied URL cannot bypass a pause, suspension or deletion. A future CDN/direct-upload optimization needs a separate access/cache design. Configure production ingress for at least 12 MB request bodies and suitable upload timeouts; the backend still enforces 10 MB per original file.

Deletion removes the application photo immediately and deletes the object after commit. If storage is unavailable, a durable cleanup intent remains. Run:

```sh
make photo-cleanup
```

This retries pending deletions and removes unattached upload intents older than one hour. Production should run `python manage.py cleanup_vehicle_photos` periodically in a separate platform job. It only targets recorded unused photo objects and never sweeps arbitrary bucket keys or deletes attached objects.

## API

Paths start with `/api/v1/vehicles/`. Mutations require the loaded listing `revision` and return the updated owner listing. Browser writes use cookies plus fresh CSRF; mobile uses bearer tokens. Never automatically retry writes after an uncertain response.

| Method/path | Purpose |
| --- | --- |
| `POST mine/{listing_id}/photos/` | Multipart `photo` file and `revision`; one image |
| `POST mine/{listing_id}/photos/{photo_id}/cover/` | JSON `{"revision": N}`; choose cover |
| `POST mine/{listing_id}/photos/{photo_id}/delete/` | JSON `{"revision": N}`; delete subject to minimum |
| `GET mine/{listing_id}/photos/{photo_id}/content/` | Private owner image |
| `GET {listing_id}/photos/{photo_id}/content/` | Image of a currently public listing |

`GET options/` includes `photo_policy`. Listing responses include photo IDs, image URLs, dimensions, size and cover flag; owner responses add `required_photo_count`. Admin actions require explicit POST confirmation with current revision.

## Automated verification

```sh
make test
make web-check
make web-vehicle-test
make web-build
```

Backend checks cover decoding, orientation/metadata, permissions, visibility, count/minimum, PostgreSQL concurrency and cleanup. Web integration performs real upload/read/delete through Next and SeaweedFS, removing only uniquely created fixtures. If a constrained local environment blocks Turbopack's compiler port, use Next's supported alternative: `cd frontend/apps/web && npm run build -- --webpack`.
