import type { NextConfig } from "next";
import { normalizeBackendUrl } from "./backend-url";

// The browser only ever talks to this app; /api/* is proxied to FastAPI.
// Keeping it same-origin means the httpOnly auth cookies are first-party
// (no CORS or SameSite=None needed), locally and when deployed on Vercel.
// A trailing slash or "/api" typed into the setting is cleaned up (it would otherwise 404 every call).
const BACKEND_URL = normalizeBackendUrl(process.env.BACKEND_URL);

const nextConfig: NextConfig = {
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${BACKEND_URL}/api/:path*` }];
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
};

export default nextConfig;
