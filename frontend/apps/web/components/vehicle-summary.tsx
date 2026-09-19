import type { Vehicle } from "@carsharing/api-client/vehicles";
import { dailyPrice, statusLabels } from "../lib/vehicles";

export function VehicleStatus({ car }: { car: Vehicle }) {
  const tone = car.status === "approved" ? "bg-success-surface text-success" :
    car.status === "rejected" || car.status === "suspended" ? "bg-error-surface text-error" : "bg-elevated text-ink";
  return <div className="flex flex-wrap gap-2 text-sm font-medium">
    <span className={`rounded-full px-3 py-1 ${tone}`}>{statusLabels[car.status]}</span>
    {car.is_paused && <span className="rounded-full border border-border px-3 py-1 text-muted">Paused</span>}
  </div>;
}

export function VehiclePrices({ car }: { car: Pick<Vehicle, "offers_with_driver" | "offers_without_driver" | "price_with_driver" | "price_without_driver"> }) {
  return <dl className="grid gap-3 text-sm">
    {car.offers_without_driver && <div><dt className="text-muted">Without a driver</dt><dd className="mt-1 font-medium">{dailyPrice(car.price_without_driver)}</dd></div>}
    {car.offers_with_driver && <div><dt className="text-muted">With a driver</dt><dd className="mt-1 font-medium">{dailyPrice(car.price_with_driver)}</dd></div>}
  </dl>;
}

export function VehicleCover({ car }: { car: Vehicle }) {
  const photo = car.photos.find((item) => item.is_cover) || car.photos[0];
  return photo ? <img src={photo.url.replace(/\/$/, "")} alt={`${car.make} ${car.model} cover`} width={photo.width} height={photo.height} className="aspect-[4/3] w-full rounded-xl bg-band object-cover" /> :
    <div className="flex min-h-32 items-center justify-center rounded-xl bg-band px-5 py-8 text-sm text-muted">No photos yet</div>;
}
