import type { Vehicle, VehicleAction } from "@carsharing/api-client/vehicles";

// Presentation only. The existing backend services still authorize every operation.
export function vehicleMenuChoices(car: Vehicle) {
  const base = `/my-cars/${encodeURIComponent(car.id)}`;
  const pages = [
    { label: "Car details", href: base },
    ...(car.status !== "suspended" ? [{ label: "Edit car", href: `${base}/edit` }] : []),
    { label: "Photos", href: `${base}#car-photos` },
    { label: "Availability", href: `${base}/availability` },
  ];
  const actions: { label: string; action: VehicleAction }[] = [];
  if (car.status === "draft" || car.status === "rejected") actions.push({ label: "Submit for review", action: "submit" });
  if (car.status !== "suspended" && !car.is_paused) actions.push({ label: "Pause listing", action: "pause" });
  if (car.status === "approved" && car.is_paused) actions.push({ label: "Resume listing", action: "resume" });
  return { pages, actions };
}

export function vehicleActionMessage(action: VehicleAction | "refresh") {
  if (action === "submit") return "Submitted for admin review. Your car is not public yet.";
  if (action === "pause") return "Listing paused. It is hidden from renters.";
  if (action === "resume") return "Listing resumed. Check Listing information for its visibility.";
  return "Listing status refreshed.";
}
