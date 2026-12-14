import { Suspense } from "react";
import { SearchScreen } from "../../components/search-screen";

export const metadata = { title: "Search cars" };
export default function Page() {
  return <Suspense fallback={<main id="main" className="p-8">Loading search…</main>}><SearchScreen results /></Suspense>;
}
