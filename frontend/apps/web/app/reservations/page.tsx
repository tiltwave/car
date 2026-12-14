import type { Metadata } from "next";
import { ReservationsScreen } from "../../components/reservations-screen";
export const metadata: Metadata = { title: "My reservations", robots: { index: false, follow: false } };
export default function Page() { return <ReservationsScreen />; }
