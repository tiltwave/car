import { createReservationApi, type Reservation } from "@carsharing/api-client/reservations";
import { createWebTransport } from "./accounts";

export const reservations = createReservationApi(createWebTransport(fetch, "reservations"));
export function reservationStatus(row: Reservation): string {
  return { pending: "Pending admin approval", approved: "Confirmed", canceled: "Canceled", declined: "Declined", completed: "Returned" }[row.status];
}
export { handoverTime } from "./reservation-notices";
