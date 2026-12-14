"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useRef, useState, type FormEvent } from "react";
import { ApiError, type Redemption } from "@carsharing/api-client";
import { accounts, errorMessage } from "../lib/accounts";
import { challengeFromFragment, linkFromFragment } from "../lib/email-proof";
import { AuthShell } from "./auth-shell";
import { DevelopmentEmailNote, FormError } from "./auth-feedback";
import { SignInForm } from "./sign-in-form";
import { Button, TextField } from "./ui";
import { currentReservationReturn, withReservationReturn } from "../lib/auth-return";
import { useReservationReturn } from "./auth-return";

export function EmailConfirmation({ link = false }: { link?: boolean }) {
  const router = useRouter();
  const { href } = useReservationReturn();
  const initialized = useRef(false);
  const [loaded, setLoaded] = useState(false);
  const [hasFragment, setHasFragment] = useState(false);
  const [proof, setProof] = useState<Redemption | null>(null);
  const [challenge, setChallenge] = useState<string | null>(null);
  const [code, setCode] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [needsReactivation, setNeedsReactivation] = useState(false);
  const [confirm, setConfirm] = useState(false);
  useEffect(() => {
    if (initialized.current) return;
    initialized.current = true;
    const fragment = window.location.hash;
    setHasFragment(!!fragment);
    if (link) {
      setProof(linkFromFragment(fragment));
      // Keep credentials in component memory only, out of history/referrers/storage.
      if (fragment) window.history.replaceState(window.history.state, "", withReservationReturn(window.location.pathname));
    } else setChallenge(challengeFromFragment(fragment));
    setLoaded(true);
  }, [link]);

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (busy) return;
    const data = link ? proof : challenge ? { challenge_id: challenge, code, client: "web" as const, confirm_reactivation: false } : null;
    if (!data) return;
    setBusy(true); setError(null);
    try {
      const result = await accounts.redeem({ ...data, confirm_reactivation: needsReactivation && confirm });
      setCode(""); setProof(null);
      router.replace(result.account.has_password ? currentReservationReturn() || "/account" : withReservationReturn("/account/password"));
    } catch (failure) {
      if (failure instanceof ApiError && failure.status === 409 && failure.message === "reactivation_confirmation_required") {
        setNeedsReactivation(true);
      } else setError(failure);
    } finally { setBusy(false); }
  }
  if (!loaded) return <AuthShell title="Email sign-in"><p role="status" className="text-muted">Getting ready…</p></AuthShell>;
  if (link && !hasFragment) return <AuthShell title="Sign in with email" description="A link or code. No password to remember."><SignInForm emailOnly /></AuthShell>;
  const valid = link ? !!proof : !!challenge;
  return <AuthShell title={needsReactivation ? "Reactivate your account?" : link ? "Confirm it’s you" : "Check your email"}
    eyebrow={link ? "Email confirmation" : "One more step"}
    description={needsReactivation ? "This account was deactivated. Confirm below to reactivate the same account and sign in." : link ? "Select the button below to confirm your email and sign in on this device." : "If your account is eligible, an email is on its way. Enter the six-digit code here, or open the link in the email."}>
    {!valid ? <div className="grid gap-5"><FormError message="This confirmation link is incomplete. Request a new email to continue." /><Link href={href("/sign-in/email")} className="button button-primary">Request a new email</Link></div> : <form onSubmit={submit} className="grid gap-5" aria-busy={busy}>
      <FormError message={error ? errorMessage(error) : ""} />
      <fieldset disabled={busy} className="grid min-w-0 gap-5">
        {!link && <TextField id="code" label="Six-digit code" value={code} onChange={(e) => setCode(e.target.value.replace(/\s/g, ""))} type="text" inputMode="numeric" autoComplete="one-time-code" pattern="[0-9]{6}" maxLength={6} required className="text-center text-2xl tracking-[0.3em]" hint="The code and link expire after 30 minutes. Use either one, once." />}
        {needsReactivation && <label className="flex items-start gap-3 text-sm"><input className="mt-1 h-5 w-5 shrink-0" type="checkbox" required checked={confirm} onChange={(e) => setConfirm(e.target.checked)} />I want to reactivate my account.</label>}
        <Button type="submit" disabled={busy} className="w-full">{busy ? "Confirming…" : needsReactivation ? "Reactivate and sign in" : link ? "Confirm and sign in" : "Confirm code"}</Button>
      </fieldset>
      {link && <p className="text-sm text-muted">This link expires after 30 minutes and can only be used once. If you refresh this page, reopen the original email link or request another email.</p>}
      <p className="text-center text-sm text-muted">No email or an expired code? <Link href={href("/sign-in/email")} className="text-link underline underline-offset-4">Request a new email</Link></p>
      <DevelopmentEmailNote />
      <Link href={href("/sign-in")} className="button button-quiet">Back to sign in</Link>
    </form>}
  </AuthShell>;
}
