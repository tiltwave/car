"use client";

import Link from "next/link";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "@carsharing/api-client";
import { accounts } from "../lib/accounts";
import { vehicleError } from "../lib/vehicles";
import { FormError } from "./auth-feedback";
import { Button, Card } from "./ui";

// Keep private data out of SSR/cache/browser storage. Ignore stale reads after an
// action or navigation; clear it when authentication fails or the account changes.
export function useOwnerResource<T>(loader: () => Promise<T>, refreshOnFocus = true) {
  const [data, setValue] = useState<T | null>(null);
  const [accountId, setAccountId] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [loading, setLoading] = useState(true);
  const sequence = useRef(0);
  const identity = useRef<string | null>(null);
  const reload = useCallback(async () => {
    const current = ++sequence.current;
    setLoading(true); setError(null);
    try {
      const account = await accounts.me();
      const result = await loader();
      if (current !== sequence.current) return;
      identity.current = account.id; setAccountId(account.id); setValue(result);
    } catch (failure) {
      if (current !== sequence.current) return;
      setValue(null); setError(failure);
    } finally { if (current === sequence.current) setLoading(false); }
  }, [loader]);
  const fail = useCallback((failure: unknown) => {
    ++sequence.current; setLoading(false); setError(failure);
    if (failure instanceof ApiError && failure.status === 401) setValue(null);
  }, []);
  useEffect(() => {
    void reload();
    const onFocus = async () => {
      if (refreshOnFocus) { void reload(); return; }
      // An editor keeps its original revision and inputs; focus never overwrites
      // unsaved work. Still remove the editor after logout or account switching.
      const current = sequence.current;
      try {
        const account = await accounts.me();
        if (current === sequence.current && identity.current && account.id !== identity.current) {
          fail(new ApiError(401, { detail: "Account changed. Sign in again." }));
        }
      } catch (failure) {
        if (current === sequence.current && failure instanceof ApiError && failure.status === 401) fail(failure);
      }
    };
    window.addEventListener("focus", onFocus); window.addEventListener("pageshow", onFocus);
    return () => { ++sequence.current; window.removeEventListener("focus", onFocus); window.removeEventListener("pageshow", onFocus); };
  }, [reload, refreshOnFocus, fail]);
  const setData = (value: T | ((previous: T | null) => T | null)) => { ++sequence.current; setValue(value); setError(null); setLoading(false); };
  return { data, accountId, error, loading, reload, setData, fail };
}

export function OwnerResourceState({ error, loading, retry }: { error: unknown; loading: boolean; retry: () => void }) {
  const signedOut = error instanceof ApiError && error.status === 401;
  return <Card className="max-w-2xl border border-border">
    {loading ? <p role="status" className="text-muted">Loading your cars…</p> : <div className="grid gap-5">
      <FormError message={error ? vehicleError(error) : "Unable to load this page."} />
      {signedOut ? <Link href="/sign-in" className="button button-primary justify-self-start">Sign in</Link> : <Button className="justify-self-start" onClick={retry}>Try again</Button>}
      <Link href="/my-cars" className="text-link underline underline-offset-4">Back to My cars</Link>
    </div>}
  </Card>;
}
