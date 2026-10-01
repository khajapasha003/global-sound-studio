// One way to talk to the Toto & Mimi API (toto/app/server.py).
//
// The API lives on the same origin under /api (nginx proxies it), so the
// session cookie travels automatically. Every state-changing request must echo
// the readable toto_csrf cookie in the X-CSRF-Token header, and a 401 means the
// session is gone, so the operator is sent back to the sign-in page.

export class ApiError extends Error {
  status: number;
  code: string | undefined;
  constructor(status: number, message: string, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

type ApiInit = Omit<RequestInit, "body"> & {
  json?: unknown;
  body?: BodyInit;
  // set false where a 401 is an expected answer (e.g. probing /api/auth/me)
  redirectOn401?: boolean;
};

function csrfToken(): string {
  if (typeof document === "undefined") return "";
  const m = document.cookie.match(/(?:^|;\s*)toto_csrf=([^;]+)/);
  return m && m[1] ? decodeURIComponent(m[1]) : "";
}

export async function api<T = any>(path: string, init: ApiInit = {}): Promise<T> {
  const { json, redirectOn401 = true, headers, ...rest } = init;
  const method = (rest.method || "GET").toUpperCase();
  const h = new Headers(headers);
  if (json !== undefined) h.set("Content-Type", "application/json");
  if (!["GET", "HEAD"].includes(method)) h.set("X-CSRF-Token", csrfToken());

  const body = json !== undefined ? JSON.stringify(json) : rest.body;
  const res = await fetch(path, {
    ...rest,
    method,
    headers: h,
    credentials: "same-origin",
    body: body ?? null,
  });

  if (
    res.status === 401 &&
    redirectOn401 &&
    typeof window !== "undefined" &&
    !window.location.pathname.startsWith("/auth")
  ) {
    window.location.href = `/auth?next=${encodeURIComponent(window.location.pathname)}`;
  }
  if (res.status === 204) return null as T;

  const type = res.headers.get("content-type") || "";
  const data = type.includes("application/json") ? await res.json() : await res.text();
  if (!res.ok) {
    const msg =
      (typeof data === "object" && data && (data.message || data.detail)) || res.statusText;
    throw new ApiError(
      res.status,
      typeof msg === "string" ? msg : JSON.stringify(msg),
      typeof data === "object" && data ? data.error : undefined,
    );
  }
  return data as T;
}

/** URL for a rendered file under toto/output (served by GET /api/media/...). */
export function mediaUrl(p: string): string {
  if (!p) return "";
  if (p.startsWith("http")) return p;
  return `/api/media/${p.split("/").map(encodeURIComponent).join("/")}`;
}

export type User = {
  id: number;
  email: string;
  role: "admin" | "viewer";
  totp_enabled: boolean;
  last_login_at: string | null;
};
