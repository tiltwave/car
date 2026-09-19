"use client";

import { useEffect, useRef, useState } from "react";
import { ApiError } from "@carsharing/api-client";
import type { Vehicle, VehicleOptions } from "@carsharing/api-client/vehicles";
import { vehicles, vehicleError } from "../lib/vehicles";
import { Button } from "./ui";
import { FormError } from "./auth-feedback";
import { PhotoGuides } from "./photo-guides";

export function VehiclePhotos({ car, policy, disabled, onChange, onAuthError, onBusy }: {
  car: Vehicle; policy: VehicleOptions["photo_policy"]; disabled: boolean;
  onChange: (car: Vehicle) => void; onAuthError: (error: unknown) => void; onBusy: (busy: boolean) => void;
}) {
  const [file, setFile] = useState<File | null>(null);
  const [preview, setPreview] = useState("");
  const [previewFailed, setPreviewFailed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [message, setMessage] = useState("");
  const [uncertain, setUncertain] = useState(false);
  const [confirmDelete, setConfirmDelete] = useState<string | null>(null);
  const lock = useRef(false);
  const active = useRef(false);
  const input = useRef<HTMLInputElement>(null);
  const writable = car.status !== "suspended" && !disabled && !busy && !uncertain;
  useEffect(() => {
    active.current = true;
    return () => { active.current = false; onBusy(false); };
  }, [onBusy]);
  useEffect(() => {
    if (!file) { setPreview(""); return; }
    const url = URL.createObjectURL(file); setPreview(url); setPreviewFailed(false);
    return () => URL.revokeObjectURL(url);
  }, [file]);
  function choose(next?: File) {
    setError(""); setMessage("");
    if (next && (next.size === 0 || next.size > policy.max_bytes)) {
      setFile(null); setError("Choose a photo no larger than 10 MB.");
      if (input.current) input.current.value = "";
      return;
    }
    setFile(next || null);
  }
  async function perform(operation: () => Promise<Vehicle>, success: string) {
    if (lock.current || !writable) return;
    lock.current = true; setBusy(true); onBusy(true); setError(""); setMessage("");
    try {
      const updated = await operation();
      if (!active.current) return;
      onChange(updated); setMessage(success); setConfirmDelete(null);
      setFile(null); if (input.current) input.current.value = "";
    } catch (failure) {
      if (!active.current) return;
      if (failure instanceof ApiError && failure.status === 401) onAuthError(failure);
      else {
        const fields = failure instanceof ApiError ? Object.values(failure.fields).join(" ") : "";
        setError(fields || vehicleError(failure));
        if (!(failure instanceof ApiError) || failure.status === 409 || failure.status >= 500) setUncertain(true);
      }
    } finally { lock.current = false; if (active.current) { setBusy(false); onBusy(false); } }
  }
  async function refreshPhotos() {
    if (lock.current) return;
    lock.current = true; setBusy(true); onBusy(true);
    try {
      const updated = await vehicles.get(car.id);
      if (!active.current) return;
      onChange(updated); setUncertain(false); setError(""); setFile(null); if (input.current) input.current.value = "";
    }
    catch (failure) { if (!active.current) return; if (failure instanceof ApiError && failure.status === 401) onAuthError(failure); else setError(vehicleError(failure)); }
    finally { lock.current = false; if (active.current) { setBusy(false); onBusy(false); } }
  }
  function upload() {
    if (!file) return;
    const form = new FormData(); form.set("photo", file); form.set("revision", String(car.revision));
    void perform(() => vehicles.uploadPhoto(car.id, form), "Photo uploaded.");
  }
  return <section aria-labelledby="car-photos-heading" className="grid min-w-0 gap-5">
    <div className="flex flex-wrap items-center justify-between gap-2"><h3 id="car-photos-heading" className="text-xl font-semibold">Car photos</h3>
      <span className="text-sm text-muted">{car.photos.length} / {policy.max_count} photos</span></div>
    <p className="text-sm text-muted">At least {policy.min_count} photo{policy.min_count === 1 ? "" : "s"} required for approval. Up to 10 MB each. JPEG, PNG, WebP, HEIC or HEIF.</p>
    <PhotoGuides />
    {car.photos.length === 0 ? <p className="rounded-xl bg-band p-5 text-sm text-muted">No photos yet. Add your first photo below.</p> :
      <ul className="grid gap-4 sm:grid-cols-2">
        {car.photos.map((photo, index) => <li key={photo.id} className="grid content-start gap-3 rounded-xl border border-border p-3">
          <a href={photo.url.replace(/\/$/, "")} target="_blank" rel="noopener" className="block rounded-xl focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary" aria-label={`Open photo ${index + 1} full size`}>
            <img src={photo.url.replace(/\/$/, "")} alt={`${car.make} ${car.model}, photo ${index + 1}`} width={photo.width} height={photo.height} className="aspect-[4/3] w-full rounded-xl bg-band object-contain" />
          </a>
          <p className="text-sm font-medium">{photo.is_cover ? "Cover photo" : `Photo ${index + 1}`}</p>
          <div className="flex flex-wrap gap-2">
            {!photo.is_cover && <Button variant="secondary" disabled={!writable} onClick={() => void perform(() => vehicles.photoAction(car.id, photo.id, "cover", car.revision), "Cover photo updated.")}>Make cover</Button>}
            <Button variant="quiet" disabled={!writable || (car.status === "approved" && car.photos.length <= policy.min_count)} onClick={() => setConfirmDelete(photo.id)}>Delete<span className="sr-only"> photo {index + 1}</span></Button>
          </div>
          {confirmDelete === photo.id && <div className="grid gap-2 rounded-xl bg-band p-3"><p className="text-sm">Delete this photo?</p><div className="flex flex-wrap gap-2">
            <Button disabled={!writable} onClick={() => void perform(() => vehicles.photoAction(car.id, photo.id, "delete", car.revision), "Photo deleted.")}>Confirm deletion</Button>
            <Button variant="quiet" disabled={busy} onClick={() => setConfirmDelete(null)}>Cancel</Button>
          </div></div>}
        </li>)}
      </ul>}
    {car.status === "approved" && car.photos.length <= policy.min_count && <p className="text-sm text-muted">Upload a replacement before deleting a required photo.</p>}
    {car.status !== "suspended" && car.photos.length < policy.max_count && <div className="grid gap-3 rounded-xl border border-border p-4">
      <label htmlFor="car-photo-upload" className="font-medium">Choose a photo</label>
      <input ref={input} id="car-photo-upload" type="file" accept=".jpg,.jpeg,.png,.webp,.heic,.heif,image/jpeg,image/png,image/webp,image/heic,image/heif" disabled={!writable} onChange={(event) => choose(event.target.files?.[0])} className="block w-full min-w-0 rounded-lg text-sm file:mr-3 file:rounded-full file:border-0 file:bg-primary file:px-4 file:py-2 file:text-on-primary focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-primary" aria-describedby="photo-quality" />
      <p id="photo-quality" className="text-sm text-muted">{policy.min_long_edge > 0 ? `Minimum ${policy.min_long_edge} pixels on the longer side and ${policy.min_short_edge} on the shorter side.` : "For a clear photo, aim for at least 1,200 pixels on the longer side and 800 on the shorter side."} Large images are resized automatically.</p>
      {file && <><p className="break-all text-sm">{file.name} · {(file.size / 1_000_000).toFixed(1)} MB</p>
        {preview && !previewFailed ? <img src={preview} onError={() => setPreviewFailed(true)} alt="Selected photo preview" className="max-h-64 w-full rounded-xl bg-band object-contain" /> : <p className="text-sm text-muted">This browser cannot preview this format. Upload it to view the converted photo.</p>}
        <div className="flex flex-wrap gap-2"><Button disabled={!writable} onClick={upload}>{busy ? "Uploading…" : "Upload photo"}</Button><Button variant="quiet" disabled={busy} onClick={() => { setFile(null); if (input.current) input.current.value = ""; }}>Cancel</Button></div></>}
    </div>}
    {car.photos.length >= policy.max_count && <p className="text-sm text-muted">You have reached the five-photo limit. Delete a photo to add another.</p>}
    <FormError message={error} />
    {uncertain && <div className="grid gap-2"><p className="text-sm text-muted">Check the latest photos before trying another change; your previous request may have completed.</p><Button variant="secondary" disabled={busy} onClick={() => void refreshPhotos()}>Load latest photos</Button></div>}
    {busy && <p role="status" className="text-sm text-muted">Updating photos…</p>}
    {message && <p role="status" className="text-sm text-success">{message}</p>}
  </section>;
}
