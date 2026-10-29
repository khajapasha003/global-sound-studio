import { defineConfig } from "@lovable.dev/vite-tanstack-config";

// Enforce node-server preset for production deployment so .output/server/index.mjs
// is always generated for toto-web systemd service across both Windows dev and Linux VPS.
if (!process.env["NITRO_PRESET"]) {
  process.env["NITRO_PRESET"] = "node-server";
}

export default defineConfig({
  // Local dev only: send /api/* to the FastAPI backend on :8000, like nginx does
  // in production. /api/public/* stays with TanStack (its own server routes).
  vite: {
    server: {
      proxy: {
        "^/api/(?!public/)": { target: "http://127.0.0.1:8000", changeOrigin: false },
      },
    },
  },
  tanstackStart: {
    // Redirect TanStack Start's bundled server entry to src/server.ts (our SSR error wrapper).
    // nitro/vite builds from this
    server: { entry: "server" },
  },
});
