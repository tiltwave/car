import Link from "next/link";
import type { ReactNode } from "react";

export function OwnerShell({ title, description, action, children }: {
  title: string; description?: string; action?: ReactNode; children: ReactNode;
}) {
  return <div className="flex min-h-svh flex-col bg-band">
    <header className="border-b border-border bg-canvas">
      <nav aria-label="Main" className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-3 px-5 py-4 sm:px-8">
        <Link href="/my-cars" className="flex min-h-11 items-center text-lg font-semibold tracking-tight">Car Sharing</Link>
        <div className="flex flex-wrap gap-2">
          <Link href="/my-cars" className="button button-quiet text-sm">My cars</Link>
          <Link href="/account" className="button button-quiet text-sm">My account</Link>
        </div>
      </nav>
    </header>
    <main id="main" className="mx-auto w-full max-w-6xl flex-1 px-5 py-9 sm:px-8 sm:py-12">
      <div className="mb-8 flex flex-wrap items-start justify-between gap-5">
        <div className="min-w-0 max-w-2xl"><h1 className="text-3xl font-semibold tracking-tight break-words sm:text-4xl">{title}</h1>
          {description && <p className="mt-3 text-muted">{description}</p>}</div>
        {action}
      </div>
      {children}
    </main>
    <footer className="mx-auto flex w-full max-w-6xl flex-wrap justify-between gap-3 px-5 py-6 text-sm text-muted sm:px-8">
      <span>Car Sharing · Ethiopia</span><Link href="/design/themes" className="text-link underline underline-offset-4">Design themes</Link>
    </footer>
  </div>;
}
