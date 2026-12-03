import type { NextConfig } from "next";

// The browser only ever talks to this app; /api/* is proxied to FastAPI.
// Keeping it same-origin means the httpOnly auth cookies are first-party
// (no CORS or SameSite=None needed), locally and when deployed on Vercel.
const BACKEND_URL = process.env.BACKEND_URL ?? "http://127.0.0.1:8010";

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
