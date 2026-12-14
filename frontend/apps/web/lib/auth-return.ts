import { searchContext } from "./public-navigation.ts";

// Only a reservation confirmation route is allowed, never an arbitrary redirect.
export function safeReservationReturn(value: string | null): string | null {
  if (!value) return null;
  const match = /^\/reserve\/([0-9a-f-]{36})(?:\?([^#]*))?$/i.exec(value);
  if (!match || !/^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i.test(match[1])) return null;
  const context = searchContext(new URLSearchParams(match[2] || ""));
  return `/reserve/${match[1]}${context ? `?${context}` : ""}`;
}
export function currentReservationReturn(): string | null {
  return typeof window === "undefined" ? null : safeReservationReturn(new URLSearchParams(window.location.search).get("next"));
}
export function withReservationReturn(path: string): string {
  const next = currentReservationReturn();
  return next ? `${path}?next=${encodeURIComponent(next)}` : path;
}
