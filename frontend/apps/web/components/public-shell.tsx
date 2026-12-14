import Link from "next/link";
import type { ReactNode } from "react";

export function PublicShell({ children }: { children: ReactNode }) {
  return <div className="flex-1 bg-band">
    <main id="main" className="mx-auto max-w-6xl px-5 py-6 sm:px-8">{children}</main>
    <footer className="mx-auto flex max-w-6xl justify-between gap-3 px-5 py-6 text-sm text-muted sm:px-8"><span>Car Sharing · Ethiopia</span><Link href="/design/themes" className="text-link underline">Design themes</Link></footer>
  </div>;
}
