import react from "@vitejs/plugin-react";
import { defineConfig } from "vitest/config";

// The build goes into the Python package, which FastAPI serves at /app (api/webapp.py). It is
// committed, so a user needs only uv; CI rebuilds it and fails if it differs from the source.
const API = "http://127.0.0.1:8000";

export default defineConfig({
  base: "/app/",
  plugins: [react()],
  build: {
    outDir: "../src/quiztonic/api/static/app",
    emptyOutDir: true,
    // The typefaces stay in api/static/fonts/, shared with the landing page (test_site.py),
    // and the API serves them at /app/fonts/.
    assetsInlineLimit: 0,
  },
  server: {
    // `npm run dev` beside `make run`: the API answers the calls, Vite serves the page.
    proxy: {
      "/v1": API,
      "/app/fonts": API,
      "/app/reviews": API,
    },
  },
  test: {
    environment: "jsdom",
    setupFiles: ["src/test/setup.ts"],
  },
});
