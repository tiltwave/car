import type { Metadata } from "next";
import { EmailConfirmation } from "../../../components/email-confirmation";

export const metadata: Metadata = { title: "Email sign-in", referrer: "no-referrer" };
export default function EmailPage() { return <EmailConfirmation link />; }
