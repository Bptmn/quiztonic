import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// The build goes into the Python package, which FastAPI serves at /demo (api/demo.py). It is
// committed, so a user needs only uv; CI rebuilds it and fails if it differs from the source.
const API = "http://127.0.0.1:8000";

export default defineConfig({
  base: "/demo/",
  plugins: [react()],
  build: {
    outDir: "../src/quiztonic/api/static/app",
    emptyOutDir: true,
    // The typefaces stay in api/static/fonts/, shared with the landing page (test_site.py),
    // and the API serves them at /demo/fonts/.
    assetsInlineLimit: 0,
  },
  server: {
    // `npm run dev` beside `make run`: the API answers the calls, Vite serves the page.
    proxy: {
      "/v1": API,
      "/demo/fonts": API,
      "/demo/reviews": API,
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["src/test/setup.ts"],
  },
});
