"use client";

import Link from "next/link";
import { useEffect, useId, useRef, useState } from "react";
import { ApiError } from "@carsharing/api-client";
import type { Vehicle, VehicleAction } from "@carsharing/api-client/vehicles";
import { vehicleError, vehicles } from "../lib/vehicles";
import { vehicleActionMessage, vehicleMenuChoices } from "../lib/vehicle-menu";
import { FormError } from "./auth-feedback";
import { Button } from "./ui";

export function VehicleManageMenu({ car, disabled = false, placement = "inline", onChange, onAuthError, onBusy }: {
  car: Vehicle; disabled?: boolean; onChange: (car: Vehicle) => void;
  placement?: "inline" | "card-header";
  onAuthError: (error: unknown) => void; onBusy?: (busy: boolean) => void;
}) {
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const active = useRef(false);
  const locked = useRef(false);
  const busyListener = useRef(onBusy);
  busyListener.current = onBusy;
  const panelId = useId();
  const { pages, actions } = vehicleMenuChoices(car);
  const inCardHeader = placement === "card-header";
  useEffect(() => {
    active.current = true;
    return () => { active.current = false; busyListener.current?.(false); };
  }, []);
  useEffect(() => {
    if (!open) return;
    const outside = (event: Event) => { if (!root.current?.contains(event.target as Node)) setOpen(false); };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    return () => { document.removeEventListener("pointerdown", outside); document.removeEventListener("focusin", outside); };
  }, [open]);
  useEffect(() => { if (disabled) setOpen(false); }, [disabled]);
  async function perform(action: VehicleAction | "refresh") {
    if (locked.current || disabled || (error && action !== "refresh")) return;
    locked.current = true; setBusy(true); busyListener.current?.(true);
    setOpen(false); trigger.current?.focus(); setError(""); setMessage("");
    try {
      const updated = action === "refresh" ? await vehicles.get(car.id) : await vehicles.action(car.id, action, car.revision);
      if (!active.current) return;
      onChange(updated); setMessage(vehicleActionMessage(action));
    } catch (failure) {
      if (!active.current) return;
      if (failure instanceof ApiError && failure.status === 401) onAuthError(failure);
      else setError(vehicleError(failure));
    } finally {
      locked.current = false;
      if (active.current) { setBusy(false); busyListener.current?.(false); }
    }
  }
  return <div ref={root} className={inCardHeader ? "contents" : "w-full max-w-xs"} onKeyDown={(event) => {
    if (event.key === "Escape" && open) { event.preventDefault(); setOpen(false); trigger.current?.focus(); }
  }}>
    <div className={inCardHeader ? "relative col-start-2 row-start-1 justify-self-end" : "relative"}>
    <Button ref={trigger} variant="secondary" aria-expanded={open} aria-controls={panelId}
      aria-label={`Manage ${car.make} ${car.model}, ${car.model_year}`} disabled={disabled || busy}
      onClick={() => setOpen(!open)} onKeyDown={(event) => {
        if (event.key === "ArrowDown") { event.preventDefault(); setOpen(true); requestAnimationFrame(() => panel.current?.querySelector<HTMLElement>("a, button:not(:disabled)")?.focus()); }
      }}>
      {busy ? "Updating…" : "Manage"}<span className="ml-3" aria-hidden="true">▾</span>
    </Button>
    {open && <div ref={panel} id={panelId} className={`absolute top-full z-30 mt-2 rounded-2xl border border-border bg-canvas p-2 shadow-lg ${inCardHeader ? "right-0 w-64 max-w-[calc(100vw-6rem)]" : "inset-x-0"}`}
      role="group" aria-label={`Manage options for ${car.make} ${car.model}`}>
      <nav aria-label="Car pages" className="grid gap-1 py-2">
        {pages.map((page) => <Link key={page.label} href={page.href} prefetch={false} onClick={() => setOpen(false)}
          className="flex min-h-11 items-center rounded-lg px-3 py-2 text-sm text-ink hover:bg-elevated">{page.label}</Link>)}
      </nav>
      <div className="grid gap-1 border-t border-border pt-2" role="group" aria-label="Listing actions">
        <p className="px-3 py-1 text-xs text-muted">Listing actions</p>
        {actions.map(({ label, action }) => <Button key={action} variant="quiet" className="justify-start text-sm" disabled={!!error}
          onClick={() => void perform(action)}>{label}</Button>)}
        <Button variant="quiet" className="justify-start text-sm" onClick={() => void perform("refresh")}>Refresh status</Button>
      </div>
    </div>}
    </div>
    {error && <div className={`mt-3 grid min-w-0 gap-2 ${inCardHeader ? "col-span-2" : ""}`}><FormError message={error} /><p className="text-sm text-muted">Use Manage → Refresh status before trying another change. A previous request may have completed.</p></div>}
    {message && <p role="status" className={`mt-3 text-sm text-success ${inCardHeader ? "col-span-2" : ""}`}>{message}</p>}
  </div>;
}
