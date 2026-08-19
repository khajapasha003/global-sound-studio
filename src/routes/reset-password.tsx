import { createFileRoute, Link, useRouter } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { supabase } from "@/integrations/supabase/client";
import { Loader2, Lock, ShieldCheck } from "lucide-react";

export const Route = createFileRoute("/reset-password")({
  head: () => ({
    meta: [
      { title: "Set A New Password | Toto & Mimi" },
      {
        name: "description",
        content: "Choose a new password for your Toto & Mimi Control Center admin account.",
      },
      { property: "og:title", content: "Set A New Password | Toto & Mimi" },
      {
        property: "og:description",
        content: "Choose a new password for your Control Center account.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
      { name: "robots", content: "noindex, nofollow" },
    ],
  }),
  component: ResetPassword,
});

function ResetPassword() {
  const router = useRouter();
  const [ready, setReady] = useState(false);
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [done, setDone] = useState(false);

  useEffect(() => {
    const { data: sub } = supabase.auth.onAuthStateChange((event) => {
      if (event === "PASSWORD_RECOVERY" || event === "SIGNED_IN") setReady(true);
    });
    supabase.auth.getSession().then(({ data }) => {
      if (data.session) setReady(true);
    });
    return () => sub.subscription.unsubscribe();
  }, []);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (password.length < 12) {
      setError("Password must be at least 12 characters.");
      return;
    }
    if (password !== confirm) {
      setError("Passwords do not match.");
      return;
    }
    setLoading(true);
    const { error } = await supabase.auth.updateUser({ password });
    setLoading(false);
    if (error) setError(error.message);
    else {
      setDone(true);
      setTimeout(() => router.navigate({ to: "/dashboard" }), 1500);
    }
  };

  return (
    <div className="min-h-screen flex items-center justify-center bg-muted/40 px-4 py-16">
      <div className="w-full max-w-md">
        <div className="text-center mb-8">
          <Link to="/" className="text-3xl font-black text-primary">
            Toto &amp; Mimi
          </Link>
          <p className="text-sm text-muted-foreground font-medium mt-2 flex items-center justify-center gap-2">
            <ShieldCheck size={16} /> Password Recovery
          </p>
        </div>

        <div className="bg-white rounded-[2rem] shadow-xl border border-border p-8">
          <h1 className="text-2xl font-black mb-1">Set a new password</h1>
          <p className="text-sm text-muted-foreground mb-6">
            {ready
              ? "Choose a strong password you don't use anywhere else."
              : "Open this page from the reset link in your email to continue."}
          </p>

          {done ? (
            <div className="text-sm font-semibold rounded-xl px-3 py-2 border text-primary border-primary/30 bg-primary/10">
              Password updated. Taking you to the Control Center...
            </div>
          ) : (
            <form onSubmit={submit} className="space-y-4">
              <PasswordField label="New password" value={password} onChange={setPassword} />
              <PasswordField label="Confirm password" value={confirm} onChange={setConfirm} />

              {error && (
                <div className="text-sm font-semibold rounded-xl px-3 py-2 border text-destructive border-destructive/30 bg-destructive/10">
                  {error}
                </div>
              )}

              <button
                type="submit"
                disabled={loading || !ready}
                className="w-full flex items-center justify-center gap-2 bg-primary text-white font-bold py-3 rounded-xl shadow-md shadow-primary/20 hover:opacity-90 transition disabled:opacity-60"
              >
                {loading && <Loader2 size={18} className="animate-spin" />}
                Update password
              </button>
            </form>
          )}

          <Link
            to="/auth"
            className="block text-center text-sm font-semibold text-muted-foreground mt-6 hover:text-foreground"
          >
            Back to sign in
          </Link>
        </div>
      </div>
    </div>
  );
}

function PasswordField({
  label,
  value,
  onChange,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
}) {
  return (
    <label className="block">
      <span className="text-xs font-bold uppercase tracking-wide text-muted-foreground">
        {label}
      </span>
      <div className="mt-1 flex items-center gap-2 border border-border rounded-xl px-3 focus-within:border-primary transition">
        <span className="text-muted-foreground">
          <Lock size={18} />
        </span>
        <input
          required
          type="password"
          value={value}
          autoComplete="new-password"
          placeholder="••••••••"
          onChange={(e) => onChange(e.target.value)}
          className="flex-grow py-3 bg-transparent outline-none text-sm font-medium"
        />
      </div>
    </label>
  );
}
