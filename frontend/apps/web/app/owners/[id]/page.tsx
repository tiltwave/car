import Link from "next/link";
import { notFound } from "next/navigation";
import { ApiError } from "@carsharing/api-client";
import { publicAccounts, publicVehicles } from "../../../lib/public-server";
import { paramsFromRecord, publicCarHref, resultsHref, searchContext } from "../../../lib/public-navigation";
import { PublicShell } from "../../../components/public-shell";
import { Card } from "../../../components/ui";

export const metadata = { title: "Owner profile" };
export default async function Page({ params, searchParams }: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { id } = await params;
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)) notFound();
  const query = paramsFromRecord(await searchParams);
  const context = searchContext(query);
  const page = Number(query.get("owner_page") || 1);
  if (!Number.isSafeInteger(page) || page < 1) notFound();
  try {
    const [owner, cars] = await Promise.all([publicAccounts.publicProfile(id), publicVehicles.ownerListings(id, page)]);
    const pageHref = (number: number) => `/owners/${id}?${context}${context ? "&" : ""}owner_page=${number}`;
    return <PublicShell>
      <Link href={resultsHref(context)} className="mb-4 inline-flex min-h-11 items-center text-link">← Back to results</Link>
      <h1 className="text-3xl font-semibold break-words">{owner.name}</h1>
      <h2 className="mt-2 mb-6 text-lg text-muted">Cars from this owner</h2>
      <p className="mb-5 text-sm text-muted">Public listings. Open a car to check its schedule and total cost for your dates.</p>
      {cars.results.length === 0 && <Card>No public cars are currently listed by this owner.</Card>}
      <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">{cars.results.map(car => <article key={car.id} className="overflow-hidden rounded-card border border-border bg-card">
        <Link href={publicCarHref(car.id, context)}>
          {car.photos[0] && <img src={car.photos[0].url.replace(/\/$/, "")} width={car.photos[0].width} height={car.photos[0].height} loading="lazy" alt={`${car.make} ${car.model}`} className="aspect-[4/3] w-full object-cover" />}
          <div className="p-5"><h3 className="text-xl font-semibold">{car.make} {car.model} ({car.model_year})</h3><p className="mt-2 text-muted">{car.neighborhood} · {car.city}</p><p className="mt-4 text-link">View details →</p></div>
        </Link>
      </article>)}</div>
      {(cars.previous || cars.next) && <nav aria-label="Owner car pages" className="mt-6 flex items-center justify-center gap-4">
        {cars.previous && <Link className="button button-secondary" href={pageHref(page - 1)}>Previous</Link>}<span>Page {page}</span>{cars.next && <Link className="button button-secondary" href={pageHref(page + 1)}>Next</Link>}
      </nav>}
    </PublicShell>;
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
}
