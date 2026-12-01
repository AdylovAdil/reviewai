import { fileURLToPath } from "node:url";

const DEFAULT_REVIEWAI_API_URL = "http://127.0.0.1:8001";

export function createNextConfig(apiUrl = process.env.REVIEWAI_API_URL || DEFAULT_REVIEWAI_API_URL) {
  const parsedApiUrl = new URL(apiUrl);
  if (!["http:", "https:"].includes(parsedApiUrl.protocol)) {
    throw new Error("REVIEWAI_API_URL must use http or https.");
  }

  const backendUrl = apiUrl.replace(/\/+$/, "");
  return {
    async rewrites() {
      return [{ source: "/api/:path*", destination: `${backendUrl}/:path*` }];
    },
    turbopack: {
      root: fileURLToPath(new URL(".", import.meta.url)),
    },
  };
}

const nextConfig = createNextConfig();

export default nextConfig;
