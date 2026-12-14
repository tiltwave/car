"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { vehicles } from "../lib/vehicles";
import { OwnerShell } from "./owner-shell";
import { OwnerResourceState, useOwnerResource } from "./owner-resource";
import { VehicleCover, VehiclePrices, VehicleStatus } from "./vehicle-summary";
import { Button, Card } from "./ui";
import { VehicleManageMenu } from "./vehicle-manage-menu";

export function MyCars() {
  const [page, setPage] = useState(1);
  const loader = useCallback(() => vehicles.list(page), [page]);
  const resource = useOwnerResource(loader, false);
  const collection = resource.data;
  return <OwnerShell title="My cars" description="Your cars, prices and listing status. All in one place.">
    {!collection ? <OwnerResourceState error={resource.error} loading={resource.loading} retry={() => page > 1 ? setPage(1) : void resource.reload()} /> : <>
      {collection.count === 0 ? <Card className="grid max-w-2xl gap-4 border border-border py-10 sm:py-14">
        <h2 className="text-2xl font-semibold tracking-tight">Share your first car.</h2>
        <p className="max-w-lg text-muted">Add its details, choose whether it comes with a driver and set your prices—or leave pricing to admin.</p>
        <p className="text-sm text-muted">You can save a draft before submitting it for approval.</p>
        <Link href="/my-cars/new" className="button button-primary mt-2 w-full text-lg sm:w-auto sm:justify-self-start">Add your first car</Link>
      </Card> : <ul className={`grid gap-5 ${collection.count === 1 ? "max-w-2xl" : "md:grid-cols-2 lg:grid-cols-3"}`}>
        {collection.results.map((car) => <li key={`${resource.accountId}-${car.id}`} className="relative min-w-0 focus-within:z-20"><Card className="flex h-full flex-col gap-5 border border-border">
          <div className="grid grid-cols-[minmax(0,1fr)_auto] items-start gap-x-3">
            <h2 className="min-w-0 text-xl font-semibold tracking-tight break-words"><Link href={`/my-cars/${car.id}`} className="hover:text-link">{car.make} {car.model}</Link></h2>
            <div className="col-span-2 row-start-2 mt-2 min-w-0">
              <p className="text-sm text-muted">{car.model_year} · {car.seats} seats</p>
              <p className="mt-2 text-sm break-words text-muted">{car.city} · {car.neighborhood}</p></div>
            <VehicleManageMenu car={car} placement="card-header" disabled={resource.loading} onAuthError={resource.fail}
              onChange={(updated) => resource.setData((previous) => previous ? { ...previous, results: previous.results.map((item) => item.id === updated.id ? updated : item) } : null)} />
          </div>
          <VehicleStatus car={car} />
          <VehicleCover car={car} /><VehiclePrices car={car} />
        </Card></li>)}
      </ul>}
      {(collection.previous || collection.next) && <nav aria-label="Car pages" className="mt-8 flex flex-wrap items-center justify-center gap-4">
        <Button variant="secondary" disabled={!collection.previous || resource.loading} onClick={() => setPage(page - 1)}>Previous</Button>
        <span className="text-sm" aria-live="polite">Page {page}</span>
        <Button variant="secondary" disabled={!collection.next || resource.loading} onClick={() => setPage(page + 1)}>Next</Button>
      </nav>}
    </>}
  </OwnerShell>;
}
