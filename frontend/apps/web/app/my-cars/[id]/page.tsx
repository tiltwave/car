import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { VehicleDetail } from "../../../components/vehicle-detail";

export const metadata: Metadata = { title: "Manage car" };
export default async function Page({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  if (!/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(id)) notFound();
  return <VehicleDetail key={id} id={id} />;
}
