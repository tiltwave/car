import type { Metadata } from "next";
import { cookies } from "next/headers";
import { resolveThemeId } from "@carsharing/design";
import { ThemeProvider } from "../components/theme-provider";
import { SiteHeader } from "../components/site-header";
import { themeCookieName, themeStyleSheet } from "../lib/theme";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "Car Sharing", template: "%s · Car Sharing" },
  description: "Your account for car sharing in Ethiopia.",
  robots: { index: false, follow: false },
};

export default async function RootLayout({ children }: { children: React.ReactNode }) {
  const themeId = resolveThemeId((await cookies()).get(themeCookieName)?.value);
  return (
    <html lang="en" data-theme={themeId}>
      <head><style id="carsharing-theme-tokens">{themeStyleSheet}</style></head>
      <body className="flex min-h-svh flex-col">
        <ThemeProvider initialTheme={themeId}>
          <a href="#main" className="skip-link">Skip to content</a>
          <SiteHeader />
          {children}
        </ThemeProvider>
      </body>
    </html>
  );
}
