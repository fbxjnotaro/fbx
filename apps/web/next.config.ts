import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

const withNextIntl = createNextIntlPlugin("./src/i18n/request.ts");

const apiInternalUrl = (process.env.API_INTERNAL_URL ?? "http://localhost:8000").replace(/\/$/, "");

const nextConfig: NextConfig = {
  // Next 16.2.7 still blocks HMR from 127.0.0.1 unless listed (localhost works).
  allowedDevOrigins: ["127.0.0.1"],
  // Core is reached same-origin, so its HttpOnly session cookie belongs to this site.
  async rewrites() {
    return [{ source: "/v1/:path*", destination: `${apiInternalUrl}/v1/:path*` }];
  },
};

export default withNextIntl(nextConfig);
