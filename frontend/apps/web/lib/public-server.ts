import "server-only";
import { ApiError, createAccountApi, type Transport } from "@carsharing/api-client";
import { createVehicleApi } from "@carsharing/api-client/vehicles";

// Public API requests only: do not forward cookies or authentication to SSR.
function publicTransport(namespace: "vehicles" | "accounts"): Transport {
  return async <T>(path: string, method: Parameters<Transport>[1]): Promise<T> => {
    if (method !== "GET") throw new Error("Public rendering is read-only.");
    const origin = process.env.BACKEND_ORIGIN || "http://127.0.0.1:8000";
    const response = await fetch(`${origin}/api/v1/${namespace}/${path}`, {
      cache: "no-store", signal: AbortSignal.timeout(20000),
    });
    const data: unknown = await response.json().catch(() => null);
    if (!response.ok) throw new ApiError(response.status, data);
    if (!data) throw new Error("Unable to load public information.");
    return data as T;
  };
}

export const publicVehicles = createVehicleApi(publicTransport("vehicles"));
export const publicAccounts = createAccountApi(publicTransport("accounts"));
