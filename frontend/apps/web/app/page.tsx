import { Suspense } from "react";
import { SearchScreen } from "../components/search-screen";

export const metadata = { title: "Find a car" };
export default function Page() {
  return <Suspense fallback={<main id="main" className="p-8">Loading search…</main>}><SearchScreen /></Suspense>;
}
