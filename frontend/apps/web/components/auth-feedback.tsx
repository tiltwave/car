"use client";

import { useEffect, useRef } from "react";

export function FormError({ message }: { message: string }) {
  const ref = useRef<HTMLDivElement>(null);
  useEffect(() => { if (message) ref.current?.focus(); }, [message]);
  if (!message) return null;
  return <div ref={ref} tabIndex={-1} role="alert" className="rounded-xl bg-error-surface p-4 text-sm text-error">{message}</div>;
}

export function DevelopmentEmailNote() {
  if (process.env.NODE_ENV !== "development") return null;
  return <p className="rounded-xl bg-band p-3 text-xs text-muted">Local development: emails are saved privately in <code>backend/.local-emails/</code>, not sent to an inbox. Open the newest email file on your computer.</p>;
}
