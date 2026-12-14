"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError } from "@carsharing/api-client";
import type { PublicVehicle, RentalSummary, VehicleOptions } from "@carsharing/api-client/vehicles";
import { vehicles } from "../lib/vehicles";
import { readSearchQuery, totalPrice } from "../lib/search-form";
import { rentalQuery, resultsHref } from "../lib/public-navigation";
import { Button, Card } from "./ui";

export function PublicCarDetail({ car, options, context }: { car: PublicVehicle; options: VehicleOptions; context: string }) {
  const [photoIndex, setPhotoIndex] = useState(0);
  const [summary, setSummary] = useState<RentalSummary | null>(null);
  const [error, setError] = useState("");
  const [hidden, setHidden] = useState(false);
  const [retry, setRetry] = useState(0);
  useEffect(() => {
    let current = true;
    setSummary(null); setError(""); setHidden(false);
    vehicles.rentalSummary(car.id, rentalQuery(readSearchQuery(new URLSearchParams(context)))).then(value => {
      if (current) setSummary(value);
    }).catch(failure => {
      if (!current) return;
      if (failure instanceof ApiError && failure.status === 404) {
        setHidden(true); setError("This car is no longer available. Please return to search results.");
      } else if (failure instanceof ApiError && failure.status === 400) {
        setError("These rental dates or options are no longer valid. Return to search results to update them.");
      } else setError("Unable to load the rental summary. Please try again.");
    });
    return () => { current = false; };
  }, [car.id, context, retry]);

  const back = resultsHref(context);
  const title = `${car.make} ${car.model}`;
  const photo = car.photos[photoIndex] || car.photos[0];
  const label = (choices: { value: string; label: string }[], value: string) => choices.find(choice => choice.value === value)?.label || value;
  if (hidden) return <Card><p role="alert">{error}</p><Link className="button button-secondary mt-4" href={back}>Back to results</Link></Card>;
  return <>
    <Link href={back} className="mb-4 inline-flex min-h-11 items-center text-link">← Back to results</Link>
    <h1 className="text-3xl font-semibold tracking-tight break-words sm:text-4xl">{title} <span className="text-muted">({car.model_year})</span></h1>
    <p className="mt-2 mb-6 text-muted">{car.neighborhood} · {car.city}</p>
    <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,1.4fr)_minmax(0,1fr)]">
      <section aria-label="Car photos" className="min-w-0">
        {photo ? <>
          <a href={photo.url.replace(/\/$/, "")} target="_blank" rel="noopener" aria-label={`Open ${title} photo ${photoIndex + 1} full size`} className="block overflow-hidden rounded-card border border-border bg-card">
            <img src={photo.url.replace(/\/$/, "")} width={photo.width} height={photo.height} alt={`${title}, photo ${photoIndex + 1}`} className="aspect-[4/3] w-full object-contain" />
          </a>
          <div className="mt-3 flex flex-wrap gap-2" aria-label="Choose a car photo">
            {car.photos.map((item, index) => <button key={item.id} onClick={() => setPhotoIndex(index)} aria-label={`Show photo ${index + 1}`} aria-pressed={index === photoIndex}
              className={`min-h-11 w-16 overflow-hidden rounded-xl border-2 sm:w-20 ${index === photoIndex ? "border-primary" : "border-border"}`}>
              <img src={item.url.replace(/\/$/, "")} width={item.width} height={item.height} alt="" loading="lazy" className="aspect-[4/3] w-full object-cover" />
            </button>)}
          </div>
          <p className="mt-2 text-sm text-muted" role="status">Photo {photoIndex + 1} of {car.photos.length}</p>
        </> : <Card>Photos are currently unavailable.</Card>}
        {summary?.available ? <Link href={`/reserve/${car.id}${context ? `?${context}` : ""}`} className="button button-primary mt-5 w-full">Make reservation</Link> : <Button disabled className="mt-5 w-full">Make reservation</Button>}
        <p className="mt-2 text-center text-sm text-muted">Review your total and send a request for admin approval.</p>
      </section>
      <Card className="border border-border lg:col-start-2 lg:row-span-2">
        <h2 className="text-xl font-semibold">Your rental</h2>
        {!summary && !error && <p className="mt-4 text-muted" role="status">Loading rental summary…</p>}
        {error && <div className="mt-4"><p role="alert" className="text-error">{error}</p><Button variant="secondary" className="mt-3" onClick={() => setRetry(retry + 1)}>Try again</Button></div>}
        {summary && <>
          <dl className="mt-5 grid gap-5">
            <div><dt className="text-sm text-muted">Pickup</dt><dd className="mt-1 font-medium"><time dateTime={`${summary.rental.pickup_date}T${summary.rental.pickup_time}:00+03:00`}>{summary.rental.pickup_date} · {summary.rental.pickup_time}</time></dd></div>
            <div><dt className="text-sm text-muted">Return</dt><dd className="mt-1 font-medium"><time dateTime={`${summary.rental.return_date}T${summary.rental.return_time}:00+03:00`}>{summary.rental.return_date} · {summary.rental.return_time}</time></dd></div>
            <div><dt className="text-sm text-muted">Duration</dt><dd className="mt-1 font-medium">{summary.rental.days} {summary.rental.days === 1 ? "day" : "days"}</dd></div>
          </dl>
          <p className="mt-4 text-sm text-muted">Rentals are in 24-hour periods. Ethiopia time.</p>
          <div className="mt-6 grid gap-4 border-t border-border pt-6">
            {summary.total_without_driver !== null && <div><p className="text-sm text-muted">Without driver · Total rental cost</p><p className="mt-1 text-2xl font-semibold">{totalPrice(summary.total_without_driver)}</p></div>}
            {summary.total_with_driver !== null && <div><p className="text-sm text-muted">With driver · Total rental cost</p><p className="mt-1 text-2xl font-semibold">{totalPrice(summary.total_with_driver)}</p></div>}
            {!summary.available && <p role="status">This car does not match your selected dates and driver option. Try another search.</p>}
          </div>
          {!summary.reservation_checks_integrated && <p className="mt-5 text-sm text-muted">Schedule and price preview only. Reservation checks are not connected yet.</p>}
        </>}
        <Link href={back} className="mt-5 inline-flex min-h-11 items-center text-link underline">Change dates in search</Link>
      </Card>
      <Card className="border border-border lg:col-start-1">
        <h2 className="text-xl font-semibold">About this car</h2>
        <dl className="mt-5 grid grid-cols-2 gap-5">
          {[["Type", label(options.categories, car.category)], ["Seats", car.seats], ["Transmission", label(options.transmissions, car.transmission)], ["Fuel", label(options.fuel_types, car.fuel_type)], ["Condition", label(options.conditions, car.condition)], ["Model year", car.model_year]].map(([key, value]) => <div key={key}><dt className="text-sm text-muted">{key}</dt><dd className="mt-1 font-medium">{value}</dd></div>)}
        </dl>
        <div className="mt-6 border-t border-border pt-5"><p className="text-sm text-muted">Listed by</p><Link href={`/owners/${car.owner.id}${context ? `?${context}` : ""}`} className="inline-flex min-h-11 items-center text-link underline">{car.owner.name} · View owner profile</Link></div>
      </Card>
    </div>
  </>;
}
