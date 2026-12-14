"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError } from "@carsharing/api-client";
import type { PriceSuggestion, SearchOptions, Vehicle } from "@carsharing/api-client/vehicles";
import { accounts } from "../lib/accounts";
import { carPayload, carSteps, cityOptions, firstErrorStep, initialCarValues, neighborhoodChoices, selectedCity, type VehicleFormValues } from "../lib/vehicle-form";
import { dailyPrice, vehicleError, vehicles } from "../lib/vehicles";
import { OwnerShell } from "./owner-shell";
import { OwnerResourceState, useOwnerResource } from "./owner-resource";
import { VehicleFacts } from "./vehicle-facts";
import { VehiclePrices } from "./vehicle-summary";
import { FormError } from "./auth-feedback";
import { Button, Card, SelectField, TextField } from "./ui";

export function VehicleEditor({ id }: { id?: string }) {
  const loader = useCallback(async () => {
    const [options, car] = await Promise.all([vehicles.searchOptions(), id ? vehicles.get(id) : Promise.resolve(undefined)]);
    return { options, car };
  }, [id]);
  const resource = useOwnerResource(loader, false);
  return <OwnerShell title={id ? "Edit your car" : "Add a car"} description="Start with the details. You’ll review everything before saving.">
    {!resource.data || !resource.accountId ? <OwnerResourceState error={resource.error} loading={resource.loading} retry={() => void resource.reload()} /> :
      resource.data.car?.status === "suspended" ? <Card className="grid max-w-2xl gap-5 border border-border">
        <h2 className="text-xl font-semibold">This listing is suspended</h2><p>An administrator must restore it before you can edit it.</p>
        <Link href={`/my-cars/${id}`} className="button button-secondary justify-self-start">View listing status</Link>
      </Card> : <CarForm key={`${resource.accountId}:${resource.data.car?.revision ?? "new"}`} car={resource.data.car} options={resource.data.options}
        accountId={resource.accountId} onUnauthorized={resource.fail} reload={() => void resource.reload()} />}
  </OwnerShell>;
}

function CarForm({ car, options, accountId, onUnauthorized, reload }: {
  car?: Vehicle; options: SearchOptions; accountId: string; onUnauthorized: (error: unknown) => void; reload: () => void;
}) {
  const router = useRouter();
  const [values, setValues] = useState(() => initialCarValues(car));
  const [step, setStep] = useState(0);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const saving = useRef(false);
  const saved = useRef(false);
  const [uncertain, setUncertain] = useState(false);
  const [acknowledged, setAcknowledged] = useState(false);
  const [suggestion, setSuggestion] = useState<PriceSuggestion | null>(null);
  const [suggesting, setSuggesting] = useState(false);
  const [suggestionError, setSuggestionError] = useState<unknown>(null);
  const suggestionSequence = useRef(0);
  const heading = useRef<HTMLHeadingElement>(null);
  const fields = error instanceof ApiError ? error.fields : {};
  const conflict = error instanceof ApiError && error.status === 409;
  const dirty = JSON.stringify(values) !== JSON.stringify(initialCarValues(car));
  const returnPath = car ? `/my-cars/${car.id}` : "/my-cars";

  useEffect(() => {
    const unload = (event: BeforeUnloadEvent) => { if (dirty && !saved.current) event.preventDefault(); };
    window.addEventListener("beforeunload", unload);
    return () => window.removeEventListener("beforeunload", unload);
  }, [dirty]);
  useEffect(() => { if (!error) heading.current?.focus(); }, [step, error]);
  useEffect(() => () => { ++suggestionSequence.current; }, []);

  function update<K extends keyof VehicleFormValues>(key: K, value: VehicleFormValues[K]) {
    setValues((current) => ({ ...current, [key]: value }));
    if (["category", "condition", "model_year", "offers_without_driver", "offers_with_driver"].includes(key)) {
      ++suggestionSequence.current; setSuggestion(null); setSuggestionError(null); setSuggesting(false);
    }
  }
  function cancel() {
    if (!dirty || window.confirm("Leave this page? Your unsaved changes will be lost.")) { saved.current = true; router.push(returnPath); }
  }
  async function suggest() {
    if (suggesting) return;
    const current = ++suggestionSequence.current;
    setSuggesting(true); setSuggestion(null); setSuggestionError(null);
    const data = carPayload(values);
    try {
      const result = await vehicles.suggest({ category: data.category, condition: data.condition, model_year: data.model_year,
        offers_without_driver: data.offers_without_driver, offers_with_driver: data.offers_with_driver });
      if (current === suggestionSequence.current) setSuggestion(result);
    } catch (failure) {
      if (current !== suggestionSequence.current) return;
      if (failure instanceof ApiError && failure.status === 401) onUnauthorized(failure);
      else setSuggestionError(failure);
    } finally { if (current === suggestionSequence.current) setSuggesting(false); }
  }
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (saving.current || uncertain || conflict) return;
    if (step < 3) {
      if (step === 2 && !values.offers_without_driver && !values.offers_with_driver) {
        setError(new ApiError(400, { offers_with_driver: ["Choose at least one driver option."] })); return;
      }
      setError(null); setStep(step + 1); return;
    }
    saving.current = true; setBusy(true); setError(null);
    let writing = false;
    try {
      // Never save a draft under a different account after another tab signs in.
      if ((await accounts.me()).id !== accountId) { onUnauthorized(new ApiError(401, {})); return; }
      writing = true;
      const payload = carPayload(values);
      const result = car ? await vehicles.update(car.id, { ...payload, revision: car.revision }) : await vehicles.create(payload);
      saved.current = true;
      router.replace(`/my-cars/${result.id}`);
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 401) onUnauthorized(failure);
      else {
        setError(failure);
        if (failure instanceof ApiError && failure.status === 400) setStep(firstErrorStep(failure.fields));
        // A lost create response may already have saved a car. Require checking
        // the collection instead of inviting an accidental duplicate POST.
        if (writing && !(failure instanceof ApiError && failure.status < 500)) setUncertain(true);
      }
    } finally {
      if (!saved.current) { saving.current = false; setBusy(false); }
    }
  }
  function text(key: "make" | "model", label: string, maxLength: number, hint?: string) {
    return <TextField id={key} name={key} label={label} required maxLength={maxLength} value={values[key]} onChange={(event) => update(key, event.target.value)} error={fields[key]} hint={hint} />;
  }
  function select(key: "category" | "condition" | "transmission" | "fuel_type", label: string, choices: { value: string; label: string }[]) {
    return <SelectField id={key} name={key} label={label} required value={values[key]} onChange={(event) => update(key, event.target.value)} error={fields[key]}>
      <option value="">Select {label.toLowerCase()}</option>{choices.map((choice) => <option key={choice.value} value={choice.value}>{choice.label}</option>)}
    </SelectField>;
  }
  return <div className="grid items-start gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,1fr)]">
    <Card className="min-w-0 border border-border">
      <ol aria-label="Car setup progress" className="mb-8 grid grid-cols-2 gap-3 text-sm sm:grid-cols-4">
        {carSteps.map((name, index) => <li key={name} aria-current={step === index ? "step" : undefined} className={`border-t-2 pt-3 ${step === index ? "border-primary font-semibold text-link" : "border-border text-muted"}`}><span className="mr-2">{index + 1}.</span>{name}</li>)}
      </ol>
      <h2 ref={heading} tabIndex={-1} className="mb-6 text-2xl font-semibold tracking-tight">{carSteps[step]}</h2>
      <form onSubmit={submit} aria-busy={busy} className="grid gap-6">
        <FormError message={error ? vehicleError(error) : ""} />
        {conflict && <div className="grid gap-3 rounded-xl bg-band p-4 text-sm"><p>Your unsaved inputs are still here. Loading the latest version will replace them; copy anything you want to keep first.</p>
          <Button variant="secondary" onClick={() => { if (window.confirm("Replace your unsaved inputs with the latest saved version?")) { saved.current = true; reload(); } }}>Load latest version</Button></div>}
        {uncertain && <div className="rounded-xl bg-band p-4 text-sm"><p>The save may have reached the server. Check My cars before saving again to avoid duplicates.</p><Link href="/my-cars" className="mt-3 inline-block text-link underline">Check My cars</Link></div>}
        <fieldset disabled={busy} className="grid min-w-0 gap-5">
          {step === 0 && <div className="grid gap-5 sm:grid-cols-2">
            {text("make", "Make", 80)}{text("model", "Model", 80)}
            <TextField id="model_year" name="model_year" label="Model year" type="number" inputMode="numeric" required min={1886} max={new Date().getFullYear() + 1} step={1} value={values.model_year} onChange={(event) => update("model_year", event.target.value)} error={fields.model_year} />
            {select("category", "Category", options.categories)}{select("condition", "Condition", options.conditions)}
            <TextField id="seats" name="seats" label="Seats" type="number" inputMode="numeric" required min={1} max={99} step={1} value={values.seats} onChange={(event) => update("seats", event.target.value)} error={fields.seats} />
            {select("transmission", "Transmission", options.transmissions)}{select("fuel_type", "Fuel type", options.fuel_types)}
          </div>}
          {step === 1 && <>
            <SelectField id="city" name="city" label="City" required value={selectedCity(values.city)} onChange={(event) => update("city", event.target.value)} error={fields.city}>
              {!selectedCity(values.city) && <option value="" disabled>Select a city</option>}
              {cityOptions.map((city) => <option key={city} value={city}>{city}</option>)}
            </SelectField>
            {values.city && !selectedCity(values.city) && <p className="text-sm text-muted">Previously saved city: {values.city}. Only Addis Ababa is available in this form for now. Choose it to change the location, or cancel to keep the saved listing unchanged.</p>}
            <SelectField id="neighborhood" name="neighborhood" label="Neighborhood" required value={values.neighborhood}
              onChange={(event) => update("neighborhood", event.target.value)} error={fields.neighborhood}>
              <option value="">Select a neighborhood</option>
              {neighborhoodChoices(options.neighborhoods, car?.neighborhood).map(choice =>
                <option key={choice.value} value={choice.value}>{choice.label}</option>)}
            </SelectField>
            {car?.neighborhood && !options.neighborhoods.some(n => n.name === car.neighborhood) &&
              <p className="text-sm text-muted">Your saved neighborhood is not in the active list. Keep it unchanged, or choose a replacement. No location is changed until you save.</p>}
            {!options.neighborhoods.length && <p className="text-sm text-muted">No active neighborhoods are available. Please contact the administrator to add one.</p>}
          </>}
          {step === 2 && <>
            <fieldset className="grid min-w-0 gap-3"><legend className="mb-3 font-medium">How will you rent out your car?</legend>
              {(["without_driver", "with_driver"] as const).map((option) => <div key={option} className="rounded-xl border border-border p-4">
                <label className="flex min-h-11 items-center gap-3 font-medium"><input type="checkbox" className="theme-radio shrink-0" checked={values[`offers_${option}`]} aria-invalid={fields[`offers_${option}`] ? true : undefined} aria-describedby={fields.offers_with_driver || fields.offers_without_driver ? "driver-error" : undefined} onChange={(event) => update(`offers_${option}`, event.target.checked)} />{option === "with_driver" ? "With a driver" : "Without a driver"}</label>
                {values[`offers_${option}`] && <div className="mt-4"><TextField id={`price_${option}`} name={`price_${option}`} label="Daily price in ETB (optional)" type="number" inputMode="decimal" min="0.01" max="99999999.99" step="0.01" value={values[`price_${option}`]} onChange={(event) => update(`price_${option}`, event.target.value)} error={fields[`price_${option}`]} hint="Leave blank for admin to set. Blank does not mean free." /></div>}
              </div>)}
              {(fields.offers_with_driver || fields.offers_without_driver) && <p id="driver-error" className="text-sm text-error">{fields.offers_with_driver || fields.offers_without_driver}</p>}
            </fieldset>
            <div className="grid gap-4 rounded-xl bg-band p-5">
              <div><h3 className="font-semibold">Need a starting price?</h3><p className="mt-1 text-sm text-muted">Check for an admin-configured suggestion based on your car’s category, age and condition. Your prices only change if you choose to use it.</p></div>
              <Button variant="secondary" className="justify-self-start" disabled={suggesting || (!values.offers_with_driver && !values.offers_without_driver)} onClick={() => void suggest()}>{suggesting ? "Checking…" : "Check suggested prices"}</Button>
              <FormError message={suggestionError ? vehicleError(suggestionError) : ""} />
              {suggestion && <div className="grid gap-4" aria-live="polite">
                {(["without_driver", "with_driver"] as const).filter((option) => values[`offers_${option}`]).map((option) => <div key={option} className="grid gap-2">
                  <p className="text-sm"><span className="font-medium">{option === "with_driver" ? "With a driver" : "Without a driver"}:</span> {suggestion[`price_${option}`] == null ? "No suggested price configured yet." : dailyPrice(suggestion[`price_${option}`])}</p>
                  {suggestion[`price_${option}`] != null && <Button variant="quiet" className="justify-self-start text-sm" onClick={() => update(`price_${option}`, suggestion[`price_${option}`]!)}>Use {option === "with_driver" ? "with-driver" : "without-driver"} suggestion</Button>}
                </div>)}
              </div>}
            </div>
          </>}
          {step === 3 && <>
            <VehicleFacts car={carPayload(values)} options={options} />
            <div className="border-t border-border pt-5"><h3 className="mb-4 font-semibold">Rental options · ETB</h3><VehiclePrices car={{ ...carPayload(values), price_with_driver: carPayload(values).price_with_driver ?? null, price_without_driver: carPayload(values).price_without_driver ?? null }} /></div>
            {car?.status === "approved" ? <label className="flex items-start gap-3 rounded-xl bg-band p-4 text-sm"><input type="checkbox" required checked={acknowledged} onChange={(event) => setAcknowledged(event.target.checked)} className="theme-radio mt-0.5 shrink-0" />I understand that changing this approved listing hides it from renters until admin approves it again.</label> : <p className="rounded-xl bg-band p-4 text-sm text-muted">{!car || car.status === "draft" || car.status === "rejected" ? "Saving does not publish your car. You can submit it for admin review on the next screen." : "Your saved changes will be included in the pending admin review."}</p>}
          </>}
          <div className="mt-2 flex flex-wrap justify-between gap-3 border-t border-border pt-6">
            {step > 0 ? <Button variant="secondary" onClick={() => setStep(step - 1)}>Back</Button> : <Button variant="quiet" onClick={cancel}>Cancel</Button>}
            <Button type="submit" disabled={busy || uncertain || conflict}>{busy ? "Saving…" : step < 3 ? "Continue" : car ? "Save changes" : "Save draft"}</Button>
          </div>
        </fieldset>
        {step > 0 && <Button variant="quiet" disabled={busy} className="justify-self-start" onClick={cancel}>Cancel editing</Button>}
      </form>
    </Card>
    <aside className="grid gap-5 rounded-card bg-canvas p-6 sm:p-8">
      <h2 className="text-lg font-semibold">Before your car goes live</h2>
      <p className="text-sm text-muted">An administrator reviews every listing. You can set your own prices or leave them for admin.</p>
      {car?.status === "approved" && <p className="text-sm font-medium">Editing an approved car sends it back for review and hides it from renters.</p>}
      <p className="border-t border-border pt-5 text-sm text-muted">Photos will be added in the next step of the project. No upload is needed here.</p>
      <p className="text-sm text-muted">Changes stay on this page until you save. Leaving before saving can discard them.</p>
    </aside>
  </div>;
}
