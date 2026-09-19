import Link from "next/link";
import type { ReactNode } from "react";
import { Card } from "./ui";

export function AuthShell({ title, eyebrow, description, children }: {
  title: string; eyebrow?: string; description?: string; children: ReactNode;
}) {
  return <div className="flex min-h-svh flex-col bg-band">
    <header className="border-b border-border bg-canvas">
      <nav aria-label="Main" className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-5 py-4 sm:px-8">
        <Link href="/sign-in" className="flex min-h-11 items-center gap-3 text-lg font-semibold tracking-tight">
          <svg aria-hidden="true" viewBox="0 0 32 32" className="h-8 w-8 text-primary" fill="none" stroke="currentColor" strokeWidth="2">
            <path d="m6 13 3-7h14l3 7M5 13h22v11H5zM9 24v3m14-3v3M8 18h4m8 0h4" strokeLinejoin="round" strokeLinecap="round" />
          </svg>Car Sharing
        </Link>
        <Link href="/sign-in" className="button button-quiet text-sm">Sign in</Link>
      </nav>
    </header>
    <main id="main" className="mx-auto grid w-full max-w-6xl flex-1 items-center gap-10 px-5 py-10 sm:px-8 sm:py-16 lg:grid-cols-[1.05fr_1fr] lg:gap-20">
      <Card className="w-full max-w-lg border border-border">
        {eyebrow && <p className="mb-3 text-xs font-semibold tracking-widest text-muted uppercase">{eyebrow}</p>}
        <h1 className="text-3xl font-semibold tracking-tight break-words">{title}</h1>
        {description && <p className="mt-3 leading-relaxed text-muted">{description}</p>}
        <div className="mt-7">{children}</div>
      </Card>
      <section className="max-w-lg lg:justify-self-end">
        <p className="mb-5 text-xs font-semibold tracking-[0.18em] text-muted uppercase">Car sharing. Made simple.</p>
        <h2 className="text-4xl leading-[1.08] font-semibold tracking-tight sm:text-5xl lg:text-6xl">Your next journey<br /><span className="text-primary">starts here.</span></h2>
        <p className="mt-6 max-w-sm text-lg leading-relaxed text-muted">One account to rent a car or share yours. At your own pace.</p>
        <div className="mt-8 hidden items-center gap-3 text-sm text-muted sm:flex"><span aria-hidden="true" className="h-px w-10 bg-border" />Built for journeys in Ethiopia.</div>
      </section>
    </main>
    <footer className="mx-auto flex w-full max-w-6xl flex-wrap justify-between gap-3 px-5 py-6 text-xs text-muted sm:px-8">
      <span>Car Sharing · Ethiopia</span><Link className="text-link underline underline-offset-4" href="/design/themes">Design themes</Link>
    </footer>
  </div>;
}
