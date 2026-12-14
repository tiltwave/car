import type { components } from "./schema.d.ts";

// Generated contracts, shared operations, and an injected transport. Browser cookies/CSRF
// stay in the web adapter; a future Expo adapter can use secure native token storage.
type Schemas = components["schemas"];
export type Account = Schemas["Profile"];
export type Registration = Schemas["Registration"];
export type Redemption = Schemas["Redeem"];
export type LoginResult = Schemas["LoginResponse"];
export type ChallengeResult = Schemas["ChallengeResponse"];
export type Transport = <T>(path: string, method: "GET" | "POST" | "PATCH" | "PUT", body?: unknown) => Promise<T>;

export function createAccountApi(request: Transport) {
  return {
    publicProfile: (id: string) => request<Schemas["PublicProfile"]>(`profiles/${encodeURIComponent(id)}/`, "GET"),
    register: (data: Registration) => request<ChallengeResult>("register/", "POST", data),
    requestEmail: (email: string) => request<ChallengeResult>("email/request/", "POST", { email }),
    redeem: (data: Redemption) => request<LoginResult>("email/redeem/", "POST", data),
    login: (data: Schemas["PasswordLogin"]) => request<LoginResult>("login/", "POST", data),
    me: () => request<Account>("me/", "GET"),
    setPassword: (data: Schemas["PasswordSetup"]) => request<Schemas["Message"]>("me/password/", "POST", data),
    logout: () => request<Schemas["Message"]>("logout/", "POST"),
  };
}

export class ApiError extends Error {
  readonly status: number;
  readonly fields: Record<string, string>;
  constructor(status: number, payload: unknown) {
    const fields: Record<string, string> = {};
    if (payload && typeof payload === "object" && !Array.isArray(payload)) {
      for (const [key, value] of Object.entries(payload)) {
        const strings = Array.isArray(value) ? value.filter((item) => typeof item === "string") : [value];
        if (strings.every((item) => typeof item === "string")) fields[key] = strings.join(" ");
      }
    }
    const detail = fields.detail || fields.non_field_errors || (Array.isArray(payload) ? payload.filter((item) => typeof item === "string").join(" ") : "");
    super(detail || (status === 400 ? "Please check the information below." : "Unable to complete the request. Please try again."));
    this.name = "ApiError";
    this.status = status;
    this.fields = fields;
  }
}
