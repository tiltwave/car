"use client";

import Link from "next/link";
import { useState, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { ApiError } from "@carsharing/api-client";
import { accounts, errorMessage } from "../lib/accounts";
import { Button, TextField } from "./ui";
import { FormError } from "./auth-feedback";
import { callingCodes } from "../lib/calling-codes";
import { phoneInput } from "../lib/phone-input";
import { withReservationReturn } from "../lib/auth-return";
import { useReservationReturn } from "./auth-return";

export function RegistrationForm() {
  const router = useRouter();
  const { href } = useReservationReturn();
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<unknown>(null);
  const [country, setCountry] = useState("ET");
  const [phone, setPhone] = useState("");
  const [whatsapp, setWhatsapp] = useState<string | null>(null);
  const countryCode = callingCodes.find((option) => option.region === country)?.code || "+251";
  const enteredPhone = phone.trim() ? countryCode + phone.trim() : "";
  const showWhatsapp = !!phone.trim() && countryCode !== "+251";
  const fields = error instanceof ApiError ? error.fields : {};

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const data = new FormData(event.currentTarget);
    setBusy(true); setError(null);
    try {
      const contact = phoneInput(countryCode, phone);
      if (contact.error) throw new ApiError(400, { phone_number: [contact.error] });
      const result = await accounts.register({
        name: String(data.get("name") || "").trim(), email: String(data.get("email") || "").trim(),
        ...(contact.value ? { phone_number: contact.value } : {}),
        ...(showWhatsapp ? { whatsapp_number: whatsapp ?? enteredPhone } : {}),
      });
      router.push(`${withReservationReturn("/verify-email")}#challenge_id=${encodeURIComponent(result.challenge_id)}`);
    } catch (failure) { setError(failure); }
    finally { setBusy(false); }
  }
  return <form onSubmit={submit} className="grid gap-5" aria-busy={busy}>
    <FormError message={error ? errorMessage(error) : ""} />
    <fieldset disabled={busy} className="grid min-w-0 gap-5">
      <TextField id="name" name="name" label="Your name" autoComplete="name" required maxLength={150} error={fields.name} />
      <TextField id="email" name="email" label="Email address" type="email" autoComplete="email" autoCapitalize="none" required maxLength={254} error={fields.email} />
      <details className="rounded-xl border border-border p-4" open={fields.phone_number || fields.whatsapp_number ? true : undefined}>
        <summary className="cursor-pointer text-sm font-medium">Add a phone number <span className="font-normal text-muted">(optional)</span></summary>
        <div className="mt-4 grid gap-4">
          <p className="text-sm text-muted">Recommended for arranging pickup, but you can reserve with your verified email.</p>
          <div className="grid gap-2">
            <label htmlFor="calling-code" className="text-sm font-medium">Country code</label>
            <select id="calling-code" className="text-field" autoComplete="tel-country-code" value={country} onChange={(e) => setCountry(e.target.value)}>
              {callingCodes.map(({ region, code, label }) => <option key={region} value={region}>{label} ({code})</option>)}
            </select>
          </div>
          <TextField id="phone" label="Phone number" type="tel" autoComplete="tel-national" maxLength={64 - countryCode.length} hint="Enter at least two digits, without the selected country code. Leave blank to skip." value={phone} onChange={(e) => setPhone(e.target.value)} error={fields.phone_number} />
          {showWhatsapp && <TextField id="whatsapp" label="WhatsApp number (optional)" type="tel" maxLength={64} value={whatsapp ?? enteredPhone} onChange={(e) => setWhatsapp(e.target.value)} hint="We filled in your phone number. Change it or clear it if needed." error={fields.whatsapp_number} />}
        </div>
      </details>
      <Button type="submit" disabled={busy} className="w-full">{busy ? "Continuing…" : "Continue"}</Button>
    </fieldset>
    <p className="text-center text-sm text-muted">We’ll send an email to confirm it’s you. No password needed yet.</p>
    <p className="border-t border-border pt-5 text-center text-sm">Already have an account? <Link href={href("/sign-in")} className="text-link underline underline-offset-4">Sign in</Link></p>
  </form>;
}
