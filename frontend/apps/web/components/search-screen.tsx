"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { ApiError } from "@carsharing/api-client";
import { searchQueryString, type SearchQuery, type SearchOptions, type SearchResult, type SearchItem } from "@carsharing/api-client/vehicles";
import { vehicles } from "../lib/vehicles";
import { publicCarHref } from "../lib/public-navigation";
import { clearFilters, filterGroups, readSearchQuery, resolvedQuery, totalPrice, type FilterGroup } from "../lib/search-form";
import { Button, Card, SelectField, TextField } from "./ui";
import { FormError } from "./auth-feedback";

const groupLabels = { price: "Total price", type: "Vehicle type", driver: "Driver", more: "More filters" };
const filterButtonLabels = { price: "Price", type: "Type", driver: "Driver", more: "More filters" };
const driverChoices = [{ value: "any", label: "Any" }, { value: "with_driver", label: "With driver" }, { value: "without_driver", label: "Without driver" }];

export function SearchScreen({ results = false }: { results?: boolean }) {
  const router = useRouter();
  const params = useSearchParams();
  const queryText = params.toString();
  const [options, setOptions] = useState<SearchOptions | null>(null);
  const [found, setFound] = useState<SearchResult | null>(null);
  const [form, setForm] = useState<SearchQuery>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [retry, setRetry] = useState(0);
  const [group, setGroup] = useState<FilterGroup | null>(null);
  const [draft, setDraft] = useState<SearchQuery>({});
  const dialog = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    let current = true;
    setLoading(true); setError(""); setFound(null);
    const query = readSearchQuery(new URLSearchParams(queryText));
    const choicesRequest = vehicles.searchOptions().then(choices => {
      if (current) { setOptions(choices); setForm(resolvedQuery(query, choices.defaults)); }
      return choices;
    });
    Promise.all([choicesRequest, results ? vehicles.search(query) : Promise.resolve(null)]).then(([choices, response]) => {
      if (!current) return;
      setOptions(choices); setFound(response);
      setForm(resolvedQuery(query, response?.search || choices.defaults));
    }).catch(failure => {
      if (!current) return;
      setError(failure instanceof ApiError ? Object.entries(failure.fields).map(([key, value]) => `${key.replaceAll("_", " ")}: ${value}`).join(" ") || "Unable to search. Please try again." : String(failure.message || failure));
    }).finally(() => { if (current) setLoading(false); });
    return () => { current = false; };
  }, [queryText, results, retry]);
  useEffect(() => {
    if (group && !dialog.current?.open) dialog.current?.showModal();
    if (!group && dialog.current?.open) dialog.current.close();
  }, [group]);
  function go(query: SearchQuery) {
    setGroup(null);
    router.push(`/search?${searchQueryString(query)}`);
  }
  function choice(key: "driver" | "transmission", label: string, choices: { value: string; label: string }[]) {
    return <SelectField id={`filter-${key}`} label={label} value={draft[key] || (key === "driver" ? "any" : "")}
      onChange={event => setDraft({ ...draft, [key]: event.target.value || undefined })}>
      {key !== "driver" && <option value="">Any</option>}{choices.map(c => <option key={c.value} value={c.value}>{c.label}</option>)}
    </SelectField>;
  }
  function multi(key: "categories" | "fuel_types" | "conditions", label: string, choices: { value: string; label: string }[]) {
    const selected = (draft[key] || "").split(",").filter(Boolean);
    return <fieldset><legend className="mb-3 font-medium">{label}</legend><div className="flex flex-wrap gap-3">
      {choices.map(c => <label key={c.value} className={`flex min-h-11 cursor-pointer items-center gap-2 rounded-xl border px-4 py-3 ${selected.includes(c.value) ? "border-primary bg-accent text-on-accent" : "border-border"}`}>
        <input type="checkbox" checked={selected.includes(c.value)} className="h-4 w-4 accent-primary" onChange={event => {
          const next = event.target.checked ? [...selected, c.value] : selected.filter(v => v !== c.value);
          setDraft({ ...draft, [key]: next.join(",") || undefined });
        }} />{c.label}</label>)}
    </div></fieldset>;
  }
  return <div className="flex-1 bg-band">
    <main id="main" className={`mx-auto max-w-6xl px-5 py-8 sm:px-8 ${results ? "" : "sm:py-20"}`}>
      <div className={results ? "sr-only" : "mx-auto mb-10 max-w-2xl text-center"}>
        {!results && <p className="mb-4 text-sm font-medium tracking-widest text-muted uppercase">Car sharing · Addis Ababa</p>}
        <h1 className={`${results ? "text-3xl" : "text-4xl sm:text-5xl"} font-semibold tracking-tight`}>{results ? "Search results" : "Your next journey starts here."}</h1>
        {!results && <p className="mt-4 text-lg text-muted">Choose your neighborhood and dates. Find a car that fits.</p>}
      </div>
      <Card className={`border border-border ${results ? "" : "mx-auto max-w-3xl"}`}>
        <form onSubmit={event => { event.preventDefault(); go({ ...form, page: 1 }); }} className={`grid gap-4 ${results ? "search-results-form" : ""}`}>
          <SelectField id="search-neighborhood" label="Neighborhood" value={form.neighborhood ?? ""} disabled={!options || loading}
            onChange={event => setForm({ ...form, neighborhood: event.target.value ? Number(event.target.value) : undefined })}>
            <option value="">{options?.neighborhoods.length ? "Default neighborhood" : "All neighborhoods"}</option>
            {options?.neighborhoods.map(n => <option key={n.id} value={n.id}>{n.name}</option>)}
          </SelectField>
          <div className={results ? "search-results-dates" : "grid gap-4 md:grid-cols-2"}>
            <fieldset className="min-w-0"><legend className="mb-2 text-sm font-medium">Pickup</legend><div className={results ? "grid min-w-0" : "grid min-w-0 gap-2 min-[480px]:grid-cols-[minmax(0,1fr)_7rem]"}>
              <input aria-label="Pickup date" className="text-field" type="date" value={form.pickup_date || ""} onChange={event => setForm({ ...form, pickup_date: event.target.value || undefined })} />
              <input aria-label="Pickup time" className="text-field" type="time" value={form.pickup_time || "09:00"} onChange={event => setForm({ ...form, pickup_time: event.target.value || undefined })} />
            </div></fieldset>
            <fieldset className="min-w-0"><legend className="mb-2 text-sm font-medium">Return</legend><div className={results ? "grid min-w-0" : "grid min-w-0 gap-2 min-[480px]:grid-cols-[minmax(0,1fr)_7rem]"}>
              <input aria-label="Return date" className="text-field" type="date" value={form.return_date || ""} onChange={event => setForm({ ...form, return_date: event.target.value || undefined })} />
              <input aria-label="Return time, matches pickup" className="text-field bg-band" type="time" value={form.pickup_time || "09:00"} readOnly />
            </div></fieldset>
          </div>
          <p className={`text-sm text-muted ${results ? "search-results-note" : ""}`}>Rentals are in 24-hour periods. <span className="whitespace-nowrap">Ethiopia time.</span></p>
          <Button className={results ? "search-results-submit" : ""} type="submit" disabled={loading || !options}>{loading ? "Loading…" : "Search"}</Button>
        </form>
      </Card>
      <div className="mt-5"><FormError message={error} />{error && <Button className="mt-3" variant="secondary" onClick={() => setRetry(retry + 1)}>Try again</Button>}</div>
      {results && options && <>
        <div className="my-6 flex flex-wrap items-center gap-2 md:flex-nowrap" aria-label="Search filters and sorting">
          {(Object.keys(groupLabels) as FilterGroup[]).map(key => <Button key={key} variant="secondary" className="shrink-0 px-3 text-sm" disabled={loading} onClick={() => { setDraft(form); setGroup(key); }}>
            {filterButtonLabels[key]}{filterGroups[key].some(field => form[field] !== undefined && form[field] !== "any") ? " •" : ""}<span className="ml-2" aria-hidden="true">▾</span>
          </Button>)}
          <Button variant="quiet" className="shrink-0 px-3 text-sm" disabled={loading} onClick={() => go(clearFilters(form))}>Reset</Button>
          <div className="w-fit max-w-full shrink-0 min-[480px]:ml-auto [&_label]:sr-only [&_select]:min-h-11 [&_select]:w-auto [&_select]:py-2 [&_select]:text-sm">
            <SelectField id="search-sort" label="Sort by" value={form.sort || "recommended"} disabled={loading} onChange={event => go({ ...form, page: 1, sort: event.target.value as SearchQuery["sort"] })}>
              <option value="recommended">Recommended</option><option value="price">Total price</option><option value="newest">Newest year</option>
            </SelectField>
          </div>
        </div>
        <p className="mb-5" role="status" aria-live="polite">{loading ? "Searching…" : found ? `${found.count} ${found.count === 1 ? "car" : "cars"} · ${found.search.days} ${found.search.days === 1 ? "day" : "days"}` : ""}</p>
        {found && !found.reservation_checks_integrated && <p className="mb-5 text-sm text-muted">Results match listing schedules. Booking and reservation checks are not connected yet.</p>}
        {found?.count === 0 && <Card><h2 className="text-xl font-semibold">No cars match this search</h2><p className="mt-2 text-muted">Try different dates or remove a filter.</p><Button className="mt-4" variant="secondary" onClick={() => go(clearFilters(form))}>Clear filters</Button></Card>}
        <div className="grid gap-5">{found?.results.map(row => <SearchCar key={row.car.id} row={row} options={options} context={searchQueryString(resolvedQuery(readSearchQuery(new URLSearchParams(queryText)), found.search))} />)}</div>
        {found && found.count > found.page_size && <nav aria-label="Search pages" className="mt-8 flex flex-wrap items-center justify-center gap-4">
          <Button variant="secondary" disabled={loading || found.page <= 1} onClick={() => go({ ...form, page: found.page - 1 })}>Previous</Button>
          <span>Page {found.page} of {Math.ceil(found.count / found.page_size)}</span>
          <Button variant="secondary" disabled={loading || found.page * found.page_size >= found.count} onClick={() => go({ ...form, page: found.page + 1 })}>Next</Button>
        </nav>}
      </>}
    </main>
    <footer className="mx-auto flex max-w-6xl flex-wrap justify-between gap-3 px-5 py-6 text-sm text-muted sm:px-8"><span>Car Sharing · Ethiopia</span><Link href="/design/themes" className="text-link underline">Design themes</Link></footer>
    <dialog ref={dialog} aria-labelledby="search-filter-title" onCancel={() => setGroup(null)} onClose={() => setGroup(null)} className="m-auto max-h-[90svh] w-[calc(100%-2rem)] max-w-xl overflow-y-auto rounded-card border border-border bg-canvas p-5 text-ink backdrop:bg-inverse/40 sm:p-8">
      <form onSubmit={event => { event.preventDefault(); go({ ...draft, page: 1 }); }}>
        <div className="mb-6 flex items-center justify-between gap-3"><h2 id="search-filter-title" className="text-2xl font-semibold">{group ? groupLabels[group] : "Filters"}</h2><Button variant="quiet" aria-label="Close filters" onClick={() => setGroup(null)}>✕</Button></div>
        <div className="grid gap-6">
          {group === "price" && <><p className="text-sm text-muted">Total rental cost in ETB for your selected dates.</p><TextField id="min-total" label="Minimum total" type="number" min="0" step="0.01" value={draft.min_total || ""} onChange={e => setDraft({ ...draft, min_total: e.target.value || undefined })} /><TextField id="max-total" label="Maximum total" type="number" min="0" step="0.01" value={draft.max_total || ""} onChange={e => setDraft({ ...draft, max_total: e.target.value || undefined })} /></>}
          {group === "type" && options && multi("categories", "Vehicle type", options.categories)}
          {group === "driver" && choice("driver", "Driver option", driverChoices)}
          {group === "more" && options && <>
            <TextField id="min-seats" label="Minimum seats" type="number" min="1" max="99" value={draft.min_seats ?? ""} onChange={e => setDraft({ ...draft, min_seats: e.target.value ? Number(e.target.value) : undefined })} />
            {choice("transmission", "Transmission", options.transmissions)}{multi("fuel_types", "Fuel type", options.fuel_types)}{multi("conditions", "Condition", options.conditions)}
            <TextField id="min-year" label="Minimum model year" type="number" min="1886" max="9999" value={draft.min_year ?? ""} onChange={e => setDraft({ ...draft, min_year: e.target.value ? Number(e.target.value) : undefined })} />
          </>}
        </div>
        <div className="mt-8 flex justify-end gap-3"><Button variant="secondary" onClick={() => setDraft(clearFilters(draft, group || undefined))}>Reset</Button><Button type="submit">Apply</Button></div>
      </form>
    </dialog>
  </div>;
}

function SearchCar({ row, options, context }: { row: SearchItem; options: SearchOptions; context: string }) {
  const car = row.car;
  const href = publicCarHref(car.id, context);
  const label = (choices: { value: string; label: string }[], value: string) => choices.find(c => c.value === value)?.label || value;
  return <article className="overflow-hidden rounded-card border border-border bg-card">
    <div className="grid sm:grid-cols-[minmax(0,1fr)_minmax(0,1.4fr)]">
      {car.photos[0] && <Link href={href} aria-label={`View ${car.make} ${car.model} details`}><img src={car.photos[0].url.replace(/\/$/, "")} width={car.photos[0].width} height={car.photos[0].height} alt={`${car.make} ${car.model}`} className="aspect-[4/3] h-full max-h-80 w-full bg-band object-cover" /></Link>}
      <div className="flex min-w-0 flex-col gap-3 p-5 sm:p-7">
        <h2 className="text-2xl font-semibold break-words"><Link href={href}>{car.make} {car.model} <span className="text-muted">({car.model_year})</span></Link></h2>
        <p className="text-muted break-words">{car.neighborhood} · {car.city}</p>
        <p className="text-sm text-muted">{label(options.categories, car.category)} · {car.seats} seats · {label(options.transmissions, car.transmission)}</p>
        <div className="mt-auto grid gap-2 pt-4">
          {row.total_without_driver !== null && <p><strong>{totalPrice(row.total_without_driver)}</strong> total · Without driver</p>}
          {row.total_with_driver !== null && <p><strong>{totalPrice(row.total_with_driver)}</strong> total · With driver</p>}
        </div>
        <Link href={href} className="flex min-h-11 items-center text-link">View details and photos →</Link>
      </div>
    </div>
  </article>;
}
