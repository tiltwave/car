import type { Metadata } from "next";
import { VehicleEditor } from "../../../components/vehicle-editor";

export const metadata: Metadata = { title: "Add a car" };
export default function Page() { return <VehicleEditor />; }
