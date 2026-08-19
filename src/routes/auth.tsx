import { createFileRoute, Link, useRouter } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { supabase } from "@/integrations/supabase/client";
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

type Mode = "signin" | "forgot";

function AuthPage() {
  const router = useRouter();
  const [mode, setMode] = useState<Mode | "otp">("signin");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [otpCode, setOtpCode] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [loginErrorType, setLoginErrorType] = useState<string | null>(null);


  useEffect(() => {
    supabase.auth.getSession().then(({ data }) => {
      if (data.session) router.navigate({ to: "/dashboard" });
    });
  }, [router]);

  const signIn = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setNotice(null);
    setLoginErrorType(null);

    try {
      const response = await fetch("http://127.0.0.1:8000/api/auth/login", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ 
          email, 
          password, 
          otp_code: mode === "otp" ? otpCode : "" 
        }),
      });

      const data = await response.json();

      if (!response.ok) {
        setLoading(false);
        setError(data.message);
        setLoginErrorType(data.error);
        if (data.error === "otp_required") {
          setMode("otp");
          setNotice("A verification code was sent to your email.");
        }
        return;
      }

      router.navigate({ to: "/dashboard" });
    } catch (err: any) {
      setLoading(false);
      setError("Unable to connect to the authentication server.");
    }
  };


  const signInGoogle = async () => {
    setError(null);
    const { error } = await supabase.auth.signInWithOAuth({
      provider: "google",
      options: { redirectTo: `${window.location.origin}/auth` },
    });
    if (error) setError(error.message);
  };

  const sendReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setNotice(null);
    const { error } = await supabase.auth.resetPasswordForEmail(email, {
      redirectTo: `${window.location.origin}/reset-password`,
    });
    setLoading(false);
    if (error) setError(error.message);
    else setNotice("Password reset link sent. Check your inbox.");
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-muted/40 px-4 py-16">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <Link to="/" className="text-3xl font-black text-primary">
            Toto &amp; Mimi
          </Link>
          <p className="text-sm text-muted-foreground font-medium mt-2 flex items-center justify-center gap-2">
            <ShieldCheck size={16} /> Control Center Access
          </p>
        </div>

        <div className="bg-white rounded-[2rem] shadow-xl border border-border p-8">
          {mode === "signin" || mode === "otp" ? (
            <>
              <h1 className="text-2xl font-black mb-1">
                {mode === "otp" ? "Verification" : "Welcome back"}
              </h1>
              <p className="text-sm text-muted-foreground mb-6">
                {mode === "otp" 
                  ? "Enter the 6-digit code sent to your email." 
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
                  </>
                )}

                {mode === "otp" && (
                  <Field
                    icon={<ShieldCheck size={18} />}
                    label="Verification Code"
                    type="text"
                    value={otpCode}
                    onChange={setOtpCode}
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
                  {mode === "otp" ? "Verify Code" : "Sign in"}
                </button>
              </form>

              {mode === "signin" && (
                <>
                  <div className="flex items-center gap-3 my-6">
                    <div className="h-px flex-grow bg-border" />
                    <span className="text-xs text-muted-foreground font-semibold">OR</span>
                    <div className="h-px flex-grow bg-border" />
                  </div>

                  <button
                    onClick={signInGoogle}
                    className="w-full border border-border font-bold py-3 rounded-xl hover:bg-muted transition"
                  >
                    Continue with Google
                  </button>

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
                </>
              )}

              {mode === "otp" && (
                <button
                  onClick={() => {
                    setMode("signin");
                    setError(null);
                    setNotice(null);
                  }}
                  className="w-full flex items-center justify-center gap-2 text-sm font-semibold text-muted-foreground mt-6 hover:text-foreground"
                >
                  <ArrowLeft size={16} /> Use different account
                </button>
              )}
            </>

          ) : (
            <>
              <h1 className="text-2xl font-black mb-1">Reset password</h1>
              <p className="text-sm text-muted-foreground mb-6">
                We&apos;ll email you a secure link to set a new password.
              </p>

              <form onSubmit={sendReset} className="space-y-4">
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
                  Send reset link
                </button>
              </form>

              <button
                onClick={() => {
                  setMode("signin");
                  setError(null);
                  setNotice(null);
                }}
                className="w-full flex items-center justify-center gap-2 text-sm font-semibold text-muted-foreground mt-6 hover:text-foreground"
              >
                <ArrowLeft size={16} /> Back to sign in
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
