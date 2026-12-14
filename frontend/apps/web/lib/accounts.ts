import { ApiError, createAccountApi, type Transport } from "@carsharing/api-client";
import { notifySession } from "./site-navigation.ts";

export function createWebTransport(fetcher: typeof fetch = fetch, namespace: "accounts" | "vehicles" | "reservations" = "accounts", sessionNotice = notifySession): Transport {
  async function json<T>(path: string, init?: RequestInit): Promise<T> {
    let response: Response;
    try {
      // Next's web URLs omit the trailing slash; the rewrite restores Django's slash.
      response = await fetcher(path.replace(/\/(?=\?|$)/, ""), {
        ...init, credentials: "same-origin", cache: "no-store", signal: AbortSignal.timeout(init?.body instanceof FormData ? 120000 : 20000),
      });
    } catch {
      throw new Error("Cannot reach Car Sharing. Check your connection and try again.");
    }
    const data: unknown = await response.json().catch(() => null);
    if (!response.ok) {
      if (response.status === 401) sessionNotice("invalid");
      throw new ApiError(response.status, data);
    }
    if (!data) throw new Error("The service returned an unexpected response. Please try again.");
    return data as T;
  }
  return async <T>(path: string, method: Parameters<Transport>[1], body?: unknown): Promise<T> => {
    const url = `/api/v1/${namespace}/${path}`;
    if (method === "GET") return json<T>(url);
    // Fetch afresh before each write: login rotates CSRF and another tab can rotate it too.
    // Do not retry writes automatically; a lost response may already have consumed a code.
    const { csrf_token } = await json<{ csrf_token: string }>("/api/v1/accounts/csrf/");
    const result = await json<T>(url, {
      method,
      headers: body instanceof FormData ? { "X-CSRFToken": csrf_token } : { "Content-Type": "application/json", "X-CSRFToken": csrf_token },
      body: body instanceof FormData ? body : JSON.stringify(body ?? {}),
    });
    if (namespace === "accounts" && ["login/", "logout/", "email/redeem/"].includes(path)) sessionNotice("changed");
    return result;
  };
}

export const accounts = createAccountApi(createWebTransport());

export function errorMessage(error: unknown): string {
  if (error instanceof ApiError) {
    if (error.message === "invalid_challenge") return "This code or link is invalid, expired, or already used. Check the code or request a new email.";
    if (error.status === 429) return "Too many attempts. Please wait before trying again.";
    if (error.status === 401) return "Unable to sign in. Check your email and password, or sign in with email instead.";
    if (error.status === 403) return "The security check failed. Make sure cookies are enabled, then try again.";
    if (error.status >= 500) return "Car Sharing is temporarily unavailable. Please try again shortly.";
    const fields = Object.keys(error.fields).filter((key) => !["detail", "non_field_errors"].includes(key));
    if (fields.length) return "Please check the highlighted information below.";
  }
  return error instanceof Error ? error.message : "Something went wrong. Please try again.";
}
