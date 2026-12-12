import type { NextConfig } from "next";

const config: NextConfig = {
  allowedDevOrigins: ["127.0.0.1", "localhost"],
  async rewrites() {
    const origin = process.env.API_ORIGIN ?? "http://127.0.0.1:8000";
    return [
      { source: "/api/v1/:path*", destination: `${origin}/api/v1/:path*` },
      {
        source: "/api/developer/v1/:path*",
        destination: `${origin}/api/developer/v1/:path*`,
      },
    ];
  },
};
export default config;
