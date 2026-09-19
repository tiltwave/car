"use client";

import { createContext, useContext, useState, type ReactNode } from "react";
import { resolveThemeId, type ThemeId } from "@carsharing/design";
import { themePreferenceCookie } from "../lib/theme";

const ThemeContext = createContext<{
  themeId: ThemeId;
  selectTheme: (value: ThemeId) => void;
} | null>(null);

export function ThemeProvider({ initialTheme, children }: {
  initialTheme: ThemeId;
  children: ReactNode;
}) {
  const [themeId, setThemeId] = useState(initialTheme);

  function selectTheme(value: ThemeId) {
    const nextTheme = resolveThemeId(value);
    document.documentElement.dataset.theme = nextTheme;
    setThemeId(nextTheme);
    // This cookie is a non-sensitive visual preference, never an auth credential.
    try {
      document.cookie = themePreferenceCookie(nextTheme, location.protocol === "https:");
    } catch {
      // A browser privacy policy may reject storage. The current page still switches.
    }
  }

  return <ThemeContext.Provider value={{ themeId, selectTheme }}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
  const context = useContext(ThemeContext);
  if (!context) throw new Error("useTheme must be used within ThemeProvider");
  return context;
}
