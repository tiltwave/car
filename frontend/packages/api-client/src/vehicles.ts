import type { components, operations } from "./schema.d.ts";
import type { Transport } from "./accounts.ts";

type Schemas = components["schemas"];
export type Vehicle = Schemas["OwnerListing"];
export type VehicleInput = Schemas["ListingCreate"];
export type VehicleUpdate = Schemas["PatchedListingUpdate"];
export type VehiclePage = Schemas["PaginatedOwnerListingList"];
export type VehicleOptions = Schemas["ListingOptions"];
export type PriceSuggestion = Schemas["Suggestion"];
export type SuggestionInput = Schemas["SuggestionRequest"];
export type VehicleAction = "submit" | "pause" | "resume";
export type VehiclePhoto = Vehicle["photos"][number];
export type VehicleAvailability = Schemas["OwnerAvailability"];
export type AvailabilityUpdate = Schemas["AvailabilityUpdate"];
export type AvailabilityCheck = Schemas["AvailabilityCheck"];
export type AvailabilityResult = Schemas["AvailabilityResult"];
export type SearchOptions = Schemas["SearchOptions"];
export type SearchResult = Schemas["SearchResult"];
export type SearchItem = Schemas["SearchItem"];
export type PublicVehicle = Schemas["PublicListing"];
export type PublicVehiclePage = Schemas["PaginatedPublicListingList"];
export type RentalSummary = Schemas["RentalSummary"];
export type RentalQuery = NonNullable<operations["vehicles_rental_summary_retrieve"]["parameters"]["query"]>;
export type SearchQuery = NonNullable<operations["vehicles_search_retrieve"]["parameters"]["query"]>;

export function searchQueryString(data: SearchQuery): string {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(data)) {
    if (value !== undefined && value !== null && String(value) !== "") params.set(key, String(value));
  }
  return params.toString();
}

// Platform-independent operations. Pagination stays on our API, never follows an
// absolute backend URL (which may name a container or a different origin).
export function createVehicleApi(request: Transport) {
  const detail = (id: string) => `mine/${encodeURIComponent(id)}/`;
  return {
    publicGet: (id: string) => request<PublicVehicle>(`${encodeURIComponent(id)}/`, "GET"),
    ownerListings: (id: string, page = 1) => request<PublicVehiclePage>(`owners/${encodeURIComponent(id)}/?page=${Math.max(1, Math.trunc(page))}`, "GET"),
    rentalSummary: (id: string, query: RentalQuery = {}) => request<RentalSummary>(`${encodeURIComponent(id)}/rental-summary/?${searchQueryString(query)}`, "GET"),
    search: (query: SearchQuery = {}) => request<SearchResult>(`search/?${searchQueryString(query)}`, "GET"),
    searchOptions: () => request<SearchOptions>("search/options/", "GET"),
    list: (page = 1) => request<VehiclePage>(`mine/?page=${Math.max(1, Math.trunc(page))}`, "GET"),
    get: (id: string) => request<Vehicle>(detail(id), "GET"),
    create: (data: VehicleInput) => request<Vehicle>("mine/", "POST", data),
    update: (id: string, data: VehicleUpdate) => request<Vehicle>(detail(id), "PATCH", data),
    action: (id: string, action: VehicleAction, revision: number) => request<Vehicle>(`${detail(id)}${action}/`, "POST", { revision }),
    options: () => request<VehicleOptions>("options/", "GET"),
    availability: (id: string) => request<VehicleAvailability>(`${detail(id)}availability/`, "GET"),
    saveAvailability: (id: string, data: AvailabilityUpdate) => request<VehicleAvailability>(`${detail(id)}availability/`, "PUT", data),
    checkAvailability: (id: string, data: AvailabilityCheck) => request<AvailabilityResult>(`${detail(id)}availability/check/`, "POST", data),
    uploadPhoto: (id: string, body: FormData) => request<Vehicle>(`${detail(id)}photos/`, "POST", body),
    photoAction: (id: string, photoId: string, action: "cover" | "delete", revision: number) =>
      request<Vehicle>(`${detail(id)}photos/${encodeURIComponent(photoId)}/${action}/`, "POST", { revision }),
    suggest: (data: SuggestionInput) => request<PriceSuggestion>("suggested-prices/", "POST", data),
  };
}
