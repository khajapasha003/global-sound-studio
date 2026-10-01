import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import {
  Outlet,
  Link,
  createRootRouteWithContext,
  useRouter,
  HeadContent,
  Scripts,
} from "@tanstack/react-router";
import { useEffect, type ReactNode } from "react";
import * as Sentry from "@sentry/react";
import { toast } from "sonner";
import { Toaster } from "@/components/ui/sonner";
import { useQuery } from "@tanstack/react-query";

import appCss from "../styles.css?url";
import { reportLovableError } from "../lib/lovable-error-reporting";

const API_HOST =
  typeof window !== "undefined"
    ? window.location.protocol === "https:"
      ? `https://${window.location.hostname}`
      : `http://${window.location.hostname}:8000`
    : "http://localhost:8000";

function HealthAlerter() {
  const { data: logs } = useQuery({
    queryKey: ["health-alerts"],
    queryFn: async () => {
      try {
        const res = await fetch(`${API_HOST}/api/health/status`);
        if (!res.ok) return [];
        return await res.json();
      } catch (e) {
        return [];
      }
    },
    refetchInterval: 30000, // Check every 30s
  });

  useEffect(() => {
    if (!logs || !Array.isArray(logs) || logs.length === 0) return;

    // Only alert on unacknowledged failures from the last 40 seconds
    const now = new Date().getTime();
    const failures = logs.filter(
      (l: any) => l.status !== "ok" && !l.acked_at && now - new Date(l.ts).getTime() < 40000,
    );

    failures.forEach((failure: any) => {
      toast.error(`System Alert: ${failure.service.toUpperCase()} is FAIL`, {
        description: failure.error || "Service is currently unreachable.",
        duration: 10000,
        id: `health-${failure.id}`,
      });
    });
  }, [logs]);

  return null;
}

function NotFoundComponent() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="max-w-md text-center">
        <h1 className="text-7xl font-bold text-foreground">404</h1>
        <h2 className="mt-4 text-xl font-semibold text-foreground">Page not found</h2>
        <p className="mt-2 text-sm text-muted-foreground">
          The page you're looking for doesn't exist or has been moved.
        </p>
        <div className="mt-6">
          <Link
            to="/"
            className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            Go home
          </Link>
        </div>
      </div>
    </div>
  );
}

function ErrorComponent({ error, reset }: { error: Error; reset: () => void }) {
  console.error(error);
  const router = useRouter();
  useEffect(() => {
    reportLovableError(error, { boundary: "tanstack_root_error_component" });
  }, [error]);

  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="max-w-md text-center">
        <h1 className="text-xl font-semibold tracking-tight text-foreground">
          This page didn't load
        </h1>
        <p className="mt-2 text-sm text-muted-foreground">
          Something went wrong on our end. You can try refreshing or head back home.
        </p>
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          <button
            onClick={() => {
              router.invalidate();
              reset();
            }}
            className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary/90"
          >
            Try again
          </button>
          <a
            href="/"
            className="inline-flex items-center justify-center rounded-md border border-input bg-background px-4 py-2 text-sm font-medium text-foreground transition-colors hover:bg-accent"
          >
            Go home
          </a>
        </div>
      </div>
    </div>
  );
}

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  head: () => ({
    meta: [
      { charSet: "utf-8" },
      { name: "viewport", content: "width=device-width, initial-scale=1" },
      { title: "Toto & Mimi — Fun Animated Learning for Kids" },
      {
        name: "description",
        content:
          "Join Toto the orange kitten and Mimi in their fun animated adventures! Learning, songs, and laughter for ages 3-5.",
      },
      { name: "author", content: "Toto & Mimi" },
      { property: "og:title", content: "Toto & Mimi — Fun Animated Learning for Kids" },
      {
        property: "og:description",
        content:
          "Join Toto the orange kitten and Mimi in their fun animated adventures! Learning, songs, and laughter for ages 3-5.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
      { name: "robots", content: "index, follow" },
      { property: "og:site_name", content: "Toto & Mimi" },
      { property: "og:image", content: "https://totomimi.com/og-image.jpg" },
      { property: "og:image:width", content: "1200" },
      { property: "og:image:height", content: "630" },
      { property: "og:image:alt", content: "Toto & Mimi — Fun Learning Songs" },
      { name: "twitter:image", content: "https://totomimi.com/og-image.jpg" },
      { name: "theme-color", content: "#1F3A7A" },
      { name: "apple-mobile-web-app-title", content: "Toto & Mimi" },
    ],
    links: [
      {
        rel: "stylesheet",
        href: appCss,
      },
      { rel: "icon", href: "/favicon.ico", sizes: "48x48" },
      { rel: "icon", href: "/icon-192.png", type: "image/png", sizes: "192x192" },
      { rel: "apple-touch-icon", href: "/apple-touch-icon.png" },
      { rel: "manifest", href: "/site.webmanifest" },
      {
        rel: "preconnect",
        href: "https://fonts.googleapis.com",
      },
      {
        rel: "preconnect",
        href: "https://fonts.gstatic.com",
        crossOrigin: "anonymous",
      },
      {
        rel: "stylesheet",
        href: "https://fonts.googleapis.com/css2?family=Fredoka:wght@300..700&display=swap",
      },
    ],
  }),
  shellComponent: RootShell,
  component: RootComponent,
  notFoundComponent: NotFoundComponent,
  errorComponent: ErrorComponent,
});

function RootShell({ children }: { children: ReactNode }) {
  return (
    <html lang="en">
      <head>
        <HeadContent />
      </head>
      <body>
        {children}
        <Scripts />
      </body>
    </html>
  );
}

function RootComponent() {
  const { queryClient } = Route.useRouteContext();

  return (
    <Sentry.ErrorBoundary fallback={<p>An error occurred</p>}>
      <QueryClientProvider client={queryClient}>
        <HealthAlerter />
        <Outlet />
        <Toaster position="top-right" richColors closeButton />
      </QueryClientProvider>
    </Sentry.ErrorBoundary>
  );
}
