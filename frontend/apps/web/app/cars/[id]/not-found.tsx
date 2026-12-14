import Link from "next/link";
import { PublicShell } from "../../../components/public-shell";
import { Card } from "../../../components/ui";

export default function NotFound() {
  return <PublicShell><Card><h1 className="text-2xl font-semibold">Car unavailable</h1><p className="mt-3">This listing is not currently public. Please choose another car.</p><Link href="/search" className="button button-primary mt-5">Search cars</Link></Card></PublicShell>;
}
