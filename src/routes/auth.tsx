import { createFileRoute, Link, useRouter } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api";
import { BrandLogo } from "@/components/BrandLogo";
import { Loader2, Lock, Mail, ArrowLeft, ShieldCheck } from "lucide-react";

export const Route = createFileRoute("/auth")({
  head: () => ({
    meta: [
      { title: "Admin Sign In | Toto & Mimi Control Center" },
      {
        name: "description",
        content:
          "Secure sign in to the Toto & Mimi Control Center to manage songs, videos and publishing schedules.",
      },
      { property: "og:title", content: "Admin Sign In | Toto & Mimi Control Center" },
      {
        property: "og:description",
        content: "Secure sign in to the Toto & Mimi Control Center.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
      { name: "robots", content: "noindex, nofollow" },
    ],
  }),
  component: AuthPage,
});

type Mode = "signin" | "code" | "forgot" | "reset";

function AuthPage() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode>("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [code, setCode] = useState("");
  const [resetToken, setResetToken] = useState("");
  const [rememberMe, setRememberMe] = useState(false);

  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const goNext = () => {
    const next = new URLSearchParams(window.location.search).get("next");
    // only same-site paths; never an absolute URL from the query string
    window.location.href =
      next && next.startsWith("/") && !next.startsWith("//") ? next : "/dashboard";
  };

  useEffect(() => {
    // already signed in -> straight to the dashboard
    api("/api/auth/me", { redirectOn401: false })
      .then(goNext)
      .catch(() => {});
  }, [router]);

  const signIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      await api("/api/auth/login", {
        method: "POST",
        redirectOn401: false,
        json: { email, password, totp_code: mode === "code" ? code : "", remember_me: rememberMe },
      });
      goNext();
    } catch (err) {
      setLoading(false);
      if (err instanceof ApiError) {
        if (err.code === "2fa_required") {
          setMode("code");
          setNotice("Enter the 6-digit code from your authenticator app (or a backup code).");
          return;
        }
        setError(err.message);
      } else {
        setError("Unable to reach the server. Check your connection.");
      }
    }
  };

  const forgotPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setNotice(null);
    try {
      const data = await api<{ message: string }>("/api/auth/forgot-password", {
        method: "POST",
        redirectOn401: false,
        json: { email },
      });
      setMode("reset");
      setPassword("");
      setNotice(data.message);
    } catch (err: any) {
      setError(err?.message || "Failed to request a reset code.");
    } finally {
      setLoading(false);
    }
  };

  const resetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 12) {
      setError("Password must be at least 12 characters.");
      return;
    }
    setLoading(true);
    try {
      await api("/api/auth/reset-password", {
        method: "POST",
        redirectOn401: false,
        json: { email, token: resetToken, password },
      });
      setMode("signin");
      setPassword("");
      setNotice("Password reset successful. Please sign in.");
    } catch (err: any) {
      setError(err?.message || "Failed to reset password.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-muted/40 px-4 py-16">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <Link to="/" className="inline-flex flex-col items-center gap-3">
            <BrandLogo className="w-28 h-28" />
            <span className="text-3xl font-black text-primary">Toto &amp; Mimi</span>
          </Link>
          <p className="text-sm text-muted-foreground font-medium mt-2 flex items-center justify-center gap-2">
            <ShieldCheck size={16} /> Control Center Access
          </p>
        </div>

        <div className="bg-white rounded-[2rem] shadow-xl border border-border p-8">
          {mode === "signin" || mode === "code" ? (
            <>
              <h1 className="text-2xl font-black mb-1">
                {mode === "code" ? "Two-step verification" : "Welcome back"}
              </h1>
              <p className="text-sm text-muted-foreground mb-6">
                {mode === "code"
                  ? "Open your authenticator app and enter the current code."
                  : "Sign in with your admin account to continue."}
              </p>

              <form onSubmit={signIn} className="space-y-4">
                {mode === "signin" && (
                  <>
                    <Field
                      icon={<Mail size={18} />}
                      label="Email"
                      type="email"
                      value={email}
                      onChange={setEmail}
                      placeholder="you@example.com"
                      autoComplete="email"
                    />
                    <Field
                      icon={<Lock size={18} />}
                      label="Password"
                      type="password"
                      value={password}
                      onChange={setPassword}
                      placeholder="••••••••"
                      autoComplete="current-password"
                    />
                    <div className="flex items-center gap-2 pt-1">
                      <input
                        id="rememberMe"
                        type="checkbox"
                        checked={rememberMe}
                        onChange={(e) => setRememberMe(e.target.checked)}
                        className="rounded border-border text-primary focus:ring-primary h-4 w-4"
                      />
                      <label
                        htmlFor="rememberMe"
                        className="text-xs font-semibold text-muted-foreground cursor-pointer select-none"
                      >
                        Remember this device for 30 days
                      </label>
                    </div>
                  </>
                )}

                {mode === "code" && (
                  <Field
                    icon={<ShieldCheck size={18} />}
                    label="Authenticator code"
                    type="text"
                    value={code}
                    onChange={setCode}
                    placeholder="000000"
                    autoComplete="one-time-code"
                  />
                )}

                {error && <Alert tone="error">{error}</Alert>}
                {notice && <Alert tone="success">{notice}</Alert>}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full flex items-center justify-center gap-2 bg-primary text-white font-bold py-3 rounded-xl shadow-md shadow-primary/20 hover:opacity-90 transition disabled:opacity-60"
                >
                  {loading && <Loader2 size={18} className="animate-spin" />}
                  {mode === "code" ? "Verify Code" : "Sign in"}
                </button>
              </form>

              {mode === "signin" && (
                <button
                  onClick={() => {
                    setMode("forgot");
                    setError(null);
                    setNotice(null);
                  }}
                  className="w-full text-sm font-semibold text-primary mt-6 hover:underline"
                >
                  Forgot your password?
                </button>
              )}

              {mode === "code" && (
                <button
                  onClick={() => {
                    setMode("signin");
                    setCode("");
                    setError(null);
                    setNotice(null);
                  }}
                  className="w-full flex items-center justify-center gap-2 text-sm font-semibold text-muted-foreground mt-6 hover:text-foreground"
                >
                  <ArrowLeft size={16} /> Use different account
                </button>
              )}
            </>
          ) : mode === "forgot" ? (
            <>
              <h1 className="text-2xl font-black mb-1">Forgot password</h1>
              <p className="text-sm text-muted-foreground mb-6">
                A reset code is sent to the admin Telegram chat.
              </p>

              <form onSubmit={forgotPassword} className="space-y-4">
                <Field
                  icon={<Mail size={18} />}
                  label="Email"
                  type="email"
                  value={email}
                  onChange={setEmail}
                  placeholder="you@example.com"
                  autoComplete="email"
                />

                {error && <Alert tone="error">{error}</Alert>}
                {notice && <Alert tone="success">{notice}</Alert>}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full flex items-center justify-center gap-2 bg-primary text-white font-bold py-3 rounded-xl shadow-md shadow-primary/20 hover:opacity-90 transition disabled:opacity-60"
                >
                  {loading && <Loader2 size={18} className="animate-spin" />}
                  Send Reset Code
                </button>
              </form>

              <button
                onClick={() => setMode("signin")}
                className="w-full text-sm font-semibold text-muted-foreground mt-6 hover:text-foreground"
              >
                Back to sign in
              </button>
            </>
          ) : (
            <>
              <h1 className="text-2xl font-black mb-1">Set New Password</h1>
              <p className="text-sm text-muted-foreground mb-6">
                Paste the code from Telegram and choose a new password (12+ characters).
              </p>

              <form onSubmit={resetPassword} className="space-y-4">
                <Field
                  icon={<ShieldCheck size={18} />}
                  label="Reset code"
                  type="text"
                  value={resetToken}
                  onChange={setResetToken}
                  placeholder="Paste code here"
                />
                <Field
                  icon={<Lock size={18} />}
                  label="New Password"
                  type="password"
                  value={password}
                  onChange={setPassword}
                  placeholder="••••••••"
                  autoComplete="new-password"
                />

                {error && <Alert tone="error">{error}</Alert>}
                {notice && <Alert tone="success">{notice}</Alert>}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full flex items-center justify-center gap-2 bg-primary text-white font-bold py-3 rounded-xl shadow-md shadow-primary/20 hover:opacity-90 transition disabled:opacity-60"
                >
                  {loading && <Loader2 size={18} className="animate-spin" />}
                  Reset Password
                </button>
              </form>

              <button
                onClick={() => setMode("signin")}
                className="w-full text-sm font-semibold text-muted-foreground mt-6 hover:text-foreground"
              >
                Back to sign in
              </button>
            </>
          )}
        </div>
      </div>
    </div>
  );
}

function Field({
  icon,
  label,
  type,
  value,
  onChange,
  placeholder,
  autoComplete,
}: {
  icon: React.ReactNode;
  label: string;
  type: string;
  value: string;
  onChange: (v: string) => void;
  placeholder?: string;
  autoComplete?: string;
}) {
  return (
    <label className="block">
      <span className="text-xs font-bold uppercase tracking-wide text-muted-foreground">
        {label}
      </span>
      <div className="mt-1 flex items-center gap-2 border border-border rounded-xl px-3 focus-within:border-primary transition">
        <span className="text-muted-foreground">{icon}</span>
        <input
          required
          type={type}
          value={value}
          autoComplete={autoComplete}
          placeholder={placeholder}
          onChange={(e) => onChange(e.target.value)}
          className="flex-grow py-3 bg-transparent outline-none text-sm font-medium"
        />
      </div>
    </label>
  );
}

function Alert({ tone, children }: { tone: "error" | "success"; children: React.ReactNode }) {
  return (
    <div
      className={`text-sm font-semibold rounded-xl px-3 py-2 border ${
        tone === "error"
          ? "text-destructive border-destructive/30 bg-destructive/10"
          : "text-primary border-primary/30 bg-primary/10"
      }`}
    >
      {children}
    </div>
  );
}
