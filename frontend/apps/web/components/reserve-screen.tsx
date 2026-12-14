"use client";
import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { ApiError } from "@carsharing/api-client";
import type { ReservationRequest } from "@carsharing/api-client/reservations";
import { accounts } from "../lib/accounts";
import { vehicles } from "../lib/vehicles";
import { reservations } from "../lib/reservations";
import { rentalQuery, resultsHref } from "../lib/public-navigation";
import { readSearchQuery, totalPrice } from "../lib/search-form";
import { useOwnerResource } from "./owner-resource";
import { PublicShell } from "./public-shell";
import { Button, Card, SelectField } from "./ui";
import { ReservationError } from "./reservations-screen";

export function ReserveScreen({ id, context }: { id: string; context: string }) {
  const router = useRouter();
  const loader = useCallback(async () => {
    const [car, summary, account] = await Promise.all([vehicles.publicGet(id), vehicles.rentalSummary(id, rentalQuery(readSearchQuery(new URLSearchParams(context)))), accounts.me()]);
    return { car, summary, account };
  }, [id, context]);
  const resource = useOwnerResource(loader, false);
  const [driver, setDriver] = useState("");
  const [busy, setBusy] = useState(false);
  const [uncertain, setUncertain] = useState(false);
  const [needsReview, setNeedsReview] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const attempt = useRef<ReservationRequest | null>(null);
  const submitting = useRef(false);
  const alive = useRef(true);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  const data = resource.data;
  const choices = data ? [
    ...(data.summary.total_without_driver !== null ? [{ value: "without", label: "Without driver", total: data.summary.total_without_driver }] : []),
    ...(data.summary.total_with_driver !== null ? [{ value: "with", label: "With driver", total: data.summary.total_with_driver }] : []),
  ] : [];
  const selected = choices.find(item => item.value === driver) || (choices.length === 1 ? choices[0] : undefined);
  const signedOut = resource.error instanceof ApiError && resource.error.status === 401;
  const next = `/reserve/${id}${context ? `?${context}` : ""}`;
  const accountIdentity = useRef(resource.accountId);
  accountIdentity.current = resource.accountId;

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (submitting.current || !data || !selected || needsReview) return;
    const identity = data.account.id;
    const form = new FormData(event.currentTarget);
    submitting.current = true; setBusy(true); setError(null);
    try {
      if ((await accounts.me()).id !== identity) throw new ApiError(401, { detail: "Account changed. Reload this page before reserving." });
      if (!attempt.current) attempt.current = {
        account_id: identity,
        listing_id: id, request_key: crypto.randomUUID(), pickup_date: data.summary.rental.pickup_date,
        pickup_time: data.summary.rental.pickup_time, return_date: data.summary.rental.return_date,
        with_driver: selected.value === "with", expected_total: selected.total,
        pickup_instructions: String(form.get("pickup_instructions") || ""), return_instructions: String(form.get("return_instructions") || ""),
      };
      const result = await reservations.create(attempt.current);
      if (alive.current && accountIdentity.current === identity) router.replace(`/reservations/${result.id}`);
    } catch (failure) {
      if (!alive.current) return;
      setError(failure);
      if (failure instanceof ApiError && failure.status < 500) { attempt.current = null; setUncertain(false); setNeedsReview(true); }
      else setUncertain(true);
      if (failure instanceof ApiError && failure.status === 401) resource.fail(failure);
    } finally { submitting.current = false; if (alive.current) setBusy(false); }
  }
  async function refresh() {
    attempt.current = null; setUncertain(false); setNeedsReview(false); setError(null); setDriver("");
    await resource.reload();
  }
  return <PublicShell>
    <Link href={resultsHref(context)} className="mb-5 inline-flex min-h-11 items-center text-link">← Back to results</Link>
    <Card className="mx-auto max-w-2xl border border-border">
      <h1 className="text-3xl font-semibold">Review your reservation</h1>
      {resource.loading && <p className="mt-5" role="status">Loading your rental…</p>}
      {!!resource.error && <div className="mt-5"><ReservationError error={resource.error} />{signedOut ? <>
        <p className="my-4">Sign in or create an account to continue. Your search dates will be kept. If you use an emailed link in another tab, return here afterwards.</p>
        <div className="flex flex-wrap gap-3"><Link href={`/sign-in?next=${encodeURIComponent(next)}`} className="button button-primary">Sign in</Link><Link href={`/register?next=${encodeURIComponent(next)}`} className="button button-secondary">Create account</Link></div>
      </> : <Button className="mt-4" onClick={() => void refresh()}>Reload rental</Button>}</div>}
      {!resource.loading && data && <form onSubmit={submit} className="mt-6 grid gap-5" aria-busy={busy}>
        <h2 className="text-xl font-semibold">{data.car.make} {data.car.model} ({data.car.model_year})</h2>
        <div className="grid gap-3 sm:grid-cols-2"><p>Pickup<br /><strong>{data.summary.rental.pickup_date} · {data.summary.rental.pickup_time}</strong></p><p>Return<br /><strong>{data.summary.rental.return_date} · {data.summary.rental.return_time}</strong></p></div>
        <p className="text-sm text-muted">Rentals are in 24-hour periods. Ethiopia time.</p>
        {!!error && <ReservationError error={error} />}
        {uncertain && <p role="alert">We could not confirm the response. Check My reservations before trying again. Retrying below uses the same request, so it will not create a duplicate.</p>}
        {needsReview && <Button variant="secondary" onClick={() => void refresh()}>Reload price and availability</Button>}
        {!data.summary.available ? <p>This car is unavailable for these dates. Return to search to choose another car.</p> : data.car.owner.id === data.account.id ? <p>You cannot reserve your own car.</p> : <>
          <fieldset disabled={busy || uncertain || needsReview} className="grid min-w-0 gap-5">
            <SelectField id="driver" label="Driver option" required value={selected?.value || ""} onChange={event => setDriver(event.target.value)}>
              <option value="">Choose a driver option</option>{choices.map(item => <option key={item.value} value={item.value}>{item.label} — {totalPrice(item.total)} total</option>)}
            </SelectField>
            {selected && <p className="text-2xl font-semibold">{totalPrice(selected.total)} total</p>}
            {!data.account.phone_number && <p className="rounded-xl bg-band p-4 text-sm">A phone number is strongly recommended for arranging pickup. You can continue with your verified email; the office will coordinate with you.</p>}
            <label className="grid gap-2 text-sm">Pickup instructions (optional)<textarea name="pickup_instructions" className="text-field" rows={3} maxLength={2000} placeholder="For example, meet at your hotel" /></label>
            <label className="grid gap-2 text-sm">Return instructions (optional)<textarea name="return_instructions" className="text-field" rows={3} maxLength={2000} placeholder="For example, return to the same hotel" /></label>
            <label className="flex gap-3 text-sm"><input type="checkbox" required className="h-5 w-5 shrink-0" />I confirm these dates, driver option and total price. My request needs admin approval.</label>
          </fieldset>
          <p className="text-sm text-muted">No payment is collected. You can cancel before pickup; the owner can cancel until three hours before pickup. Contact the office for changes after collection.</p>
          <Button type="submit" disabled={busy || needsReview || !selected}>{busy ? "Sending request…" : uncertain ? "Retry same request" : "Send reservation request"}</Button>
        </>}
        <Link href="/reservations" className="text-link underline">My reservations</Link>
      </form>}
    </Card>
  </PublicShell>;
}
