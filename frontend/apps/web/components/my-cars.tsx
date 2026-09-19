"use client";

import Link from "next/link";
import { useCallback, useState } from "react";
import { vehicles } from "../lib/vehicles";
import { OwnerShell } from "./owner-shell";
import { OwnerResourceState, useOwnerResource } from "./owner-resource";
import { VehicleCover, VehiclePrices, VehicleStatus } from "./vehicle-summary";
import { Button, Card } from "./ui";

export function MyCars() {
  const [page, setPage] = useState(1);
  const loader = useCallback(() => vehicles.list(page), [page]);
  const resource = useOwnerResource(loader);
  const collection = resource.data;
  return <OwnerShell title="My cars" description="Your cars, prices and listing status. All in one place."
    action={<Link href="/my-cars/new" className="button button-primary">Add a car</Link>}>
    {!collection ? <OwnerResourceState error={resource.error} loading={resource.loading} retry={() => page > 1 ? setPage(1) : void resource.reload()} /> : <>
      <div className="mb-5 flex flex-wrap items-center justify-between gap-3 text-sm text-muted">
        <p role="status">{collection.count} {collection.count === 1 ? "car" : "cars"}{resource.loading ? " · Updating…" : ""}</p>
        <Button variant="quiet" disabled={resource.loading} onClick={() => void resource.reload()}>Refresh</Button>
      </div>
      {collection.count === 0 ? <Card className="grid max-w-2xl gap-4 border border-border py-10 sm:py-14">
        <h2 className="text-2xl font-semibold tracking-tight">Share your first car.</h2>
        <p className="max-w-lg text-muted">Add its details, choose whether it comes with a driver and set your prices—or leave pricing to admin.</p>
        <p className="text-sm text-muted">You can save a draft before submitting it for approval.</p>
        <Link href="/my-cars/new" className="button button-primary mt-2 justify-self-start">Add your first car</Link>
      </Card> : <ul className="grid gap-5 md:grid-cols-2 lg:grid-cols-3">
        {collection.results.map((car) => <li key={car.id} className="min-w-0"><Card className="flex h-full flex-col gap-5 border border-border">
          <VehicleCover car={car} /><VehicleStatus car={car} />
          <div><h2 className="text-xl font-semibold tracking-tight break-words"><Link href={`/my-cars/${car.id}`} className="hover:text-link">{car.make} {car.model}</Link></h2>
            <p className="mt-1 text-sm text-muted">{car.model_year} · {car.seats} seats</p>
            <p className="mt-2 text-sm break-words text-muted">{car.city} · {car.neighborhood}</p></div>
          <VehiclePrices car={car} />
          <Link href={`/my-cars/${car.id}`} className="button button-secondary mt-auto" aria-label={`Manage ${car.make} ${car.model}`}>Manage car</Link>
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
