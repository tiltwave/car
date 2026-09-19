import { resolveThemeId, themes, themeIds, type Theme } from "@carsharing/design";

export const themeCookieName = "carsharing-ui-theme";
const kebab = (name: string) => name.replace(/[A-Z]/g, (letter) => `-${letter.toLowerCase()}`);

/** Web adapter; shared tokens stay framework-independent for the future Expo app. */
export function themeVariables(theme: Theme): Record<string, string> {
  return Object.fromEntries([
    ...Object.entries(theme.colors).map(([key, value]) => [`--ui-${kebab(key)}`, value]),
    ...Object.entries(theme.radius).map(([key, value]) => [`--ui-radius-${key}`, `${value}px`]),
  ]);
}

export const themeStyleSheet = themeIds.map((id) => (
  `:root[data-theme="${id}"]{${Object.entries(themeVariables(themes[id]))
    .map(([key, value]) => `${key}:${value}`).join(";")}}`
)).join("\n");

export function themePreferenceCookie(value: unknown, secure: boolean): string {
  return `${themeCookieName}=${resolveThemeId(value)}; Path=/; Max-Age=31536000; SameSite=Lax${secure ? "; Secure" : ""}`;
}
