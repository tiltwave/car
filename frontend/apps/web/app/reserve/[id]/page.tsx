import type { Metadata } from "next";
import { ReserveScreen } from "../../../components/reserve-screen";
import { paramsFromRecord, searchContext } from "../../../lib/public-navigation";
export const metadata: Metadata = { title: "Review reservation", robots: { index: false, follow: false } };
export default async function Page({ params, searchParams }: { params: Promise<{ id: string }>; searchParams: Promise<Record<string, string | string[] | undefined>> }) {
  const id = (await params).id;
  const context = searchContext(paramsFromRecord(await searchParams));
  return <ReserveScreen key={`${id}:${context}`} id={id} context={context} />;
}
