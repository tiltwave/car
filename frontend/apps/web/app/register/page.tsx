import type { Metadata } from "next";
import { AuthShell } from "../../components/auth-shell";
import { RegistrationForm } from "../../components/registration-form";

export const metadata: Metadata = { title: "Create an account" };
export default function RegisterPage() {
  return <AuthShell title="Create your account" eyebrow="Welcome to Car Sharing" description="Start with just your name and email. We’ll take it from there."><RegistrationForm /></AuthShell>;
}
