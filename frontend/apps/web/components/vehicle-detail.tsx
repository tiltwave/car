"use client";

import Link from "next/link";
import { useCallback, useRef, useState } from "react";
import { ApiError } from "@carsharing/api-client";
import type { VehicleAction } from "@carsharing/api-client/vehicles";
import { listingExplanation, vehicleError, vehicles } from "../lib/vehicles";
import { OwnerShell } from "./owner-shell";
import { OwnerResourceState, useOwnerResource } from "./owner-resource";
import { VehiclePrices, VehicleStatus } from "./vehicle-summary";
import { VehiclePhotos } from "./vehicle-photos";
import { VehicleFacts } from "./vehicle-facts";
import { FormError } from "./auth-feedback";
import { Button, Card } from "./ui";

export function VehicleDetail({ id }: { id: string }) {
  const loader = useCallback(async () => {
    const [car, options] = await Promise.all([vehicles.get(id), vehicles.options()]);
    return { car, options };
  }, [id]);
  const resource = useOwnerResource(loader, false);
  const [photoBusy, setPhotoBusy] = useState(false);
  const [busy, setBusy] = useState(false);
  const lock = useRef(false);
  const [error, setError] = useState<unknown>(null);
  const [message, setMessage] = useState("");
  const car = resource.data?.car;
  async function action(kind: VehicleAction) {
    if (!car || lock.current || photoBusy) return;
    lock.current = true; setBusy(true); setError(null); setMessage("");
    try {
      const updated = await vehicles.action(car.id, kind, car.revision);
      resource.setData({ car: updated, options: resource.data!.options });
      setMessage(kind === "submit" ? "Submitted for admin review. Your car is not public yet." :
        kind === "pause" ? "Listing paused. It is hidden from renters." : "Listing resumed. It is visible to renters again.");
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 401) resource.fail(failure);
      else setError(failure);
    } finally { lock.current = false; setBusy(false); }
  }
  return <OwnerShell title={car ? `${car.make} ${car.model}` : "Manage car"} description={car ? `${car.model_year} · ${car.city} · ${car.neighborhood}` : undefined}
    action={<Link href="/my-cars" className="button button-secondary">Back to My cars</Link>}>
    {!car || !resource.data ? <OwnerResourceState error={resource.error} loading={resource.loading} retry={() => void resource.reload()} /> :
      <div className="grid items-start gap-6 lg:grid-cols-[1.5fr_1fr]">
        <Card className="grid min-w-0 gap-7 border border-border">
          <div className="flex flex-wrap items-center justify-between gap-4"><h2 className="text-xl font-semibold">Car details</h2>
            {car.status !== "suspended" && <Link href={`/my-cars/${car.id}/edit`} className="button button-secondary">Edit car</Link>}</div>
          <VehiclePhotos key={`${resource.accountId}-${car.id}`} car={car} policy={resource.data.options.photo_policy}
            disabled={busy || resource.loading} onBusy={setPhotoBusy} onAuthError={resource.fail}
            onChange={(updated) => resource.setData({ car: updated, options: resource.data!.options })} />
          <VehicleFacts car={car} options={resource.data.options} />
          <div className="border-t border-border pt-6"><h3 className="mb-4 font-semibold">Daily prices · ETB</h3><VehiclePrices car={car} /></div>
        </Card>
        <Card className="grid min-w-0 gap-5 border border-border">
          <h2 className="text-xl font-semibold">Listing status</h2><VehicleStatus car={car} />
          <p className="text-muted">{listingExplanation(car)}</p>
          <Link href={`/my-cars/${car.id}/availability`} className="button button-secondary">Availability</Link>
          {car.is_paused && car.status !== "approved" && <p className="text-sm text-muted">This car is also paused. After approval, you’ll need to resume it before renters can see it.</p>}
          {car.review_note && <div className="rounded-xl bg-band p-4"><h3 className="text-sm font-semibold">Admin note</h3><p className="mt-2 text-sm whitespace-pre-wrap break-words">{car.review_note}</p></div>}
          <FormError message={error ? vehicleError(error) : ""} />
          {message && <p role="status" className="rounded-xl bg-success-surface p-4 text-sm text-success">{message}</p>}
          <fieldset className="grid gap-3" aria-busy={busy || photoBusy} disabled={photoBusy}>
            {(car.status === "draft" || car.status === "rejected") && <Button disabled={busy || resource.loading || !!error} onClick={() => void action("submit")}>{busy ? "Updating…" : "Submit for review"}</Button>}
            {!car.is_paused && <Button variant="secondary" disabled={busy || resource.loading || !!error} onClick={() => void action("pause")}>{busy ? "Updating…" : "Pause listing"}</Button>}
            {car.status === "approved" && car.is_paused && <Button disabled={busy || resource.loading || !!error} onClick={() => void action("resume")}>{busy ? "Updating…" : "Resume listing"}</Button>}
            <Button variant="quiet" disabled={busy || resource.loading} onClick={() => { setError(null); setMessage(""); void resource.reload(); }}>{resource.loading ? "Refreshing…" : "Refresh status"}</Button>
          </fieldset>
          <p className="border-t border-border pt-4 text-sm text-muted">To go public, this car needs admin approval, a price for each offered option, and at least {car.required_photo_count} photo{car.required_photo_count === 1 ? "" : "s"}.</p>
        </Card>
      </div>}
  </OwnerShell>;
}
