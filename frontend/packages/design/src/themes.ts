/** Platform-neutral design values. No React, browser APIs, CSS, or business rules. */
export type Theme = {
  name: string;
  description: string;
  colors: {
    canvas: string;
    band: string;
    card: string;
    elevated: string;
    primary: string;
    primaryHover: string;
    onPrimary: string;
    link: string;
    text: string;
    muted: string;
    border: string;
    controlBorder: string;
    focus: string;
    accent: string;
    onAccent: string;
    inverse: string;
    onInverse: string;
    success: string;
    successSurface: string;
    error: string;
    errorSurface: string;
    warning: string;
    warningSurface: string;
    info: string;
    infoSurface: string;
  };
  /** Unitless values can be used directly by React Native. Web adapters add px. */
  radius: { button: number; card: number; input: number };
};

export const themes = {
  "apple-inspired": {
    name: "Apple Inspired",
    description: "Clear blue. Quiet neutrals. A little more room to breathe.",
    colors: {
      canvas: "#FFFFFF",
      band: "#F5F5F7",
      card: "#FAFAFC",
      elevated: "#E8E8ED",
      primary: "#0071E3",
      // The brighter reference hover (#0077ED) falls below 4.5:1 with small white
      // text. Use the supplied darker blue variant for an accessible hover.
      primaryHover: "#006EDB",
      onPrimary: "#FFFFFF",
      link: "#0066CC",
      text: "#1D1D1F",
      muted: "#6E6E73",
      border: "#E8E8ED",
      controlBorder: "#86868B",
      focus: "#0066CC",
      accent: "#1D1D1F",
      onAccent: "#F5F5F7",
      inverse: "#1D1D1F",
      onInverse: "#F5F5F7",
      success: "#216E39",
      successSurface: "#EEF7F0",
      error: "#B42318",
      errorSurface: "#FFF1F0",
      warning: "#854D0E",
      warningSurface: "#FFFBEB",
      info: "#0055AA",
      infoSurface: "#EFF6FF",
    },
    radius: { button: 980, card: 24, input: 12 },
  },
  "teal-classic": {
    name: "Teal Classic",
    description: "Deep teal. Slate text. A warm amber highlight.",
    colors: {
      canvas: "#F8FAFC",
      band: "#F1F5F9",
      card: "#FFFFFF",
      elevated: "#E2E8F0",
      primary: "#0F766E",
      primaryHover: "#115E59",
      onPrimary: "#FFFFFF",
      link: "#0F766E",
      text: "#0F172A",
      muted: "#475569",
      border: "#E2E8F0",
      controlBorder: "#64748B",
      focus: "#0F766E",
      accent: "#F59E0B",
      onAccent: "#0F172A",
      inverse: "#0F172A",
      onInverse: "#F8FAFC",
      success: "#166534",
      successSurface: "#F0FDF4",
      error: "#B42318",
      errorSurface: "#FFF1F0",
      warning: "#854D0E",
      warningSurface: "#FFFBEB",
      info: "#115E59",
      infoSurface: "#F0FDFA",
    },
    radius: { button: 12, card: 16, input: 10 },
  },
} as const satisfies Record<string, Theme>;

export type ThemeId = keyof typeof themes;
export const themeIds = Object.keys(themes) as ThemeId[];
/** Change this one value to change the default for visitors with no preference. */
export const defaultThemeId: ThemeId = "apple-inspired";

export function resolveThemeId(value: unknown): ThemeId {
  return typeof value === "string" && Object.hasOwn(themes, value)
    ? value as ThemeId
    : defaultThemeId;
}
