"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "@carsharing/api-client";
import type { AvailabilityResult, Vehicle, VehicleAvailability } from "@carsharing/api-client/vehicles";
import { vehicles, vehicleError } from "../lib/vehicles";
import { availabilityModes, availabilityPayload, calendarMonth, ethiopiaDisplay, ethiopiaInput, weekdayNames } from "../lib/availability-form";
import { OwnerShell } from "./owner-shell";
import { OwnerResourceState, useOwnerResource } from "./owner-resource";
import { FormError } from "./auth-feedback";
import { Button, Card, SelectField, TextField } from "./ui";

export function VehicleAvailabilityScreen({ id }: { id: string }) {
  const loader = useCallback(async () => {
    const [car, availability] = await Promise.all([vehicles.get(id), vehicles.availability(id)]);
    return { car, availability };
  }, [id]);
  const resource = useOwnerResource(loader, false);
  const [notice, setNotice] = useState("");
  return <OwnerShell title="Availability" description="Choose when your car can be rented. All dates and times use Ethiopia local time.">
    {resource.data && notice && <p role="status" className="mb-4 text-success">{notice}</p>}
    {!resource.data ? <OwnerResourceState error={resource.error} loading={resource.loading} retry={() => void resource.reload()} /> :
      <AvailabilityEditor key={`${resource.accountId}-${resource.data.availability.revision}`} car={resource.data.car}
        initial={resource.data.availability} onAuthError={resource.fail} onEdit={() => setNotice("")} onReload={() => { setNotice(""); void resource.reload(); }}
        onSaved={(availability) => { setNotice("Availability saved."); resource.setData({ car: { ...resource.data!.car, revision: availability.revision }, availability }); }} />}
  </OwnerShell>;
}

function AvailabilityEditor({ car, initial, onSaved, onAuthError, onReload, onEdit }: {
  car: Vehicle; initial: VehicleAvailability; onSaved: (value: VehicleAvailability) => void;
  onAuthError: (error: unknown) => void; onReload: () => void; onEdit: () => void;
}) {
  const [value, setValue] = useState(initial);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [uncertain, setUncertain] = useState(false);
  const [result, setResult] = useState<AvailabilityResult | null>(null);
  const [pickup, setPickup] = useState("");
  const [days, setDays] = useState("1");
  const [driver, setDriver] = useState(car.offers_without_driver ? "without" : "with");
  const [month, setMonth] = useState(() => {
    const parts = new Intl.DateTimeFormat("en-CA", { timeZone: "Africa/Addis_Ababa", year: "numeric", month: "2-digit" }).formatToParts(new Date());
    return { year: Number(parts.find((p) => p.type === "year")!.value), month: Number(parts.find((p) => p.type === "month")!.value) - 1 };
  });
  const active = useRef(false);
  const lock = useRef(false);
  const dirty = JSON.stringify(availabilityPayload(value)) !== JSON.stringify(availabilityPayload(initial));
  const disabled = busy || uncertain || car.status === "suspended";
  const calendar = calendarMonth(month.year, month.month);
  const monthLabel = new Intl.DateTimeFormat("en-GB", { month: "long", year: "numeric", timeZone: "UTC" }).format(new Date(Date.UTC(month.year, month.month, 1)));
  useEffect(() => { active.current = true; return () => { active.current = false; }; }, []);
  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => { if (dirty || busy) { event.preventDefault(); event.returnValue = ""; } };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty, busy]);
  function update(changes: Partial<VehicleAvailability>) {
    setValue((old) => ({ ...old, ...changes })); onEdit(); setResult(null);
  }
  function toggleDate(date: string) {
    update({ blocked_dates: value.blocked_dates.includes(date) ? value.blocked_dates.filter((d) => d !== date) : [...value.blocked_dates, date].sort() });
  }
  function changeMonth(offset: number) {
    const date = new Date(Date.UTC(month.year, month.month + offset, 1));
    setMonth({ year: date.getUTCFullYear(), month: date.getUTCMonth() });
  }
  async function save() {
    if (lock.current || disabled) return;
    lock.current = true; setBusy(true); setError("");
    try {
      const latest = await vehicles.saveAvailability(car.id, availabilityPayload(value));
      if (!active.current) return;
      onSaved(latest);
    } catch (failure) {
      if (!active.current) return;
      if (failure instanceof ApiError && failure.status === 401) onAuthError(failure);
      else {
        setError(vehicleError(failure));
        if (!(failure instanceof ApiError) || failure.status === 409 || failure.status >= 500) setUncertain(true);
      }
    } finally { lock.current = false; if (active.current) setBusy(false); }
  }
  async function preview() {
    if (lock.current || dirty || uncertain) return;
    lock.current = true; setBusy(true); setError(""); setResult(null);
    try {
      const checked = await vehicles.checkAvailability(car.id, { pickup_at: ethiopiaInput(pickup), days: Number(days), with_driver: driver === "with" });
      if (active.current) setResult(checked);
    } catch (failure) {
      if (!active.current) return;
      if (failure instanceof ApiError && failure.status === 401) onAuthError(failure);
      else setError(vehicleError(failure));
    } finally { lock.current = false; if (active.current) setBusy(false); }
  }
  return <div className="grid gap-6">
    <div className="flex flex-wrap items-center justify-between gap-3"><h2 className="text-xl font-semibold">{car.make} {car.model} · {car.model_year}</h2>
      <Link href={`/my-cars/${car.id}`} className="button button-secondary" onClick={(event) => { if ((dirty || busy) && !window.confirm("Leave without saving your availability changes?")) event.preventDefault(); }}>Back to car</Link></div>
    <div className="grid items-start gap-6 lg:grid-cols-[1.4fr_1fr]">
      <Card className="grid min-w-0 gap-6 border border-border">
        <h3 className="text-xl font-semibold">When is your car available?</h3>
        {car.status === "suspended" && <p className="text-error">This listing is suspended. Admin must restore it before you can change availability.</p>}
        <form onSubmit={(event) => { event.preventDefault(); void save(); }} className="grid gap-5">
          <fieldset disabled={disabled} className="grid min-w-0 gap-5">
            <legend className="sr-only">Recurring availability and blocked dates</legend>
            <SelectField id="availability-mode" label="Regular availability" value={value.mode}
              onChange={(event) => update({ mode: event.target.value as VehicleAvailability["mode"], weekdays: [] })}>
              {availabilityModes.map((mode) => <option key={mode.value} value={mode.value}>{mode.label}</option>)}
            </SelectField>
            {value.mode === "weekends" && <p className="rounded-xl bg-band p-4 text-sm text-muted">Friday 6 p.m. through Sunday midnight (the start of Monday). Without a driver, return before Sunday 10 p.m. Rentals still use whole 24-hour periods.</p>}
            {value.mode === "selected_days" && <fieldset className="grid gap-3"><legend className="mb-3 text-sm font-medium">Select available weekdays</legend>
              <div className="grid grid-cols-2 gap-3">{weekdayNames.map((day, index) => <label key={day} className="flex items-center gap-2 text-sm"><input type="checkbox" checked={value.weekdays.includes(index)} onChange={() => update({ weekdays: value.weekdays.includes(index) ? value.weekdays.filter((d) => d !== index) : [...value.weekdays, index] })} className="size-5 accent-primary" />{day}</label>)}</div>
            </fieldset>}
            <div className="grid min-w-0 gap-3">
              <h4 className="font-semibold">Block specific dates</h4>
              <p className="text-sm text-muted">Select a date to block it; select it again to unblock. Blocks cover the entire Ethiopia calendar day and override your regular schedule.</p>
              <div className="flex items-center justify-between gap-2"><Button variant="quiet" aria-label="Previous month" onClick={() => changeMonth(-1)}>←</Button><h5 aria-live="polite" className="text-center font-medium">{monthLabel}</h5><Button variant="quiet" aria-label="Next month" onClick={() => changeMonth(1)}>→</Button></div>
              <div className="grid grid-cols-7 gap-1" role="group" aria-label={`Blocked dates for ${monthLabel}`}>
                {weekdayNames.map((name) => <span key={name} className="pb-2 text-center text-xs text-muted" aria-hidden="true">{name.slice(0, 2)}</span>)}
                {Array.from({ length: calendar.offset }, (_, i) => <span key={`blank-${i}`} />)}
                {calendar.dates.map((date) => <button key={date} type="button" aria-pressed={value.blocked_dates.includes(date)} aria-label={`${date}${value.blocked_dates.includes(date) ? ", blocked" : ", not blocked"}`}
                  onClick={() => toggleDate(date)} className={`min-h-10 min-w-0 rounded-lg border text-sm focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-primary ${value.blocked_dates.includes(date) ? "border-primary bg-primary text-on-primary" : "border-border bg-card text-ink"}`}>{Number(date.slice(-2))}</button>)}
              </div>
              <p className="text-sm text-muted">Highlighted dates are blocked. Other dates still follow the selected schedule.</p>
              <details className="rounded-xl bg-band p-3"><summary className="cursor-pointer text-sm font-medium">All blocked dates ({value.blocked_dates.length})</summary>
                {value.blocked_dates.length ? <ul className="mt-3 grid max-h-48 gap-2 overflow-auto">{value.blocked_dates.map((date) => <li key={date} className="flex items-center justify-between gap-3 text-sm"><span>{date}</span><Button variant="quiet" aria-label={`Unblock ${date}`} onClick={() => toggleDate(date)}>Remove</Button></li>)}</ul> : <p className="mt-2 text-sm text-muted">No dates blocked.</p>}
              </details>
            </div>
            <Button type="submit" disabled={!dirty || disabled}>{busy ? "Saving…" : "Save availability"}</Button>
          </fieldset>
        </form>
        <FormError message={error} />
        {dirty && <p className="text-sm text-muted">You have unsaved changes. Other page navigation can discard them.</p>}
        {uncertain && <p className="text-sm text-muted">Your save may have completed, or another session changed the car. Load the latest version before making another change.</p>}
        <Button variant="quiet" disabled={busy} onClick={() => { if (!dirty || window.confirm("Discard unsaved changes and load the latest availability?")) onReload(); }}>Load latest availability</Button>
        <p className="border-t border-border pt-4 text-sm text-muted">Availability changes do not resubmit car details for approval. Approval, photos, pricing and Pause listing still control whether renters can see the car.</p>
      </Card>
      <div className="grid min-w-0 gap-6">
        <Card className="grid gap-3 border border-border"><h3 className="text-xl font-semibold">Preparation time</h3><p><span className="text-3xl font-semibold">{initial.gap_hours}</span> hours after return</p>
          <p className="text-sm text-muted">Set by admin for all cars. The preparation gap may extend beyond your available days. A new rental must also fit your regular schedule.</p></Card>
        <Card className="grid min-w-0 gap-4 border border-border"><h3 className="text-xl font-semibold">Check a rental period</h3>
          <p className="text-sm text-muted">Preview your saved schedule using the backend rules. This does not create a reservation. Real reservation and return checks will be connected in later tasks.</p>
          <form className="grid gap-4" onSubmit={(event) => { event.preventDefault(); void preview(); }}>
            <fieldset disabled={busy} className="grid min-w-0 gap-4">
            <legend className="sr-only">Rental period to check</legend>
            <TextField id="availability-pickup" label="Pickup date and time · Ethiopia" type="datetime-local" required value={pickup} onChange={(event) => { setPickup(event.target.value); setResult(null); }} />
            <TextField id="availability-days" label="Rental days (24 hours each)" type="number" min="1" max="366" step="1" required value={days} onChange={(event) => { setDays(event.target.value); setResult(null); }} />
            <SelectField id="availability-driver" label="Driver option" value={driver} onChange={(event) => { setDriver(event.target.value); setResult(null); }}>
              {car.offers_without_driver && <option value="without">Without driver</option>}{car.offers_with_driver && <option value="with">With driver</option>}
            </SelectField>
            <Button type="submit" variant="secondary" disabled={busy || dirty || uncertain}>Check saved availability</Button>
            {dirty && <p className="text-sm text-muted">Save your schedule before checking it.</p>}
            </fieldset>
          </form>
          {result && <div role="status" className="grid gap-3 rounded-xl bg-band p-4"><h4 className="font-semibold">{result.available ? "Passes current availability checks" : "Not available for this period"}</h4>
            <p className="text-sm">Return: {ethiopiaDisplay(result.return_at)}<br />Preparation ends: {ethiopiaDisplay(result.gap_ends_at)}</p>
            {result.reasons.map((reason) => <p key={reason.code} className="text-sm text-error">{reason.message}</p>)}
            {result.warnings.map((warning) => <p key={warning.code} className="text-sm text-muted">{warning.message}</p>)}
            {!result.reservation_checks_integrated && <p className="text-sm text-muted">Preview only: existing-reservation checks are not connected yet. Preparation ending does not override your schedule or blocked dates.</p>}
          </div>}
        </Card>
      </div>
    </div>
  </div>;
}
