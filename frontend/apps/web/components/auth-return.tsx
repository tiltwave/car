"use client";
import { useEffect, useState } from "react";
import { currentReservationReturn } from "../lib/auth-return";

export function useReservationReturn() {
  const [next, setNext] = useState<string | null>(null);
  useEffect(() => { setNext(currentReservationReturn()); }, []);
  return { next, href: (path: string) => next ? `${path}?next=${encodeURIComponent(next)}` : path };
}
