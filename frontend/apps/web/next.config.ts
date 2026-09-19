import type { NextConfig } from "next";

const nextConfig: NextConfig = {
  experimental: { proxyClientMaxBodySize: "12mb" },
  transpilePackages: ["@carsharing/design", "@carsharing/api-client"],
  poweredByHeader: false,
  // Temporary until the customer home page is implemented.
  async redirects() {
    return [{ source: "/", destination: "/sign-in", permanent: false }];
  },
  async rewrites() {
    const backend = process.env.BACKEND_ORIGIN || "http://127.0.0.1:8000";
    const url = new URL(backend);
    if (!["http:", "https:"].includes(url.protocol) || url.pathname !== "/" || url.search || url.hash || url.username || url.password) {
      throw new Error("BACKEND_ORIGIN must be an HTTP(S) origin without a path or credentials.");
    }
    return ["accounts", "vehicles"].map((namespace) => ({
      source: `/api/v1/${namespace}/:path*`, destination: `${url.origin}/api/v1/${namespace}/:path*/`,
    }));
  },
  async headers() {
    return [{ source: "/:path*", headers: [{ key: "Referrer-Policy", value: "no-referrer" }] }];
  },
  // Separate artifacts so a build/check never overwrites a running dev preview.
  distDir: process.env.NODE_ENV === "development" ? ".next-dev" : ".next",
};

export default nextConfig;
