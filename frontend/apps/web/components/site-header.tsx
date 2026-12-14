"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useId, useRef, useState } from "react";
import { accounts } from "../lib/accounts";
import { siteNavigation, sessionChangedEvent, sessionInvalidEvent } from "../lib/site-navigation";
import { Button } from "./ui";

export function SiteHeader() {
  const pathname = usePathname();
  const [signedIn, setSignedIn] = useState(false);
  const [open, setOpen] = useState(false);
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const panel = useRef<HTMLDivElement>(null);
  const panelId = useId();

  useEffect(() => {
    let sequence = 0;
    let disposed = false;
    const invalidate = () => { ++sequence; setSignedIn(false); setOpen(false); };
    const check = async () => {
      const current = ++sequence;
      try {
        await accounts.me();
        if (!disposed && current === sequence) setSignedIn(true);
      } catch {
        if (!disposed && current === sequence) { setSignedIn(false); setOpen(false); }
      }
    };
    const changed = () => { invalidate(); void check(); };
    const visible = () => { if (document.visibilityState === "visible") void check(); };
    invalidate();
    window.addEventListener(sessionInvalidEvent, invalidate);
    window.addEventListener(sessionChangedEvent, changed);
    window.addEventListener("focus", check);
    window.addEventListener("pageshow", check);
    document.addEventListener("visibilitychange", visible);
    void check();
    return () => {
      disposed = true; ++sequence;
      window.removeEventListener(sessionInvalidEvent, invalidate);
      window.removeEventListener(sessionChangedEvent, changed);
      window.removeEventListener("focus", check);
      window.removeEventListener("pageshow", check);
      document.removeEventListener("visibilitychange", visible);
    };
  }, [pathname]);

  useEffect(() => {
    if (!open) return;
    const outside = (event: Event) => {
      if (!root.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", outside);
    document.addEventListener("focusin", outside);
    return () => {
      document.removeEventListener("pointerdown", outside);
      document.removeEventListener("focusin", outside);
    };
  }, [open]);

  return <header className="relative z-40 border-b border-border bg-canvas">
    <nav aria-label="Main" className="mx-auto flex max-w-6xl flex-wrap items-center gap-x-3 gap-y-1 px-5 py-3 sm:px-8">
      <Link href={siteNavigation.home.href} className="flex min-h-11 items-center text-lg font-semibold tracking-tight">{siteNavigation.home.label}</Link>
      {siteNavigation.always.map(link => <Link key={link.href} href={link.href}
        className="button button-quiet px-2 text-sm">{link.label}</Link>)}
      {signedIn && siteNavigation.signedIn.map(link => <Link key={link.href} href={link.href}
        aria-current={pathname === link.href ? "page" : undefined}
        className="button button-quiet px-2 text-sm">{link.label}</Link>)}
      {signedIn ? <div ref={root} className="relative ml-auto flex items-center rounded-xl bg-band" onKeyDown={event => {
        if (event.key === "Escape" && open) { event.preventDefault(); setOpen(false); trigger.current?.focus(); }
      }}>
        <Link href={siteNavigation.account.href} onClick={() => setOpen(false)}
          aria-current={pathname === siteNavigation.account.href ? "page" : undefined}
          className="button button-quiet rounded-l-xl rounded-r-none px-3 text-sm">{siteNavigation.account.label}</Link>
        <Button ref={trigger} variant="quiet" className="min-w-11 rounded-l-none rounded-r-xl border-l border-border px-0 text-sm"
          aria-label="My account options" aria-expanded={open} aria-controls={panelId}
          onClick={() => setOpen(!open)} onKeyDown={event => {
            if (event.key === "ArrowDown") {
              event.preventDefault(); setOpen(true);
              requestAnimationFrame(() => panel.current?.querySelector<HTMLAnchorElement>("a")?.focus());
            }
          }}><span aria-hidden="true">▾</span></Button>
        <div ref={panel} id={panelId} hidden={!open} role="group" aria-label="My account navigation"
          className="absolute right-0 top-full z-50 mt-2 w-52 max-w-[calc(100vw-2.5rem)] rounded-2xl border border-border bg-canvas p-2 shadow-lg">
          {siteNavigation.accountLinks.map(link => <Link key={link.href} href={link.href} onClick={() => setOpen(false)}
            aria-current={pathname === link.href ? "page" : undefined}
            className="flex min-h-11 items-center rounded-lg px-3 py-2 text-sm text-ink hover:bg-elevated">{link.label}</Link>)}
        </div>
      </div> : <Link href={siteNavigation.signedOut.href} className="button button-quiet ml-auto px-3 text-sm">{siteNavigation.signedOut.label}</Link>}
    </nav>
  </header>;
}
