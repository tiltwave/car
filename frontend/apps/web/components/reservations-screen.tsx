"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError } from "@carsharing/api-client";
import type { Reservation } from "@carsharing/api-client/reservations";
import { reservations, handoverTime } from "../lib/reservations";
import { ReservationNotices } from "./reservation-notices";
import { accounts } from "../lib/accounts";
import { totalPrice } from "../lib/search-form";
import { useOwnerResource } from "./owner-resource";
import { OwnerShell } from "./owner-shell";
import { Button, Card, SelectField } from "./ui";
import { FormError } from "./auth-feedback";

export function ReservationError({ error }: { error: unknown }) {
  if (error instanceof ApiError && error.status === 401) return <FormError message="Please sign in to view or request a reservation." />;
  const message = error instanceof ApiError ? Object.values(error.fields).join(" ") || error.message : error instanceof Error ? error.message : "Unable to load reservations.";
  return <FormError message={message} />;
}

export function ReservationInfo({ row }: { row: Reservation }) {
  return <>
    <dl className="mt-3 grid gap-x-5 gap-y-3 sm:grid-cols-2 lg:grid-cols-4">
      <div><dt className="text-sm text-muted">Pickup</dt><dd>{handoverTime(row.pickup_at)}</dd></div>
      <div><dt className="text-sm text-muted">Scheduled return</dt><dd>{handoverTime(row.return_at)}</dd></div>
      <div><dt className="text-sm text-muted">Total rental cost</dt><dd className="text-xl font-semibold">{totalPrice(row.total)}</dd></div>
      <div><dt className="text-sm text-muted">Rental</dt><dd>{row.days} days · {row.with_driver ? "With driver" : "Without driver"}</dd></div>
    </dl>
    <div className="mt-3 grid gap-3 sm:grid-cols-2">
      <div><h3 className="font-medium">Pickup instructions</h3><p className="mt-1 whitespace-pre-wrap break-words text-muted">{row.pickup_instructions || "To be arranged before confirmation."}</p></div>
      <div><h3 className="font-medium">Return instructions</h3><p className="mt-1 whitespace-pre-wrap break-words text-muted">{row.return_instructions || "To be arranged before confirmation."}</p></div>
    </div>
  </>;
}

function CancelReservation({ row, accountId, onChange, onFailure }: { row: Reservation; accountId: string; onChange: (row: Reservation) => void; onFailure: (error: unknown) => void }) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [reason, setReason] = useState("");
  const alive = useRef(true);
  const submitting = useRef(false);
  useEffect(() => { alive.current = true; return () => { alive.current = false; }; }, []);
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (submitting.current) return;
    const explanation = String(new FormData(event.currentTarget).get("explanation") || "");
    submitting.current = true; setBusy(true);
    try {
      if ((await accounts.me()).id !== accountId) throw new ApiError(401, { detail: "Account changed. Reload this page." });
      const result = await reservations.cancel(row.id, { account_id: accountId, revision: row.revision, reason_id: Number(reason), explanation });
      if (alive.current) onChange(result);
    } catch (error) { if (alive.current) onFailure(error); }
    finally { if (alive.current) { submitting.current = false; setBusy(false); } }
  }
  if (!row.can_cancel) return null;
  if (!open) return <Button variant="secondary" className="mt-5" onClick={() => setOpen(true)}>Cancel reservation</Button>;
  return <form onSubmit={submit} className="mt-6 grid gap-4 rounded-xl border border-border p-4" aria-busy={busy}>
    <h3 className="font-semibold">Cancel this reservation?</h3>
    <p className="rounded-xl border-l-4 border-warning bg-warning-surface px-3 py-2 text-sm text-warning">Cancellation takes effect immediately. It does not wait for admin acknowledgment.</p>
    <fieldset disabled={busy} className="grid min-w-0 gap-4">
      <SelectField id={`reason-${row.id}`} label="Reason (required)" required value={reason} onChange={event => setReason(event.target.value)}>
        <option value="">Select a reason</option>{row.cancellation_reasons.map(item => <option key={item.id} value={item.id}>{item.text}</option>)}
      </SelectField>
      <label className="grid gap-2 text-sm">Explanation (optional)<textarea name="explanation" maxLength={2000} rows={3} className="text-field" /></label>
      <div className="flex flex-wrap gap-3"><Button type="submit" disabled={busy || !reason}>{busy ? "Canceling…" : "Confirm cancellation"}</Button><Button variant="quiet" onClick={() => setOpen(false)}>Keep reservation</Button></div>
    </fieldset>
  </form>;
}

export function ReservationsScreen({ id }: { id?: string }) {
  const [page, setPage] = useState(1);
  const loader = useCallback(async () => id ? { results: [await reservations.get(id)], count: 1, next: null, previous: null } : reservations.list(page), [id, page]);
  const resource = useOwnerResource(loader, false);
  const signedOut = resource.error instanceof ApiError && resource.error.status === 401;
  return <OwnerShell compact title={id ? "Reservation details" : "My reservations"} description="Your rental requests and reservations for cars you share.">
    {!!resource.error && <div className="mb-4">
      <ReservationError error={resource.error} />
      {!signedOut && <Button variant="secondary" className="mt-3" onClick={() => void resource.reload()}>Try again</Button>}
    </div>}
    {signedOut && <Link href="/sign-in" className="button button-primary mt-4">Sign in</Link>}
    {resource.loading ? <p role="status">Loading reservations…</p> : resource.data && <div className="grid gap-4">
      {!resource.data.results.length && <Card compact>No reservations yet. Find a car to get started.</Card>}
      {resource.data.results.map(row => <Card compact key={row.id} className="min-w-0 break-words border border-border">
        <ReservationNotices row={row} />
        <p className="text-sm text-muted">{row.role === "owner" ? `Your car · Renter: ${row.renter_name}` : `Your rental · Owner: ${row.owner_name}`}</p>
        <h2 className="mt-1 text-xl font-semibold">{row.car_name}</h2>
        <ReservationInfo row={row} />
        {!id && <Link href={`/reservations/${row.id}`} className="mt-2 inline-flex min-h-11 items-center text-link underline">View reservation</Link>}
        {id && resource.accountId && <CancelReservation key={`${resource.accountId}:${row.id}:${row.revision}`} row={row} accountId={resource.accountId}
          onChange={updated => resource.setData(previous => previous && ({ ...previous, results: previous.results.map(item => item.id === updated.id ? updated : item) }))}
          onFailure={resource.fail} />}
      </Card>)}
      {!id && (resource.data.previous || resource.data.next) && <div className="flex flex-wrap gap-3"><Button variant="secondary" disabled={!resource.data.previous} onClick={() => setPage(page - 1)}>Previous</Button><span className="self-center">Page {page}</span><Button variant="secondary" disabled={!resource.data.next} onClick={() => setPage(page + 1)}>Next</Button></div>}
    </div>}
  </OwnerShell>;
}
