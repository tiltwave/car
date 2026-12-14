import Link from "next/link";
import type { ReactNode } from "react";

export function OwnerShell({ title, description, action, actionPlacement = "right", compact = false, children }: {
  title: string; description?: string; action?: ReactNode; children: ReactNode;
  actionPlacement?: "right" | "below-description";
  compact?: boolean;
}) {
  return <div className="flex flex-1 flex-col bg-band">
    <main id="main" className={`mx-auto w-full max-w-6xl flex-1 px-5 sm:px-8 ${compact ? "py-5 sm:py-6" : "py-9 sm:py-12"}`}>
      <div className={`${compact ? "mb-5" : "mb-8"} flex flex-wrap items-start justify-between gap-5`}>
        <div className="min-w-0 max-w-2xl"><h1 className="text-3xl font-semibold tracking-tight break-words sm:text-4xl">{title}</h1>
          {description && <p className={`${compact ? "mt-2" : "mt-3"} text-muted`}>{description}</p>}
          {action && actionPlacement === "below-description" && <div className="mt-5 flex flex-wrap gap-3">{action}</div>}
        </div>
        {actionPlacement === "right" && action}
      </div>
      {children}
    </main>
    <footer className="mx-auto flex w-full max-w-6xl flex-wrap justify-between gap-3 px-5 py-6 text-sm text-muted sm:px-8">
      <span>Car Sharing · Ethiopia</span><Link href="/design/themes" className="text-link underline underline-offset-4">Design themes</Link>
    </footer>
  </div>;
}
