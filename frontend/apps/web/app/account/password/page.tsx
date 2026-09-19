import type { Metadata } from "next";
import { AccountScreen } from "../../../components/account-screen";

export const metadata: Metadata = { title: "Add a password" };
export default function PasswordPage() { return <AccountScreen passwordSetup />; }
