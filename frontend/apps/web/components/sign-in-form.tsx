"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState, type FormEvent } from "react";
import { ApiError } from "@carsharing/api-client";
import { accounts, errorMessage } from "../lib/accounts";
import { Button, TextField } from "./ui";
import { DevelopmentEmailNote, FormError } from "./auth-feedback";
import { currentReservationReturn, withReservationReturn } from "../lib/auth-return";
import { useReservationReturn } from "./auth-return";

export function SignInForm({ emailOnly = false }: { emailOnly?: boolean }) {
  const router = useRouter();
  const { href } = useReservationReturn();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [visible, setVisible] = useState(false);
  const fields = error instanceof ApiError ? error.fields : {};
  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault(); if (busy) return;
    const form = event.currentTarget;
    const data = new FormData(form);
    setBusy(true); setError(null);
    try {
      const email = String(data.get("email") || "").trim();
      if (emailOnly) {
        const result = await accounts.requestEmail(email);
        router.push(`${withReservationReturn("/verify-email")}#challenge_id=${encodeURIComponent(result.challenge_id)}`);
      } else {
        const result = await accounts.login({ email, password: String(data.get("password") || ""), client: "web" });
        form.reset();
        router.replace(result.account.has_password ? currentReservationReturn() || "/account" : withReservationReturn("/account/password"));
      }
    } catch (failure) { setError(failure); }
    finally { setBusy(false); }
  }
  return <form onSubmit={submit} className="grid gap-5" aria-busy={busy}>
    <FormError message={error ? errorMessage(error) : ""} />
    <fieldset disabled={busy} className="grid min-w-0 gap-5">
      <TextField id="email" name="email" label="Email address" type="email" autoComplete="username" autoCapitalize="none" maxLength={254} required error={fields.email} />
      {!emailOnly && <div className="grid gap-2">
        <TextField id="password" name="password" label="Password" type={visible ? "text" : "password"} autoComplete="current-password" required maxLength={128} error={fields.password} />
        <button type="button" className="min-h-11 justify-self-end text-sm text-link" aria-pressed={visible} onClick={() => setVisible(!visible)}>{visible ? "Hide password" : "Show password"}</button>
      </div>}
      <Button type="submit" disabled={busy} className="w-full">{busy ? (emailOnly ? "Requesting email…" : "Signing in…") : (emailOnly ? "Send sign-in email" : "Sign in")}</Button>
    </fieldset>
    {emailOnly ? <>
      <p className="text-sm text-muted">If the account is eligible, we’ll send a link and a six-digit code. Use either one within 30 minutes.</p>
      <DevelopmentEmailNote />
      <Link className="button button-secondary w-full" href={href("/sign-in")}>Use a password instead</Link>
    </> : <>
      <div className="flex items-center gap-4 text-xs text-muted"><span className="h-px flex-1 bg-border" />or<span className="h-px flex-1 bg-border" /></div>
      <Link className="button button-secondary w-full" href={href("/sign-in/email")}>Sign in with email</Link>
      <p className="text-center text-sm text-muted">No password set, or forgot it? Use an email link or code.</p>
    </>}
    <p className="border-t border-border pt-5 text-center text-sm">New to Car Sharing? <Link href={href("/register")} className="text-link underline underline-offset-4">Create an account</Link></p>
  </form>;
}
