import type { Metadata } from "next";
import { EmailConfirmation } from "../../components/email-confirmation";

export const metadata: Metadata = { title: "Confirm your email" };
export default function VerifyPage() { return <EmailConfirmation />; }
