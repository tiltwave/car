"use client";
import Link from "next/link";
import { Button, Card } from "../../../components/ui";
import { PublicShell } from "../../../components/public-shell";

export default function ErrorPage({ reset }: { reset: () => void }) {
  return <PublicShell><Card><h1 className="text-2xl font-semibold">Unable to load this owner</h1><p className="mt-3">Please check your connection and try again.</p><Button onClick={reset} className="mt-5">Try again</Button><Link href="/search" className="button button-quiet">Search cars</Link></Card></PublicShell>;
}
