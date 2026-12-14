import type { Metadata } from "next";
import { ReservationsScreen } from "../../../components/reservations-screen";
export const metadata: Metadata = { title: "Reservation details", robots: { index: false, follow: false } };
export default async function Page({ params }: { params: Promise<{ id: string }> }) { return <ReservationsScreen id={(await params).id} />; }
