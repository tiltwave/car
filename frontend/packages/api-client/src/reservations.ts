import type { components } from "./schema.d.ts";
import type { Transport } from "./accounts.ts";

type Schemas = components["schemas"];
export type Reservation = Schemas["Reservation"];
export type ReservationRequest = Schemas["Request"];
export type ReservationList = Schemas["ReservationList"];
export function createReservationApi(request: Transport) {
  return {
    list: (page = 1) => request<ReservationList>(`?page=${page}`, "GET"),
    get: (id: string) => request<Reservation>(`${encodeURIComponent(id)}/`, "GET"),
    create: (data: ReservationRequest) => request<Reservation>("", "POST", data),
    cancel: (id: string, data: Schemas["Cancel"]) => request<Reservation>(`${encodeURIComponent(id)}/cancel/`, "POST", data),
  };
}
