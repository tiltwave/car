import { notFound } from "next/navigation";
import { ApiError } from "@carsharing/api-client";
import { publicVehicles } from "../../../lib/public-server";
import { paramsFromRecord, searchContext } from "../../../lib/public-navigation";
import { PublicCarDetail } from "../../../components/public-car-detail";
import { PublicShell } from "../../../components/public-shell";

export const metadata = { title: "Car details" };
export default async function Page({ params, searchParams }: {
  params: Promise<{ id: string }>;
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const { id } = await params;
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)) notFound();
  const context = searchContext(paramsFromRecord(await searchParams));
  try {
    const [car, options] = await Promise.all([publicVehicles.publicGet(id), publicVehicles.options()]);
    return <PublicShell><PublicCarDetail key={`${id}?${context}`} car={car} options={options} context={context} /></PublicShell>;
  } catch (error) {
    if (error instanceof ApiError && error.status === 404) notFound();
    throw error;
  }
}
