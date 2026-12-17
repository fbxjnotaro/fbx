import type { NextConfig } from "next";
import createNextIntlPlugin from "next-intl/plugin";

const withNextIntl = createNextIntlPlugin("./src/i18n/request.ts");

const nextConfig: NextConfig = {
  // Next 16.2.7 still blocks HMR from 127.0.0.1 unless listed (localhost works).
  allowedDevOrigins: ["127.0.0.1"],
};

export default withNextIntl(nextConfig);
