import { createFileRoute } from "@tanstack/react-router";

export const Route = createFileRoute("/api/public/health-check")({
  server: {
    handlers: {
      GET: async () => {
        // Phase 8: VPS & Deployment Health Check
        return new Response(
          JSON.stringify({
            status: "ok",
            timestamp: new Date().toISOString(),
            version: "Phase 8.0.1",
            uptime: process.uptime(),
            memory: process.memoryUsage(),
          }),
          {
            status: 200,
            headers: { "Content-Type": "application/json" },
          },
        );
      },
    },
  },
});
