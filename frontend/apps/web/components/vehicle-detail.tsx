"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { vehicles } from "../lib/vehicles";
import { OwnerShell } from "./owner-shell";
import { OwnerResourceState, useOwnerResource } from "./owner-resource";
import { VehiclePrices } from "./vehicle-summary";
import { VehiclePhotos } from "./vehicle-photos";
import { VehicleFacts } from "./vehicle-facts";
import { Card } from "./ui";
import { VehicleManageMenu } from "./vehicle-manage-menu";
import { VehicleListingInformation } from "./vehicle-listing-information";

export function VehicleDetail({ id }: { id: string }) {
  const loader = useCallback(async () => {
    const [car, options] = await Promise.all([vehicles.get(id), vehicles.options()]);
    return { car, options };
  }, [id]);
  const resource = useOwnerResource(loader, false);
  const [photoBusy, setPhotoBusy] = useState(false);
  const [busy, setBusy] = useState(false);
  const car = resource.data?.car;
  const loadedId = car?.id;
  useEffect(() => {
    if (!loadedId) return;
    // Owner data arrives after navigation, so honor the photo fragment after it loads.
    const revealPhotos = () => {
      if (window.location.hash !== "#car-photos") return;
      const photos = document.getElementById("car-photos");
      photos?.scrollIntoView({ block: "start" }); photos?.focus({ preventScroll: true });
    };
    revealPhotos(); window.addEventListener("hashchange", revealPhotos);
    return () => window.removeEventListener("hashchange", revealPhotos);
  }, [loadedId]);
  return <OwnerShell title={car ? `${car.make} ${car.model}` : "Manage car"} description={car ? `${car.model_year} · ${car.city} · ${car.neighborhood}` : undefined}
    action={<Link href="/my-cars" className="button button-secondary">Back to My cars</Link>}>
    {!car || !resource.data ? <OwnerResourceState error={resource.error} loading={resource.loading} retry={() => void resource.reload()} /> :
      <div className="grid items-start gap-6 lg:grid-cols-[1.5fr_1fr]">
        <Card className="grid min-w-0 gap-7 border border-border">
          <div className="relative z-20 grid min-w-0 grid-cols-[minmax(0,1fr)_auto] items-center gap-x-3">
            <h2 className="min-w-0 text-xl font-semibold">Car details</h2>
            <VehicleManageMenu key={`${resource.accountId}-${car.id}`} car={car} placement="card-header"
              disabled={photoBusy || resource.loading} onBusy={setBusy} onAuthError={resource.fail}
              onChange={(updated) => resource.setData((previous) => previous ? { ...previous, car: updated } : null)} />
          </div>
          <VehiclePhotos key={`${resource.accountId}-${car.id}`} car={car} policy={resource.data.options.photo_policy}
            disabled={busy || resource.loading} onBusy={setPhotoBusy} onAuthError={resource.fail}
            onChange={(updated) => resource.setData({ car: updated, options: resource.data!.options })} />
          <VehicleFacts car={car} options={resource.data.options} />
          <div className="border-t border-border pt-6"><h3 className="mb-4 font-semibold">Daily prices · ETB</h3><VehiclePrices car={car} /></div>
        </Card>
        <VehicleListingInformation car={car} />
      </div>}
  </OwnerShell>;
}
