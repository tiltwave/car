// Edit this one configuration to change customer navigation across all pages.
export const siteNavigation = {
  home: { href: "/", label: "Car Sharing" },
  always: [{ href: "/", label: "Find a car" }],
  signedOut: { href: "/sign-in", label: "Sign in" },
  signedIn: [{ href: "/reservations", label: "My reservations" }],
  account: { href: "/account", label: "My account" },
  accountLinks: [
    { href: "/account", label: "Account overview" },
    { href: "/my-cars", label: "My cars" },
    { href: "/my-cars/new", label: "Add a car" },
  ],
} as const;

export const sessionChangedEvent = "carsharing:session-changed";
export const sessionInvalidEvent = "carsharing:session-invalid";

export function notifySession(kind: "changed" | "invalid") {
  if (typeof window !== "undefined") {
    // An invalidation signal only: no credentials, profile data or persisted flag.
    window.dispatchEvent(new Event(kind === "changed" ? sessionChangedEvent : sessionInvalidEvent));
  }
}
