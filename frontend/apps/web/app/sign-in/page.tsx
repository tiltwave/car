import type { Metadata } from "next";
import { AuthShell } from "../../components/auth-shell";
import { SignInForm } from "../../components/sign-in-form";

export const metadata: Metadata = { title: "Sign in" };
export default function SignInPage() {
  return <AuthShell title="Welcome back" description="Sign in to your Car Sharing account."><SignInForm /></AuthShell>;
}
