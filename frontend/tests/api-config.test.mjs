import assert from "node:assert/strict";
import test from "node:test";

import { createNextConfig } from "../next.config.mjs";

test("proxies API requests to the default local backend on port 8001", async () => {
  const configuredUrl = process.env.REVIEWAI_API_URL;
  delete process.env.REVIEWAI_API_URL;
  try {
    const config = createNextConfig();
    const rewrites = await config.rewrites();
    assert.deepEqual(rewrites, [{
      source: "/api/:path*",
      destination: "http://127.0.0.1:8001/:path*",
    }]);
  } finally {
    if (configuredUrl === undefined) delete process.env.REVIEWAI_API_URL;
    else process.env.REVIEWAI_API_URL = configuredUrl;
  }
});

test("uses a configured API URL and removes its trailing slash", async () => {
  const config = createNextConfig("https://review-api.example.test/");
  const rewrites = await config.rewrites();

  assert.equal(rewrites[0].destination, "https://review-api.example.test/:path*");
});

test("rejects unsupported API URL protocols", () => {
  assert.throws(() => createNextConfig("file:///api"), /must use http or https/);
});
