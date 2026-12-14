import type { SearchQuery, SearchOptions } from "@carsharing/api-client/vehicles";

export const filterGroups = {
  price: ["min_total", "max_total"], type: ["categories"], driver: ["driver"],
  more: ["min_seats", "transmission", "fuel_types", "conditions", "min_year"],
} as const;
export type FilterGroup = keyof typeof filterGroups;
const numeric = new Set(["neighborhood", "min_seats", "min_year", "page"]);
export const searchKeys = ["neighborhood", "pickup_date", "pickup_time", "return_date", "sort", "page", ...Object.values(filterGroups).flat()];

export function readSearchQuery(params: URLSearchParams): SearchQuery {
  return Object.fromEntries([...new Set(searchKeys)].filter(key => params.get(key)).map(key => [key,
    numeric.has(key) ? Number(params.get(key)) : params.get(key),
  ])) as SearchQuery;
}

export function resolvedQuery(query: SearchQuery, defaults: SearchOptions["defaults"]): SearchQuery {
  return { ...query, neighborhood: query.neighborhood ?? defaults.neighborhood ?? undefined,
    pickup_date: query.pickup_date || defaults.pickup_date, pickup_time: query.pickup_time || defaults.pickup_time,
    return_date: query.return_date || defaults.return_date };
}

export function clearFilters(query: SearchQuery, group?: FilterGroup): SearchQuery {
  const next = { ...query, page: 1 };
  for (const key of group ? filterGroups[group] : Object.values(filterGroups).flat()) delete next[key];
  return next;
}

export function totalPrice(value: string): string {
  return `${new Intl.NumberFormat("en-US", { maximumFractionDigits: 2 }).format(Number(value))} ETB`;
}
