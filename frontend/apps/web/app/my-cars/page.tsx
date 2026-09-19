import type { Metadata } from "next";
import { MyCars } from "../../components/my-cars";

export const metadata: Metadata = { title: "My cars" };
export default function Page() { return <MyCars />; }
