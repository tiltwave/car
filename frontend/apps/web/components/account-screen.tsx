"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState, type FormEvent } from "react";
import { ApiError, type Account } from "@carsharing/api-client";
import { accounts, errorMessage } from "../lib/accounts";
import { AuthShell } from "./auth-shell";
import { FormError } from "./auth-feedback";
import { Button, TextField } from "./ui";
import { currentReservationReturn } from "../lib/auth-return";
import { useReservationReturn } from "./auth-return";

export function AccountScreen({ passwordSetup = false }: { passwordSetup?: boolean }) {
  const router = useRouter();
  const { next } = useReservationReturn();
  const [account, setAccount] = useState<Account | null>(null);
  const [loaded, setLoaded] = useState(false);
  const [signedOut, setSignedOut] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const [visible, setVisible] = useState(false);
  const fields = error instanceof ApiError ? error.fields : {};
  const load = useCallback(async () => {
    try {
      setAccount(await accounts.me()); setSignedOut(false); setError(null);
    } catch (failure) {
      // Do not retain private account content when access is revoked or cannot be checked.
      setAccount(null);
      if (failure instanceof ApiError && failure.status === 401) setSignedOut(true);
      else setError(failure);
    } finally { setLoaded(true); }
  }, []);
  useEffect(() => {
    void load();
    const onFocus = () => { void load(); };
    window.addEventListener("focus", onFocus);
    window.addEventListener("pageshow", onFocus);
    return () => { window.removeEventListener("focus", onFocus); window.removeEventListener("pageshow", onFocus); };
  }, [load]);

  async function logout() {
    if (busy) return; setBusy(true); setError(null);
    try {
      await accounts.logout(); setAccount(null); setSignedOut(true); router.replace("/sign-in");
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 401) { setAccount(null); setSignedOut(true); }
      else setError(failure);
    } finally { setBusy(false); }
  }
  async function savePassword(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    const password = String(data.get("password") || "");
    if (password !== data.get("confirm_password")) {
      setError(new ApiError(400, { confirm_password: ["Passwords don’t match."] })); return;
    }
    setBusy(true); setError(null);
    try {
      await accounts.setPassword({ password });
      form.reset(); router.replace(currentReservationReturn() || "/account");
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 401) { setAccount(null); setSignedOut(true); }
      else setError(failure);
    } finally { setBusy(false); }
  }
  if (!loaded) return <AuthShell title="Your account"><p role="status" className="text-muted">Checking your sign-in…</p></AuthShell>;
  if (!account) return <AuthShell title={signedOut ? "Sign in to continue" : "Unable to load your account"} description={signedOut ? "You’re signed out on this device. Sign in again to access your account." : undefined}>
    <div className="grid gap-5"><FormError message={error ? errorMessage(error) : ""} />
      {signedOut ? <Link href="/sign-in" className="button button-primary">Go to sign in</Link> : <Button onClick={() => void load()}>Try again</Button>}
    </div>
  </AuthShell>;
  if (passwordSetup && !account.has_password) return <AuthShell title="Add a password" eyebrow="Email confirmed" description="Optional, but handy. You can always sign in using an email link or code instead.">
    <form onSubmit={savePassword} className="grid gap-5" aria-busy={busy}>
      <FormError message={error ? errorMessage(error) : ""} />
      <fieldset disabled={busy} className="grid min-w-0 gap-5">
        <TextField id="password" name="password" label="New password" type={visible ? "text" : "password"} autoComplete="new-password" required minLength={4} maxLength={128} error={fields.password} hint="Use at least 4 characters. Avoid common passwords, only numbers, or your personal details." />
        <TextField id="confirm-password" name="confirm_password" label="Confirm password" type={visible ? "text" : "password"} autoComplete="new-password" required maxLength={128} error={fields.confirm_password} />
        <button type="button" className="min-h-11 justify-self-end text-sm text-link" aria-pressed={visible} onClick={() => setVisible(!visible)}>{visible ? "Hide passwords" : "Show passwords"}</button>
        <Button type="submit" disabled={busy} className="w-full">{busy ? "Saving…" : "Save password"}</Button>
      </fieldset>
      <Link href={next || "/account"} className="button button-quiet">Skip for now</Link>
    </form>
  </AuthShell>;
  return <AuthShell title={`Welcome, ${account.name}`} eyebrow="You’re signed in" description="Your account is ready. You can use this same account to rent a car or share yours.">
    <div className="grid gap-6">
      <FormError message={error ? errorMessage(error) : ""} />
      <p className="rounded-xl bg-success-surface p-4 text-sm text-success" role="status">{account.email_verified ? "Email confirmed. You’re all set." : "Your email still needs confirmation."}</p>
      <dl className="grid gap-4 text-sm">
        <div><dt className="text-muted">Email address · private</dt><dd className="mt-1 break-all font-medium">{account.email}</dd></div>
        <div><dt className="text-muted">Phone number · private</dt><dd className="mt-1 font-medium">{account.phone_number || "Not added yet"}</dd></div>
        <div><dt className="text-muted">Password</dt><dd className="mt-1 font-medium">{account.has_password ? "Set up" : "Not set — email sign-in is available"}</dd></div>
      </dl>
      {!account.phone_number && <p className="rounded-xl bg-band p-4 text-sm text-muted">A phone number is strongly recommended for pickup arrangements. You can still reserve with your verified email.</p>}
      {!account.has_password && <Link href="/account/password" className="button button-secondary">Add a password</Link>}
      <Link href="/reservations" className="button button-primary">My reservations</Link>
      <Link href="/my-cars" className="button button-secondary">My cars</Link>
      <Button variant="quiet" onClick={() => void logout()} disabled={busy}>{busy ? "Signing out…" : "Sign out on this device"}</Button>
    </div>
  </AuthShell>;
}
