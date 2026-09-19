import type { Redemption } from "@carsharing/api-client";

const uuid = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;
export function challengeFromFragment(fragment: string): string | null {
  const params = new URLSearchParams(fragment.replace(/^#/, ""));
  const value = params.get("challenge_id") || "";
  return params.getAll("challenge_id").length === 1 && uuid.test(value) ? value : null;
}

export function linkFromFragment(fragment: string): Redemption | null {
  const params = new URLSearchParams(fragment.replace(/^#/, ""));
  const challenge_id = challengeFromFragment(fragment);
  const purpose = params.get("purpose");
  const token = params.get("token") || "";
  if (!challenge_id || !["verify", "login", "reactivate"].includes(purpose || "") ||
      !/^[A-Za-z0-9_-]{32,128}$/.test(token) || params.getAll("token").length !== 1 || params.getAll("purpose").length !== 1) return null;
  return { challenge_id, purpose: purpose as Redemption["purpose"], token, client: "web", confirm_reactivation: false };
}
