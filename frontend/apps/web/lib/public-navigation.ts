import type { RentalQuery, SearchQuery } from "@carsharing/api-client/vehicles";
import { readSearchQuery } from "./search-form.ts";

// Carry only supported search fields, never an arbitrary return URL or account data.
export function searchContext(params: URLSearchParams): string {
  return new URLSearchParams(Object.entries(readSearchQuery(params)).map(([key, value]) => [key, String(value)])).toString();
}

export function publicCarHref(id: string, context: string): string {
  const query = searchContext(new URLSearchParams(context));
  return `/cars/${encodeURIComponent(id)}${query ? `?${query}` : ""}`;
}

export function resultsHref(context: string): string {
  const query = searchContext(new URLSearchParams(context));
  return `/search${query ? `?${query}` : ""}`;
}

export function rentalQuery(query: SearchQuery): RentalQuery {
  return { pickup_date: query.pickup_date, pickup_time: query.pickup_time, return_date: query.return_date, driver: query.driver };
}

export function paramsFromRecord(record: Record<string, string | string[] | undefined>): URLSearchParams {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(record)) if (typeof value === "string") params.set(key, value);
  return params;
}
