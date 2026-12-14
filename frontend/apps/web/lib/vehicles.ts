import { ApiError } from "@carsharing/api-client";
import { createVehicleApi, type Vehicle } from "@carsharing/api-client/vehicles";
import { createWebTransport, errorMessage } from "./accounts.ts";

export const vehicles = createVehicleApi(createWebTransport(fetch, "vehicles"));

export function vehicleError(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.status === 401) return "Please sign in again to manage your cars.";
    if (error.status === 403) return error.fields.detail || "This action is not allowed. Check your sign-in and cookies, then try again.";
    if (error.status === 404) return "This car is not available in your account.";
    if (error.status === 409) return "This car changed in another tab or was updated by an administrator. Load the latest version before making more changes.";
  }
  return errorMessage(error);
}

export const statusLabels: Record<Vehicle["status"], string> = {
  draft: "Draft", pending: "Pending review", approved: "Approved", rejected: "Rejected", suspended: "Suspended",
};

export function listingExplanation(car: Vehicle): string {
  if (car.status === "suspended") return "An administrator must restore this listing before you can edit it.";
  if (car.status === "rejected") return "Review the administrator’s note, update your car and submit it again.";
  if (car.status === "draft") return "Only you can see this draft. Submit it when you’re ready for admin review.";
  if (car.status === "pending") return "Your listing is hidden from renters while an administrator reviews it.";
  if (car.photos && car.photos.length < car.required_photo_count) return `Your listing is hidden until you add at least ${car.required_photo_count} photo(s). Its approval is preserved.`;
  if (car.is_paused) return "Your listing is approved but paused. Resume it to make it visible to renters.";
  if (car.publication && !car.publication.is_public) return "Your listing is approved but hidden from renters. Check the outstanding requirements below.";
  return "Your listing is approved and visible to renters. Editing it will require another review.";
}

export function dailyPrice(value: string | null | undefined): string {
  if (value == null || value === "") return "Admin to set price";
  return `${new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(Number(value))} ETB / day`;
}
