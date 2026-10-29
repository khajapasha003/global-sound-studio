import { createFileRoute } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { api, mediaUrl, type User } from "@/lib/api";
import { toast } from "sonner";
import { OnboardingWizard } from "@/components/onboarding/OnboardingWizard";
import { BrandLogo } from "@/components/BrandLogo";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { getDnsStatus } from "@/lib/dns.functions";
import {
  LayoutDashboard,
  Video,
  Calendar as CalendarIcon,
  Music,
  PlusCircle,
  Settings,
  LogOut,
  ChevronRight,
  Clock,
  CheckCircle2,
  AlertCircle,
  Youtube,
  Play,
  Instagram,
  Facebook,
  BarChart3,
  Users,
  ShieldCheck,
  Activity,
  RefreshCw,
  Zap,
  Server,
  LockKeyhole,
  Cloud,
  Shield,
  TrendingUp,
  History,
  Sparkles,
  Terminal,
  FileText,
  Smartphone,
  Tablet,
  Monitor,
  Download,
  Eye,
  ThumbsUp,
  MessageSquare,
  Share2,
} from "lucide-react";

export const Route = createFileRoute("/dashboard")({
  head: () => ({
    meta: [
      { title: "Control Center | Toto & Mimi" },
      { name: "robots", content: "noindex, nofollow" },
    ],
  }),
  component: Dashboard,
});

function Dashboard() {
  const [activeTab, setActiveTab] = useState("overview");
  const [user, setUser] = useState<User | null>(null);
  const [isSidebarOpen, setIsSidebarOpen] = useState(false);

  useEffect(() => {
    // 401 -> api() sends the browser to /auth
    api<{ user: User }>("/api/auth/me")
      .then((d) => setUser(d.user))
      .catch(() => {});
  }, []);

  useEffect(() => {
    const onResize = () => {
      if (window.innerWidth >= 1024) setIsSidebarOpen(false);
    };
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  const handleLogout = async () => {
    try {
      await api("/api/auth/logout", { method: "POST", redirectOn401: false });
    } finally {
      window.location.href = "/auth";
    }
  };

  const allTabs = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "autopilot", label: "Autopilot", icon: Zap, adminOnly: true },
    { id: "pipeline", label: "Video Pipeline", icon: Video },
    { id: "new-song", label: "New Song", icon: PlusCircle, adminOnly: true },
    { id: "production", label: "Production Status", icon: Music },
    { id: "calendar", label: "Calendar", icon: CalendarIcon },
    { id: "mla", label: "Rollout & Retention", icon: BarChart3 },
    { id: "integrations", label: "YouTube & Sync", icon: Youtube },
    { id: "roadmap", label: "Roadmap", icon: FileText },
    { id: "revenue", label: "Revenue", icon: Zap, adminOnly: true },
    { id: "command-center", label: "Agent Tasks", icon: Terminal, adminOnly: true },
    { id: "premium-hub", label: "Premium Hub", icon: Sparkles, adminOnly: true },
    { id: "onboarding", label: "Setup Checklist", icon: Zap, adminOnly: true },
    { id: "health", label: "System Health", icon: Activity, adminOnly: true },
    { id: "alerts", label: "Alerts", icon: AlertCircle, adminOnly: true },
    { id: "dns-status", label: "DNS & SSL", icon: Cloud, adminOnly: true },
    { id: "audit", label: "Audit Log", icon: ShieldCheck, adminOnly: true },
    { id: "auth-logs", label: "Auth Logs", icon: LockKeyhole, adminOnly: true },
    { id: "settings", label: "Admin Settings", icon: Settings, adminOnly: true },
    { id: "users", label: "User Management", icon: Users, adminOnly: true },
    { id: "sessions", label: "Active Sessions", icon: ShieldCheck, adminOnly: true },
    { id: "mfa", label: "Security & 2FA", icon: ShieldCheck },
  ];

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center font-black text-muted-foreground animate-pulse">
        Checking your session...
      </div>
    );
  }

  const isAdmin = user.role === "admin";
  const tabs = allTabs.filter((t) => !t.adminOnly || isAdmin);
  const current = tabs.some((t) => t.id === activeTab) ? activeTab : "overview";

  return (
    <div className="flex min-h-screen bg-muted/30">
      <HealthAlerter />

      <div className="lg:hidden sticky top-0 z-50 flex w-full items-center justify-between border-b bg-white/95 px-4 py-3 backdrop-blur-sm">
        <div className="flex items-center gap-3">
          <BrandLogo className="h-9 w-9" />
          <div>
            <p className="text-sm font-black text-primary">Control Center</p>
            <p className="text-[10px] uppercase tracking-[0.18em] text-muted-foreground">Toto & Mimi</p>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setIsSidebarOpen((prev) => !prev)}
          className="rounded-lg border bg-muted px-3 py-2 text-sm font-bold text-foreground"
          aria-label="Toggle navigation"
        >
          Menu
        </button>
      </div>

      {isSidebarOpen && (
        <button
          type="button"
          aria-label="Close sidebar"
          onClick={() => setIsSidebarOpen(false)}
          className="fixed inset-0 z-30 bg-black/35 lg:hidden"
        />
      )}

      {/* Sidebar */}
      {/* Sticky, own scroll: picking a tab near the bottom must not leave the page
          scrolled past the top of the content. */}
      <aside
        className={`fixed inset-y-0 left-0 z-40 flex w-72 shrink-0 flex-col border-r bg-white transition-transform duration-200 lg:sticky lg:top-0 lg:h-screen lg:w-64 ${
          isSidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <div className="p-6">
          <BrandLogo className="mb-3 h-16 w-16" />
          <h1 className="text-2xl font-black text-primary">Control Center</h1>
          <p className="mt-1 text-xs font-medium text-muted-foreground">Toto & Mimi Admin</p>
        </div>

        <nav className="flex-grow space-y-1 overflow-y-auto px-4">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => {
                  setActiveTab(tab.id);
                  setIsSidebarOpen(false);
                  window.scrollTo({ top: 0 });
                }}
                className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl font-bold transition-all ${
                  current === tab.id
                    ? "bg-primary text-white shadow-md shadow-primary/20"
                    : "text-muted-foreground hover:bg-muted"
                }`}
              >
                <Icon size={20} />
                {tab.label}
              </button>
            );
          })}
        </nav>

        <div className="border-t p-4">
          <div className="mb-4 flex items-center gap-3 px-2">
            <div className="flex h-8 w-8 items-center justify-center rounded-full bg-accent text-sm font-bold text-white">
              {user.email.charAt(0).toUpperCase()}
            </div>
            <div className="overflow-hidden">
              <p className="truncate text-xs font-bold">{user.email}</p>
              <p className="text-[10px] font-bold uppercase text-muted-foreground">{user.role}</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 rounded-xl px-4 py-3 font-bold text-destructive transition-all hover:bg-destructive/10"
          >
            <LogOut size={20} />
            Logout
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="min-w-0 flex-1 p-4 sm:p-6 lg:p-8">
        {current === "overview" && <OverviewTab />}
        {current === "pipeline" && <PipelineTab isAdmin={isAdmin} />}
        {current === "production" && <ProductionPipelineTab />}
        {current === "calendar" && <CalendarTab />}
        {current === "mla" && <MLARolloutTab isAdmin={isAdmin} />}
        {current === "integrations" && <IntegrationsTab isAdmin={isAdmin} />}
        {current === "roadmap" && <RoadmapTab isAdmin={isAdmin} />}
        {current === "mfa" && <MFASetupTab user={user} />}

        {/* Admin tabs: the server enforces the role too; this only hides them */}
        {isAdmin && (
          <>
            {current === "autopilot" && <AutopilotTab />}
            {current === "new-song" && <NewSongTab onCreated={() => setActiveTab("pipeline")} />}
            {current === "revenue" && <RevenueMotoTab activeTab={current} />}
            {current === "command-center" && <CommandCenterTab />}
            {current === "premium-hub" && <PremiumHubTab />}
            {current === "onboarding" && <OnboardingWizard />}
            {current === "health" && <HealthTab />}
            {current === "alerts" && <AlertsTab />}
            {current === "dns-status" && <DNSStatusTab />}
            {current === "audit" && <AuditLogTab />}
            {current === "auth-logs" && <AuthLogsTab />}
            {current === "settings" && <SettingsTab />}
            {current === "users" && <UsersTab />}
            {current === "sessions" && <SessionsTab />}
          </>
        )}
      </main>
    </div>
  );
}

// Toasts for fresh, unacknowledged health failures while the dashboard is open.
function HealthAlerter() {
  const { data: logs } = useQuery({
    queryKey: ["health-alerter"],
    queryFn: () => api("/api/health/status?status=fail", { redirectOn401: false }).catch(() => []),
    refetchInterval: 30000,
  });
  useEffect(() => {
    if (!Array.isArray(logs)) return;
    const now = Date.now();
    logs
      .filter((l: any) => !l.acked_at && now - new Date(l.ts).getTime() < 40000)
      .forEach((f: any) =>
        toast.error(`System Alert: ${String(f.service).toUpperCase()} failed`, {
          description: f.error || "Service is currently unreachable.",
          duration: 10000,
          id: `health-${f.id}`,
        }),
      );
  }, [logs]);
  return null;
}

function AutopilotTab() {
  const qc = useQueryClient();
  const { data } = useQuery({
    queryKey: ["autopilot"],
    queryFn: () => api<any>("/api/autopilot"),
    refetchInterval: 15000,
  });
  const [form, setForm] = useState<any>(null);
  useEffect(() => {
    if (data?.settings && !form) setForm(data.settings);
  }, [data]);

  const save = async (patch: any) => {
    try {
      const next = await api("/api/autopilot", { method: "POST", json: patch });
      setForm(next.settings);
      qc.setQueryData(["autopilot"], next);
      toast.success("Saved");
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  if (!data || !form)
    return <div className="p-10 animate-pulse font-black text-primary">Loading autopilot...</div>;
  const running = data.settings.enabled === "1";

  return (
    <div className="max-w-3xl space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">Autopilot</h2>
          <p className="text-sm font-bold text-muted-foreground mt-1">
            Makes new songs, renders them, sends each one to Telegram for your approval, uploads
            approved videos to the next slot.
          </p>
        </div>
        <button
          onClick={() => save({ enabled: !running })}
          className={`px-8 py-4 rounded-2xl font-black text-white shadow-xl ${running ? "bg-orange-500" : "bg-green-600"}`}
        >
          {running ? "Pause" : "Start"}
        </button>
      </div>

      {!data.telegram && (
        <div className="p-4 bg-red-50 border border-red-200 rounded-2xl text-sm font-bold text-red-700">
          Telegram is not set up. Without it nobody can approve videos: set TELEGRAM_BOT_TOKEN and
          TELEGRAM_CHAT_ID.
        </div>
      )}

      <pre className="bg-slate-900 text-green-400 rounded-2xl p-6 text-xs whitespace-pre-wrap">
        {data.status_text}
      </pre>

      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-5">
        <label className="block space-y-1">
          <span className="text-xs font-black uppercase text-muted-foreground">
            Publish slots (IST)
          </span>
          <input
            value={form.slots}
            onChange={(e) => setForm({ ...form, slots: e.target.value })}
            className="w-full px-5 py-3 rounded-2xl bg-muted border-none font-bold"
            placeholder="Mon 18:00, Wed 18:00, Fri 18:00"
          />
        </label>
        <div className="grid grid-cols-2 gap-4">
          <label className="block space-y-1">
            <span className="text-xs font-black uppercase text-muted-foreground">
              Videos in flight (max)
            </span>
            <input
              type="number"
              min={1}
              max={20}
              value={form.buffer}
              onChange={(e) => setForm({ ...form, buffer: e.target.value })}
              className="w-full px-5 py-3 rounded-2xl bg-muted border-none font-bold"
            />
          </label>
          <label className="block space-y-1">
            <span className="text-xs font-black uppercase text-muted-foreground">
              New renders per day (max)
            </span>
            <input
              type="number"
              min={1}
              max={20}
              value={form.max_per_day}
              onChange={(e) => setForm({ ...form, max_per_day: e.target.value })}
              className="w-full px-5 py-3 rounded-2xl bg-muted border-none font-bold"
            />
          </label>
        </div>
        <label className="block space-y-1">
          <span className="text-xs font-black uppercase text-muted-foreground">
            Channel rotation
          </span>
          <select
            value={form.lang}
            onChange={(e) => setForm({ ...form, lang: e.target.value })}
            className="w-full px-5 py-3 rounded-2xl bg-muted border-none font-bold"
          >
            <option value="global_balanced">Global Polyglot (All 11 Languages Balanced)</option>
            <option value="mla_top4">Top 4 Global Viral (English, Spanish, Portuguese, Hindi)</option>
            <option value="balanced">Regional 4 (Telugu, English, Hindi, Tamil)</option>
            <option value="te">Telugu only</option>
            <option value="en">English only</option>
            <option value="es">Spanish only</option>
            <option value="pt">Portuguese only</option>
            <option value="hi">Hindi only</option>
            <option value="ar">Arabic only</option>
            <option value="id">Indonesian only</option>
            <option value="fr">French only</option>
            <option value="de">German only</option>
            <option value="bn">Bengali only</option>
            <option value="ta">Tamil only</option>
          </select>
          <span className="block text-xs text-muted-foreground">
            Global Polyglot rotates through high-RPM languages worldwide. Videos are generated and scheduled automatically.
          </span>
        </label>
        <div className="flex items-center justify-between p-4 bg-muted/40 rounded-2xl">
          <div>
            <span className="font-bold">Autonomous Auto-Approve</span>
            <p className="text-xs text-muted-foreground">
              Automatically approve and schedule newly rendered songs without waiting for Telegram tap
            </p>
          </div>
          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={form.auto_approve === "1"}
              onChange={(e) => {
                const next = e.target.checked ? "1" : "0";
                setForm({ ...form, auto_approve: next });
                save({ auto_approve: next });
              }}
              className="sr-only peer"
            />
            <div className="w-11 h-6 bg-muted peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-primary"></div>
          </label>
        </div>
        <label className="block space-y-1">
          <span className="text-xs font-black uppercase text-muted-foreground">
            Channel theme (topic ideas)
          </span>
          <textarea
            value={form.theme}
            onChange={(e) => setForm({ ...form, theme: e.target.value })}
            className="w-full h-24 px-5 py-3 rounded-2xl bg-muted border-none font-medium text-sm resize-none"
          />
        </label>
        <button
          onClick={() =>
            save({
              slots: form.slots,
              buffer: String(form.buffer),
              max_per_day: String(form.max_per_day),
              lang: form.lang,
              theme: form.theme,
            })
          }
          className="bg-primary text-white px-8 py-3 rounded-2xl font-black"
        >
          Save settings
        </button>
      </div>

      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
        <h3 className="text-xl font-black mb-4">Next free slots</h3>
        <ul className="space-y-2 text-sm font-bold">
          {data.next_slots.map((s: string) => (
            <li key={s}>
              {new Date(s).toLocaleString("en-IN", {
                timeZone: "Asia/Kolkata",
                weekday: "short",
                day: "numeric",
                month: "short",
                hour: "2-digit",
                minute: "2-digit",
              })}{" "}
              IST
            </li>
          ))}
        </ul>
        <p className="text-xs font-bold text-muted-foreground mt-4">
          Telegram commands: /status /slots /pause /resume /topic &lt;idea&gt;
        </p>
      </div>
    </div>
  );
}

function PremiumHubTab() {
  const { data: pricing } = useQuery({
    queryKey: ["revenue-pricing"],
    queryFn: () => api<any[]>("/api/revenue/pricing"),
  });

  const { data: tests } = useQuery({
    queryKey: ["thumbnail-tests"],
    queryFn: () => api<any[]>("/api/thumbnails/tests"),
  });

  return (
    <div className="space-y-8 animate-in fade-in duration-500">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">Premium Hub & AI Assets</h2>
          <p className="text-sm font-bold text-muted-foreground mt-1">Phase 11: Ultimate Scale</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Dynamic Pricing Engine */}
        <div className="bg-white p-8 rounded-[2.5rem] border border-border/50 shadow-sm">
          <div className="flex items-center gap-3 mb-8">
            <div className="p-2 bg-primary/10 text-primary rounded-xl">
              <Zap size={20} />
            </div>
            <h3 className="text-xl font-black">Dynamic Pricing Engine</h3>
          </div>
          <div className="space-y-4">
            {pricing?.map((p: any) => (
              <div
                key={p.id}
                className="flex items-center justify-between p-4 bg-muted/30 rounded-2xl border border-border/50"
              >
                <div>
                  <p className="text-xs font-black uppercase text-muted-foreground">
                    {p.product_slug}
                  </p>
                  <p className="text-lg font-black text-foreground">${p.current_price}</p>
                </div>
                <div className="text-right">
                  <p className="text-[10px] font-bold text-muted-foreground">
                    Base: ${p.base_price}
                  </p>
                  <p className="text-[10px] font-bold text-green-600">
                    +{Math.round(((p.current_price - p.base_price) / p.base_price) * 100)}% Surge
                  </p>
                </div>
              </div>
            ))}
            {!pricing?.length && (
              <p className="text-sm font-bold text-muted-foreground italic">
                No products optimized yet.
              </p>
            )}
          </div>
        </div>

        {/* AI Thumbnail A/B Testing */}
        <div className="bg-white p-8 rounded-[2.5rem] border border-border/50 shadow-sm">
          <div className="flex items-center gap-3 mb-8">
            <div className="p-2 bg-accent/10 text-accent rounded-xl">
              <Sparkles size={20} />
            </div>
            <h3 className="text-xl font-black">AI Thumbnail A/B Testing</h3>
          </div>
          <div className="space-y-4 max-h-[400px] overflow-y-auto pr-2">
            {tests?.map((t: any) => (
              <div
                key={t.id}
                className="flex items-center gap-4 p-4 bg-muted/30 rounded-2xl border border-border/50 relative overflow-hidden"
              >
                {t.is_winner === 1 && (
                  <div className="absolute top-0 right-0 bg-green-500 text-white text-[8px] font-black px-2 py-1 rounded-bl-lg">
                    WINNER
                  </div>
                )}
                <div className="w-16 h-12 bg-gray-200 rounded-lg flex-shrink-0 flex items-center justify-center text-[10px] font-black">
                  IMG {t.variant_name}
                </div>
                <div className="flex-grow">
                  <p className="text-[10px] font-black uppercase text-muted-foreground truncate max-w-[150px]">
                    {t.video_title}
                  </p>
                  <div className="flex items-center gap-4 mt-1">
                    <span className="text-sm font-black">CTR: {(t.ctr * 100).toFixed(1)}%</span>
                    <span className="text-[10px] font-bold text-muted-foreground">
                      {t.impressions} Views
                    </span>
                  </div>
                </div>
              </div>
            ))}
            {!tests?.length && (
              <p className="text-sm font-bold text-muted-foreground italic">No A/B tests active.</p>
            )}
          </div>
        </div>
      </div>

      {/* Membership Hub Preview */}
      <div className="bg-gradient-to-br from-primary/5 to-accent/5 p-8 rounded-[2.5rem] border border-primary/20">
        <div className="flex flex-col md:flex-row items-center gap-8">
          <div className="w-16 h-16 bg-white rounded-3xl shadow-xl flex items-center justify-center text-primary">
            <LockKeyhole size={32} />
          </div>
          <div className="flex-grow text-center md:text-left">
            <h3 className="text-2xl font-black mb-2">Parent Premium Hub</h3>
            <p className="text-sm font-medium text-muted-foreground max-w-xl">
              Membership logic initialized. Subscribers now have access to exclusive ad-free
              high-res downloads and priority song requests in the ecosystem.
            </p>
          </div>
          <button className="px-8 py-4 bg-primary text-white rounded-2xl font-black shadow-lg shadow-primary/20 hover:scale-105 transition-all">
            Manage Subscriptions
          </button>
        </div>
      </div>
    </div>
  );
}

function Stage0Status() {
  const { data, isLoading } = useQuery({
    queryKey: ["rollout-status"],
    queryFn: () => api<any>("/api/rollout/status"),
  });

  if (isLoading)
    return (
      <div className="bg-white p-8 rounded-[2rem] shadow-sm border border-border/50 animate-pulse h-64" />
    );

  return (
    <div className="bg-white p-8 rounded-[2rem] shadow-sm border border-border/50">
      <div className="flex justify-between items-start mb-6">
        <div>
          <h3 className="text-xl font-black">Stage 0 Retention (Target: 35%)</h3>
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-widest mt-1">
            Average 30s retention, from YouTube Studio
          </p>
        </div>
        <div
          className={`px-4 py-2 rounded-2xl font-black text-sm ${data?.complete ? "bg-green-100 text-green-600" : "bg-orange-100 text-orange-600"}`}
        >
          {data?.complete ? "Gate passed" : data?.measured ? "Measuring" : "Not measured yet"}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
        <div>
          <p className="text-6xl font-black text-primary">
            {data?.measured ? `${data.avg_retention.toFixed(1)}%` : "—"}
          </p>
          <div className="w-full h-3 bg-muted rounded-full mt-4 overflow-hidden">
            <div
              className="h-full bg-primary transition-all duration-1000"
              style={{ width: `${Math.min(100, ((data?.avg_retention || 0) / 35) * 100)}%` }}
            />
          </div>
        </div>
        <div className="space-y-3">
          {data?.criteria?.map((c: any) => (
            <div
              key={c.label}
              className="flex items-center justify-between p-3 bg-muted/30 rounded-2xl border border-border/50 gap-2"
            >
              <div className="flex items-center gap-3">
                <div
                  className={`w-2 h-2 rounded-full ${c.met ? "bg-green-500" : "bg-orange-500"}`}
                />
                <span className="text-xs font-bold">{c.label}</span>
              </div>
              {c.value && (
                <span className="text-[10px] font-black bg-white px-2 py-1 rounded-lg border border-border">
                  {c.value}
                </span>
              )}
              {c.met ? (
                <CheckCircle2 size={16} className="text-green-500" />
              ) : (
                <AlertCircle size={16} className="text-orange-500" />
              )}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function UsersTab() {
  const {
    data: users = [],
    isLoading,
    refetch,
  } = useQuery({ queryKey: ["users"], queryFn: () => api<any[]>("/api/users") });
  const [form, setForm] = useState({ email: "", password: "", role: "viewer" });

  const create = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api("/api/users", { method: "POST", json: form });
      toast.success("User created");
      setForm({ email: "", password: "", role: "viewer" });
      refetch();
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">User Management</h2>
      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              {["User", "Role", "2FA", "Last login", "Created"].map((h) => (
                <th
                  key={h}
                  className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {users.map((u: any) => (
              <tr key={u.id}>
                <td className="px-6 py-4 font-bold">{u.email}</td>
                <td className="px-6 py-4">
                  <span
                    className={`px-3 py-1 rounded-full text-[10px] font-black uppercase ${u.role === "admin" ? "bg-primary/10 text-primary" : "bg-muted text-muted-foreground"}`}
                  >
                    {u.role}
                  </span>
                </td>
                <td className="px-6 py-4 text-xs font-bold">{u.totp_enabled ? "on" : "off"}</td>
                <td className="px-6 py-4 text-xs text-muted-foreground">
                  {u.last_login_at ? new Date(u.last_login_at).toLocaleString() : "never"}
                </td>
                <td className="px-6 py-4 text-xs text-muted-foreground">
                  {new Date(u.created_at).toLocaleDateString()}
                </td>
              </tr>
            ))}
            {!isLoading && users.length === 0 && (
              <tr>
                <td colSpan={5} className="px-6 py-10 text-center font-bold text-muted-foreground">
                  No users.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <form
        onSubmit={create}
        className="bg-white p-8 rounded-[2rem] border border-border shadow-sm flex flex-wrap gap-3 items-end"
      >
        <input
          required
          type="email"
          placeholder="email"
          value={form.email}
          onChange={(e) => setForm({ ...form, email: e.target.value })}
          className="px-4 py-3 rounded-xl bg-muted border-none font-bold text-sm"
        />
        <input
          required
          type="password"
          minLength={12}
          placeholder="password (12+)"
          value={form.password}
          autoComplete="new-password"
          onChange={(e) => setForm({ ...form, password: e.target.value })}
          className="px-4 py-3 rounded-xl bg-muted border-none font-bold text-sm"
        />
        <select
          value={form.role}
          onChange={(e) => setForm({ ...form, role: e.target.value })}
          className="px-4 py-3 rounded-xl bg-muted border-none font-bold text-sm"
        >
          <option value="viewer">viewer (read-only)</option>
          <option value="admin">admin</option>
        </select>
        <button className="bg-primary text-white px-6 py-3 rounded-xl font-black text-sm">
          Add user
        </button>
      </form>
    </div>
  );
}

function AuthLogsTab() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("");

  const fetchLogs = () => {
    setLoading(true);
    api("/api/auth/logs")
      .then((data) => {
        setLogs(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  const handleExport = () => {
    window.open("/api/auth/logs/export", "_blank");
  };

  const filteredLogs = logs.filter(
    (log) =>
      (log.email || "").toLowerCase().includes(filter.toLowerCase()) ||
      (log.event || "").toLowerCase().includes(filter.toLowerCase()) ||
      (log.reason || "").toLowerCase().includes(filter.toLowerCase()),
  );

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-black">Authentication Logs</h2>
        <div className="flex gap-4">
          <input
            type="text"
            placeholder="Filter logs..."
            className="px-4 py-2 border rounded-xl font-bold text-sm focus:outline-none focus:ring-2 focus:ring-primary/20"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />
          <button
            onClick={handleExport}
            className="flex items-center gap-2 px-6 py-2 bg-primary text-white rounded-xl font-black text-sm shadow-sm hover:shadow-md transition-all"
          >
            Export CSV
          </button>
        </div>
      </div>

      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Time
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                User/Email
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Event
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                IP Address
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Audit / Detail
              </th>
            </tr>
          </thead>

          <tbody className="divide-y divide-border">
            {filteredLogs.map((log: any) => (
              <tr key={log.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 text-xs font-medium text-muted-foreground">
                  {new Date(log.ts).toLocaleString()}
                </td>
                <td className="px-6 py-4 font-bold">{log.email || "Unknown"}</td>
                <td className="px-6 py-4">
                  <span
                    className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${
                      log.event.includes("ok") || log.event === "login"
                        ? "bg-green-100 text-green-700"
                        : log.event.includes("fail") || log.event === "locked"
                          ? "bg-red-100 text-red-700"
                          : "bg-blue-100 text-blue-700"
                    }`}
                  >
                    {log.event}
                  </span>
                </td>
                <td className="px-6 py-4 text-xs font-mono">{log.ip}</td>
                <td className="px-6 py-4">
                  <div className="flex items-center gap-2">
                    {log.integrity ? (
                      <CheckCircle2 size={16} className="text-green-500" />
                    ) : (
                      <AlertCircle size={16} className="text-red-500" />
                    )}
                    <span className="text-[10px] font-medium max-w-[150px] truncate">
                      {log.reason}
                    </span>
                  </div>
                </td>
              </tr>
            ))}

            {!loading && logs.length === 0 && (
              <tr>
                <td colSpan={5} className="px-6 py-10 text-center font-bold text-muted-foreground">
                  No auth logs found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="bg-white p-6 rounded-3xl border border-border shadow-sm space-y-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div
              className={`p-3 rounded-2xl ${logs.length > 0 && logs.some((l: any) => l.integrity === false) ? "bg-red-100 text-red-600" : "bg-green-100 text-green-600"}`}
            >
              <ShieldCheck size={24} />
            </div>
            <div>
              <h4 className="font-black">Integrity Status</h4>
              <p className="text-xs font-bold text-muted-foreground">
                {logs.length > 0 && logs.some((l: any) => l.integrity === false)
                  ? "TAMPERING DETECTED: Some logs have invalid signatures!"
                  : "All logs verified with cryptographic signatures."}
              </p>
            </div>
          </div>
          <div className="text-right">
            <h4 className="font-black text-sm">Retention</h4>
            <p className="text-xs font-bold text-muted-foreground uppercase">90 Days (Standard)</p>
          </div>
        </div>

        <div className="pt-6 border-t border-border flex justify-between items-center">
          <div>
            <h4 className="font-black text-sm">Retention Management</h4>
            <p className="text-[10px] font-bold text-muted-foreground uppercase mt-1">
              Manual purge removes logs older than 90 days.
            </p>
          </div>
          <div className="flex gap-4">
            <button
              onClick={async () => {
                if (
                  !confirm(
                    "Are you sure you want to verify all log signatures? This may take a moment.",
                  )
                )
                  return;
                const data = await api("/api/auth/logs/verify", { method: "POST" });
                alert(
                  data.ok
                    ? "Integrity check passed! No tampering detected."
                    : `Integrity check FAILED! ${data.tampered_ids.length} records tampered.`,
                );
                fetchLogs();
              }}
              className="text-xs font-black text-primary hover:underline"
            >
              Verify Integrity Now
            </button>
            <button
              onClick={async () => {
                if (!confirm("Purge all logs older than 90 days? This action cannot be undone."))
                  return;
                const data = await api("/api/auth/logs/purge", { method: "POST" });
                alert(`Purge complete. ${data.count} rows removed.`);
                fetchLogs();
              }}
              className="text-xs font-black text-destructive hover:underline"
            >
              Trigger Manual Purge
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}

function OverviewTab() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      try {
        const overviewData = await api("/api/overview");

        setData({
          songs: overviewData.songs || 0,
          videos: overviewData.videos || 0,
          published: overviewData.published || 0,
          needs_you: overviewData.needs_you || 0,
          by_stage: overviewData.by_stage || {},
          subscribers: overviewData.subscribers || 0,
          total_views: overviewData.total_views || 0,
        });
      } catch (err) {
        console.error("Failed to fetch overview:", err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, []);

  const stats = [
    { label: "Total Songs", value: data?.songs || 0, icon: Music, color: "text-blue-500" },
    {
      label: "Total Subs",
      value: data?.subscribers?.toLocaleString() || 0,
      icon: Users,
      color: "text-primary",
    },
    {
      label: "Total Views",
      value: data?.total_views?.toLocaleString() || 0,
      icon: BarChart3,
      color: "text-accent",
    },
    {
      label: "Needs Attention",
      value: data?.needs_you || 0,
      icon: AlertCircle,
      color: "text-destructive",
    },
  ];

  if (loading)
    return (
      <div className="animate-pulse flex items-center justify-center py-20 font-black text-muted-foreground">
        Loading overview...
      </div>
    );

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">Dashboard Overview</h2>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div
              key={stat.label}
              className="bg-white p-6 rounded-3xl shadow-sm border border-border/50"
            >
              <div className="flex justify-between items-start mb-4">
                <div className={`p-3 rounded-2xl bg-muted ${stat.color}`}>
                  <Icon size={24} />
                </div>
              </div>
              <p className="text-muted-foreground font-bold">{stat.label}</p>
              <h3 className="text-4xl font-black mt-1">{stat.value}</h3>
            </div>
          );
        })}
      </div>

      {/* System Health Quick-Widget */}
      <HealthQuickWidget />

      <MetricsPanel />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <ProductionPipelineQuickView />
        <RevenueQuickWidget />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="bg-white p-8 rounded-[2rem] shadow-sm border border-border/50">
          <h3 className="text-xl font-black mb-6">Pipeline Funnel</h3>
          <div className="space-y-4">
            <div className="flex justify-between text-sm font-bold">
              <span>Planned</span>
              <span>{data?.by_stage?.planned || 0}</span>
            </div>
            <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
              <div
                className="h-full bg-primary"
                style={{
                  width: `${Math.min(100, ((data?.by_stage?.planned || 0) / (data?.videos || 1)) * 100)}%`,
                }}
              ></div>
            </div>

            <div className="flex justify-between text-sm font-bold">
              <span>Production</span>
              <span>{data?.videos - (data?.by_stage?.planned || 0) - (data?.published || 0)}</span>
            </div>
            <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
              <div
                className="h-full bg-accent"
                style={{
                  width: `${Math.min(100, ((data?.videos - (data?.by_stage?.planned || 0) - (data?.published || 0)) / (data?.videos || 1)) * 100)}%`,
                }}
              ></div>
            </div>

            <div className="flex justify-between text-sm font-bold">
              <span>Published</span>
              <span>{data?.published || 0}</span>
            </div>
            <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
              <div
                className="h-full bg-green-500"
                style={{
                  width: `${Math.min(100, ((data?.published || 0) / (data?.videos || 1)) * 100)}%`,
                }}
              ></div>
            </div>
          </div>
        </div>

        <Stage0Status />
      </div>
    </div>
  );
}

const STAGE_LABEL: Record<string, string> = {
  planned: "Plan",
  song_pending: "Waiting for Suno song",
  song_ready: "Song ready",
  timed: "Timing map built",
  images_done: "Images done",
  clips_done: "Clips done",
  assembled: "Assembled",
  awaiting_approval: "Waiting for approval",
  approved: "Approved",
  scheduled: "Scheduled on YouTube",
  published: "Live",
  failed: "Failed",
};

const PIPELINE_COLUMNS: { id: string; label: string; stages: string[] }[] = [
  { id: "plan", label: "Plan & Song", stages: ["planned", "song_pending", "song_ready"] },
  { id: "render", label: "Rendering", stages: ["timed", "images_done", "clips_done", "assembled"] },
  { id: "review", label: "Review", stages: ["awaiting_approval"] },
  { id: "approved", label: "Approved", stages: ["approved"] },
  { id: "scheduled", label: "Scheduled", stages: ["scheduled"] },
  { id: "live", label: "Live", stages: ["published"] },
  { id: "failed", label: "Failed", stages: ["failed"] },
];

const LANG_NAME: Record<string, string> = {
  te: "Telugu",
  en: "English",
  ta: "Tamil",
  hi: "Hindi",
  es: "Spanish",
  pt: "Portuguese",
  ar: "Arabic",
  id: "Indonesian",
  fr: "French",
  de: "German",
  bn: "Bengali",
};

function jobRunning(job: any) {
  return job && (job.status === "running" || job.status === "pending");
}

function PipelineTab({ isAdmin }: { isAdmin: boolean }) {
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const { data: videos = [], refetch } = useQuery({
    queryKey: ["videos"],
    queryFn: () => api<any[]>("/api/videos"),
    // poll faster while something is rendering
    refetchInterval: (q) =>
      Array.isArray(q.state.data) && q.state.data.some((v: any) => jobRunning(v.job))
        ? 4000
        : 20000,
  });

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">Video Pipeline</h2>
          <p className="text-sm font-bold text-muted-foreground mt-1">
            Lyrics → Suno song → server render → your approval → YouTube
          </p>
        </div>
        <button
          onClick={() => refetch()}
          className="flex items-center gap-2 px-4 py-2 bg-white border rounded-xl font-bold text-sm"
        >
          <RefreshCw size={16} /> Refresh
        </button>
      </div>

      {videos.length === 0 && (
        <div className="py-20 text-center bg-white rounded-[2rem] border-2 border-dashed border-border">
          <Music size={48} className="mx-auto text-muted-foreground mb-4 opacity-20" />
          <p className="text-lg font-bold text-muted-foreground">
            No productions yet. Start one from "New Song".
          </p>
        </div>
      )}

      <div className="flex gap-6 overflow-x-auto pb-6">
        {PIPELINE_COLUMNS.map((col) => {
          const colVideos = videos.filter((v: any) => col.stages.includes(v.stage));
          if (col.id === "failed" && colVideos.length === 0) return null;
          return (
            <div key={col.id} className="min-w-[280px] flex flex-col gap-4">
              <div className="flex items-center justify-between px-2">
                <h3 className="font-black uppercase tracking-wider text-sm text-muted-foreground">
                  {col.label}
                </h3>
                <span className="bg-muted px-2 py-1 rounded-lg text-xs font-bold">
                  {colVideos.length}
                </span>
              </div>
              {colVideos.map((video: any) => (
                <div
                  key={video.id}
                  onClick={() => setSelectedId(video.id)}
                  className="bg-white p-4 rounded-2xl shadow-sm border border-border hover:shadow-md transition-shadow cursor-pointer group"
                >
                  <div className="aspect-video bg-muted rounded-xl mb-4 overflow-hidden relative">
                    <div className="absolute inset-0 flex items-center justify-center opacity-20">
                      <Video size={40} />
                    </div>
                    {video.thumb_path && (
                      <img
                        src={mediaUrl(video.thumb_path)}
                        alt=""
                        className="absolute inset-0 w-full h-full object-cover"
                      />
                    )}
                  </div>
                  <h4 className="font-bold mb-1 group-hover:text-primary transition-colors">
                    {video.title || video.topic}
                  </h4>
                  <div className="flex justify-between items-center">
                    <span className="text-xs bg-orange-100 text-orange-600 px-2 py-1 rounded-md font-bold">
                      {LANG_NAME[video.lang] || video.lang}
                    </span>
                    <span className="text-[10px] text-muted-foreground font-bold">
                      {STAGE_LABEL[video.stage] || video.stage}
                    </span>
                  </div>
                  {jobRunning(video.job) && (
                    <div className="mt-3">
                      <div className="w-full h-2 bg-muted rounded-full overflow-hidden">
                        <div
                          className="h-full bg-primary transition-all"
                          style={{ width: `${video.job.progress || 2}%` }}
                        />
                      </div>
                      <p className="text-[10px] font-bold text-muted-foreground mt-1 truncate">
                        {video.job.message}
                      </p>
                    </div>
                  )}
                  {video.youtube_id && (
                    <div className="mt-2 flex items-center gap-1 text-[10px] font-bold text-red-600">
                      <Youtube size={12} />
                      <span>YT: {video.youtube_id}</span>
                    </div>
                  )}
                </div>
              ))}
            </div>
          );
        })}
      </div>

      {selectedId !== null && (
        <VideoDetail
          id={selectedId}
          isAdmin={isAdmin}
          onClose={() => {
            setSelectedId(null);
            refetch();
          }}
        />
      )}
    </div>
  );
}

function CopyBox({ label, text }: { label: string; text: string }) {
  return (
    <div className="space-y-1">
      <div className="flex justify-between items-center">
        <span className="text-[10px] font-black uppercase text-muted-foreground">{label}</span>
        <button
          onClick={() =>
            navigator.clipboard.writeText(text).then(() => toast.success(`${label} copied`))
          }
          className="text-[10px] font-black text-primary hover:underline"
        >
          Copy
        </button>
      </div>
      <pre className="bg-muted rounded-xl p-3 text-xs whitespace-pre-wrap max-h-48 overflow-y-auto font-medium">
        {text}
      </pre>
    </div>
  );
}

function toIstInput(iso: string | null) {
  if (!iso) return "";
  const d = new Date(new Date(iso).getTime() + 5.5 * 3600 * 1000);
  return d.toISOString().slice(0, 16);
}

function ShortsInspector({ shorts, videoTitle }: { shorts: any[]; videoTitle: string }) {
  const [activeIdx, setActiveIdx] = useState(0);
  const [device, setDevice] = useState<"mobile" | "tablet" | "desktop">("mobile");
  const [showSafeZone, setShowSafeZone] = useState(true);

  if (!shorts || shorts.length === 0) return null;
  const currentShort = shorts[activeIdx] || shorts[0];

  return (
    <div className="mt-8 border-t pt-6">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <h4 className="text-sm font-black uppercase tracking-wider text-foreground flex items-center gap-2">
            <Smartphone size={16} className="text-primary" />
            Generated Shorts & Device Fit Inspector ({shorts.length})
          </h4>
          <p className="text-xs text-muted-foreground font-medium">
            3 non-overlapping 30s vertical cuts formatted for YouTube Shorts & Instagram Reels.
          </p>
        </div>

        {/* Device Switcher */}
        <div className="flex items-center gap-1 bg-muted p-1 rounded-xl">
          <button
            type="button"
            onClick={() => setDevice("mobile")}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-all ${
              device === "mobile" ? "bg-white text-primary shadow-sm" : "text-muted-foreground hover:text-foreground"
            }`}
          >
            <Smartphone size={14} /> Mobile 9:16
          </button>
          <button
            type="button"
            onClick={() => setDevice("tablet")}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-all ${
              device === "tablet" ? "bg-white text-primary shadow-sm" : "text-muted-foreground hover:text-foreground"
            }`}
          >
            <Tablet size={14} /> Tablet
          </button>
          <button
            type="button"
            onClick={() => setDevice("desktop")}
            className={`px-3 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 transition-all ${
              device === "desktop" ? "bg-white text-primary shadow-sm" : "text-muted-foreground hover:text-foreground"
            }`}
          >
            <Monitor size={14} /> Desktop
          </button>
        </div>
      </div>

      {/* Tabs for the 3 shorts */}
      <div className="flex flex-wrap gap-2 mb-4">
        {shorts.map((sh, i) => (
          <button
            key={sh.id || i}
            type="button"
            onClick={() => setActiveIdx(i)}
            className={`px-4 py-2 rounded-xl text-xs font-black transition-all flex items-center gap-2 ${
              activeIdx === i
                ? "bg-primary text-white shadow-md scale-[1.02]"
                : "bg-muted text-muted-foreground hover:bg-muted/80"
            }`}
          >
            <span>Short #{sh.idx || i + 1}</span>
            {sh.publish_at && (
              <span className="text-[10px] opacity-80">
                ({new Date(sh.publish_at).toLocaleTimeString("en-IN", { timeZone: "Asia/Kolkata", hour: "2-digit", minute: "2-digit" })} IST)
              </span>
            )}
          </button>
        ))}

        {device === "mobile" && (
          <button
            type="button"
            onClick={() => setShowSafeZone(!showSafeZone)}
            className={`ml-auto px-3 py-1.5 rounded-xl text-xs font-bold border transition-colors flex items-center gap-1.5 ${
              showSafeZone
                ? "bg-amber-50 text-amber-700 border-amber-300"
                : "bg-white text-muted-foreground border-border hover:bg-muted"
            }`}
          >
            <Eye size={14} />
            {showSafeZone ? "Hide Safe Zone Overlay" : "Show Safe Zone Overlay"}
          </button>
        )}
      </div>

      {/* Player and device viewport */}
      <div className="bg-slate-950 p-6 rounded-3xl flex flex-col md:flex-row items-center justify-center gap-8">
        <div
          className={`relative overflow-hidden rounded-2xl bg-black border-4 border-slate-800 shadow-2xl transition-all duration-300 ${
            device === "mobile"
              ? "w-[270px] h-[480px]"
              : device === "tablet"
              ? "w-[360px] h-[480px]"
              : "w-[480px] h-[270px]"
          }`}
        >
          {currentShort.path ? (
            <video
              key={currentShort.path}
              src={mediaUrl(currentShort.path)}
              controls
              loop
              playsInline
              className="w-full h-full object-cover"
            />
          ) : (
            <div className="w-full h-full flex items-center justify-center text-white/50 text-xs font-bold">
              Short not generated yet
            </div>
          )}

          {/* YouTube Shorts UI Overlay for Mobile view */}
          {device === "mobile" && showSafeZone && (
            <div className="pointer-events-none absolute inset-0 z-10 flex flex-col justify-between p-3">
              {/* Top safe zone border & header simulation */}
              <div className="w-full flex justify-between items-center bg-black/40 backdrop-blur-xs p-1.5 rounded-lg text-white text-[10px] font-bold">
                <span>Top Safe Margin (Header UI)</span>
                <span className="text-[9px] bg-red-600/80 px-1.5 py-0.5 rounded">Safe Area</span>
              </div>

              {/* Middle Safe Zone Indicator (75% central action safe zone) */}
              <div className="my-auto mx-3 h-[52%] border-2 border-dashed border-amber-400/80 rounded-2xl relative flex items-center justify-center">
                <span className="text-[9px] font-black uppercase text-amber-300 bg-black/70 px-2.5 py-1 rounded-full border border-amber-400/40">
                  Focal Safe Zone (Characters & Subs)
                </span>
              </div>

              {/* YouTube Shorts floating action buttons (simulating mobile right rail) */}
              <div className="absolute right-2 bottom-20 flex flex-col items-center gap-2.5 text-white text-[9px] font-bold bg-black/50 backdrop-blur-xs p-1.5 rounded-xl border border-white/10">
                <div className="flex flex-col items-center"><ThumbsUp size={13} /><span>Like</span></div>
                <div className="flex flex-col items-center"><MessageSquare size={13} /><span>Chat</span></div>
                <div className="flex flex-col items-center"><Share2 size={13} /><span>Share</span></div>
              </div>

              {/* Bottom safe zone simulation (Title, sound, channel) */}
              <div className="w-full bg-gradient-to-t from-black/90 via-black/50 to-transparent p-2 text-white">
                <div className="flex items-center gap-1.5 text-[10px] font-bold">
                  <div className="w-4 h-4 rounded-full bg-orange-500 flex items-center justify-center text-[8px] font-black">T</div>
                  <span>@TotoMimiTV</span>
                </div>
                <p className="text-[10px] font-medium line-clamp-1 mt-0.5 text-white/90">
                  {videoTitle || "Toto & Mimi Kids Song"}
                </p>
                <div className="text-[8px] text-amber-300 font-semibold mt-1">
                  Bottom Margin (Protected for Sound & Title)
                </div>
              </div>
            </div>
          )}
        </div>

        {/* Metadata and Quick Download */}
        <div className="text-white space-y-3 max-w-sm">
          <div className="inline-flex items-center gap-2 px-3 py-1 bg-green-500/20 text-green-400 border border-green-500/30 rounded-full text-xs font-bold">
            <CheckCircle2 size={14} /> All Devices Verified Safe
          </div>
          <h5 className="font-bold text-base">Short #{currentShort.idx || activeIdx + 1} Preview</h5>
          <p className="text-xs text-slate-400 leading-relaxed">
            Framed with 1080x1920 vertical canvas. Background Gaussian blur maintains 16:9 full-scene clarity while protecting characters and lyric text from YouTube mobile UI occlusion across all phones (16:9, 19.5:9, 20:9) and tablets.
          </p>
          <div className="pt-2 flex flex-wrap gap-2">
            {currentShort.path && (
              <a
                href={mediaUrl(currentShort.path)}
                download={`short_${activeIdx + 1}.mp4`}
                className="px-4 py-2 bg-white/10 hover:bg-white/20 text-white rounded-xl text-xs font-bold flex items-center gap-2 transition-colors"
              >
                <Download size={14} /> Download Short #{activeIdx + 1}
              </a>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function VideoDetail({
  id,
  isAdmin,
  onClose,
}: {
  id: number;
  isAdmin: boolean;
  onClose: () => void;
}) {
  const qc = useQueryClient();
  const [busy, setBusy] = useState(false);
  const [qcNote, setQcNote] = useState("");
  const [publishAt, setPublishAt] = useState("");

  const { data: v, refetch } = useQuery({
    queryKey: ["video", id],
    queryFn: () => api<any>(`/api/videos/${id}`),
  });
  const latestJob = v?.jobs?.[0];
  const { data: job } = useQuery({
    queryKey: ["job", latestJob?.id],
    queryFn: () => api<any>(`/api/jobs/${latestJob.id}`),
    enabled: !!latestJob,
    refetchInterval: (q) => (jobRunning(q.state.data) ? 3000 : false),
  });
  useEffect(() => {
    if (job && !jobRunning(job)) refetch();
  }, [job?.status]);
  useEffect(() => {
    if (v?.publish_at) setPublishAt(toIstInput(v.publish_at));
  }, [v?.publish_at]);
  const { data: qcHistory = [] } = useQuery({
    queryKey: ["qc", id],
    queryFn: () => api<any[]>(`/api/pipeline/qc/${id}`),
  });

  const run = async (fn: () => Promise<any>, ok?: string) => {
    setBusy(true);
    try {
      await fn();
      if (ok) toast.success(ok);
      await refetch();
      qc.invalidateQueries({ queryKey: ["videos"] });
      qc.invalidateQueries({ queryKey: ["qc", id] });
    } catch (e: any) {
      toast.error(e?.message || "Request failed");
    } finally {
      setBusy(false);
    }
  };

  const uploadSong = (file: File) =>
    run(async () => {
      const fd = new FormData();
      fd.append("file", file);
      await api(`/api/videos/${id}/song`, { method: "POST", body: fd });
    }, "Song uploaded");

  if (!v) return null;
  const running = jobRunning(job);
  const canRender =
    isAdmin && !running && !["approved", "scheduled", "published"].includes(v.stage);
  const nextStep = !v.lyrics
    ? "Press 'Write lyrics': the server writes the lyrics and Suno style (one AI call — Gemini by default)."
    : !v.has_song
      ? "Copy the lyrics and style into Suno (suno.com → Custom), download the WAV and upload it below."
      : [
            "song_ready",
            "song_pending",
            "planned",
            "failed",
            "timed",
            "images_done",
            "clips_done",
            "assembled",
          ].includes(v.stage)
        ? "Press Render to make the video on the server (images → clips → final video)."
        : v.stage === "awaiting_approval"
          ? "Watch the video. Approve it, or request changes."
          : v.stage === "approved"
            ? "Pick the publish time (IST) and upload to YouTube."
            : v.stage === "scheduled"
              ? "Uploaded. In YouTube Studio set 'Altered content = Yes'."
              : "";

  return (
    <div className="fixed inset-0 bg-black/60 flex items-start justify-center p-4 z-50 overflow-y-auto">
      <div className="bg-white rounded-[2.5rem] p-8 max-w-4xl w-full shadow-2xl relative my-8">
        <button
          onClick={onClose}
          className="absolute top-6 right-6 p-2 rounded-full hover:bg-muted font-bold"
        >
          ✕
        </button>
        <h3 className="text-2xl font-black mb-1">{v.title || v.topic}</h3>
        <p className="text-sm font-bold text-muted-foreground mb-6">
          {LANG_NAME[v.lang] || v.lang} · {STAGE_LABEL[v.stage] || v.stage}
          {v.publish_at && (
            <>
              {" "}
              · publishes{" "}
              {new Date(v.publish_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })} IST
            </>
          )}
        </p>

        {nextStep && (
          <div className="p-4 bg-primary/5 border border-primary/20 rounded-2xl mb-6 text-sm font-bold text-primary">
            Next: {nextStep}
          </div>
        )}
        {v.error && (
          <div className="p-4 bg-red-50 border border-red-200 rounded-2xl mb-6 text-xs font-bold text-red-700 break-words">
            {v.error}
          </div>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-8">
          <div className="space-y-4">
            {v.lyrics ? (
              <>
                <CopyBox label="Lyrics (paste into Suno)" text={v.lyrics} />
                <CopyBox label="Style of music" text={v.suno_style} />
              </>
            ) : (
              <p className="text-sm font-bold text-muted-foreground">No lyrics yet.</p>
            )}
            {isAdmin && v.lyrics && (
              <label className="block p-4 bg-muted rounded-2xl cursor-pointer">
                <span className="text-xs font-black uppercase text-muted-foreground">
                  {v.has_song
                    ? "Replace Suno song (.wav / .mp3)"
                    : "Upload Suno song (.wav / .mp3)"}
                </span>
                <input
                  type="file"
                  accept=".wav,.mp3,audio/*"
                  disabled={busy || running}
                  className="block mt-2 text-xs font-bold"
                  onChange={(e) => e.target.files?.[0] && uploadSong(e.target.files[0])}
                />
                {v.has_song && (
                  <span className="text-[10px] font-black text-green-600">
                    ✓ song on the server
                  </span>
                )}
              </label>
            )}
          </div>

          <div className="space-y-4">
            <div className="aspect-video bg-black rounded-3xl overflow-hidden">
              {v.video_path ? (
                <video
                  src={mediaUrl(v.video_path)}
                  controls
                  className="w-full h-full"
                  poster={v.thumb_path ? mediaUrl(v.thumb_path) : undefined}
                />
              ) : (
                <div className="w-full h-full flex flex-col items-center justify-center text-white opacity-40">
                  <Video size={60} />
                  <p className="mt-2 font-bold text-sm">Video not rendered yet</p>
                </div>
              )}
            </div>

            {isAdmin && (
              <div className="flex flex-wrap gap-3">
                <button
                  disabled={!canRender || busy}
                  onClick={() =>
                    run(() => api(`/api/videos/${id}/render`, { method: "POST" }), "Render started")
                  }
                  className="flex-grow bg-primary text-white py-3 rounded-2xl font-black text-sm disabled:opacity-40 flex items-center justify-center gap-2"
                >
                  <Play size={16} /> {v.lyrics ? "Render on server" : "Write lyrics"}
                </button>
                {running && (
                  <button
                    disabled={busy}
                    onClick={() =>
                      run(() => api(`/api/jobs/${job.id}/cancel`, { method: "POST" }), "Cancelled")
                    }
                    className="px-4 bg-destructive/10 text-destructive rounded-2xl font-black text-sm"
                  >
                    Cancel
                  </button>
                )}
              </div>
            )}

            {job && (
              <div className="space-y-2">
                <div className="flex justify-between text-[10px] font-black uppercase text-muted-foreground">
                  <span>
                    Job {job.id} · {job.type} · {job.status}
                  </span>
                  <span>{job.progress}%</span>
                </div>
                <div className="w-full h-2 bg-muted rounded-full overflow-hidden">
                  <div
                    className={`h-full transition-all ${job.status === "failed" ? "bg-destructive" : "bg-primary"}`}
                    style={{ width: `${job.progress || 0}%` }}
                  />
                </div>
                <p className="text-xs font-bold">{job.message}</p>
                {job.log?.length > 0 && (
                  <pre className="bg-slate-900 text-green-400 rounded-xl p-3 text-[10px] max-h-40 overflow-y-auto whitespace-pre-wrap">
                    {job.log.slice(-25).join("\n")}
                  </pre>
                )}
              </div>
            )}
          </div>
        </div>

        {v.shorts && v.shorts.length > 0 && (
          <ShortsInspector shorts={v.shorts} videoTitle={v.title || v.topic} />
        )}

        {isAdmin && v.stage === "awaiting_approval" && (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6 mb-8 p-6 bg-muted/40 rounded-3xl">
            <div className="space-y-3">
              <h4 className="font-black uppercase text-xs tracking-wider text-muted-foreground">
                Review
              </h4>
              <textarea
                value={qcNote}
                onChange={(e) => setQcNote(e.target.value)}
                placeholder="Notes (what to change)..."
                className="w-full h-24 px-4 py-3 rounded-2xl bg-white border-none text-sm resize-none"
              />
              <div className="flex gap-3">
                <button
                  disabled={busy}
                  onClick={() =>
                    run(async () => {
                      await api(`/api/pipeline/qc/${id}`, {
                        method: "POST",
                        json: { status: "approved", notes: qcNote, stage: v.stage },
                      });
                      await api(`/api/videos/${id}/approve`, { method: "POST" });
                      setQcNote("");
                    }, "Approved")
                  }
                  className="flex-grow bg-primary text-white py-3 rounded-2xl font-black text-sm flex items-center justify-center gap-2"
                >
                  <CheckCircle2 size={16} /> Approve
                </button>
                <button
                  disabled={busy}
                  onClick={() =>
                    run(async () => {
                      await api(`/api/pipeline/qc/${id}`, {
                        method: "POST",
                        json: { status: "changes_requested", notes: qcNote, stage: v.stage },
                      });
                      setQcNote("");
                    }, "Changes requested")
                  }
                  className="flex-grow bg-destructive/10 text-destructive py-3 rounded-2xl font-black text-sm"
                >
                  Request changes
                </button>
              </div>
            </div>
            <QcHistory items={qcHistory} />
          </div>
        )}

        {isAdmin && v.stage === "approved" && (
          <div className="p-6 bg-green-50 border border-green-200 rounded-3xl mb-8 space-y-4">
            <h4 className="font-black uppercase text-xs tracking-wider text-green-800">
              Publish to YouTube
            </h4>
            <div className="flex flex-wrap items-end gap-3">
              <label className="space-y-1">
                <span className="text-[10px] font-black uppercase text-muted-foreground block">
                  Publish time (IST)
                </span>
                <input
                  type="datetime-local"
                  value={publishAt}
                  onChange={(e) => setPublishAt(e.target.value)}
                  className="px-4 py-3 rounded-xl bg-white border font-bold text-sm"
                />
              </label>
              <button
                disabled={busy || !publishAt || running}
                onClick={() =>
                  run(async () => {
                    await api(`/api/videos/${id}/schedule`, {
                      method: "POST",
                      json: { publish_at: publishAt.replace("T", " ") },
                    });
                    await api(`/api/videos/${id}/publish`, { method: "POST" });
                  }, "Upload started")
                }
                className="bg-red-600 text-white px-6 py-3 rounded-2xl font-black text-sm flex items-center gap-2 disabled:opacity-40"
              >
                <Youtube size={16} /> Schedule & upload
              </button>
            </div>
            <p className="text-[10px] font-bold text-green-800">
              The video and its 3 shorts are uploaded as private and go live at this time.
              Afterwards set "Altered content = Yes" in YouTube Studio.
            </p>
          </div>
        )}

        {v.stage !== "awaiting_approval" && qcHistory.length > 0 && <QcHistory items={qcHistory} />}

        <div className="flex justify-end pt-4 border-t mt-6">
          <button onClick={onClose} className="px-8 bg-muted py-3 rounded-2xl font-bold text-sm">
            Close
          </button>
        </div>
      </div>
    </div>
  );
}

function QcHistory({ items }: { items: any[] }) {
  return (
    <div className="space-y-3">
      <h4 className="font-black uppercase text-xs tracking-wider text-muted-foreground">
        Review History
      </h4>
      <div className="bg-muted rounded-2xl p-4 max-h-52 overflow-y-auto space-y-3">
        {items.length === 0 ? (
          <p className="text-xs font-bold text-muted-foreground text-center py-6">
            No reviews yet.
          </p>
        ) : (
          items.map((qc) => (
            <div key={qc.id} className="bg-white p-3 rounded-xl border border-border">
              <div className="flex justify-between items-start mb-1">
                <span
                  className={`text-[9px] font-black uppercase px-2 py-0.5 rounded ${qc.status === "approved" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"}`}
                >
                  {qc.status.replace("_", " ")}
                </span>
                <span className="text-[9px] font-bold text-muted-foreground">
                  {new Date(qc.ts).toLocaleString()}
                </span>
              </div>
              <p className="text-xs font-medium">{qc.notes || "No notes."}</p>
              <div className="mt-1 text-[9px] font-black text-muted-foreground uppercase">
                Stage: {qc.stage} · By: {qc.reviewer}
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
}

function NewSongTab({ onCreated }: { onCreated: () => void }) {
  const [topic, setTopic] = useState("");
  const [slug, setSlug] = useState("");
  // Stage 0-1 is Telugu only (README section 6); other languages come with stage 2
  const [langs, setLangs] = useState(["te"]);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (langs.length === 0) {
      toast.error("Pick at least one language");
      return;
    }
    setLoading(true);
    try {
      await api("/api/songs", { method: "POST", json: { topic, slug, langs } });
      toast.success("Production created. Open it in Video Pipeline and press 'Write lyrics'.");
      setTopic("");
      setSlug("");
      onCreated();
    } catch (err: any) {
      toast.error(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl mx-auto space-y-8">
      <h2 className="text-3xl font-black">Start New Production</h2>

      <div className="bg-white p-8 rounded-[2rem] shadow-sm border border-border">
        <form className="space-y-6" onSubmit={handleSubmit}>
          <div className="space-y-2">
            <label className="text-sm font-bold ml-1">Song Topic</label>
            <input
              type="text"
              required
              minLength={3}
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. Learning colors with fruits"
              className="w-full px-5 py-4 rounded-2xl bg-muted border-none focus:ring-2 focus:ring-primary font-medium"
            />
          </div>

          <div className="space-y-2">
            <label className="text-sm font-bold ml-1">Internal name (optional)</label>
            <input
              type="text"
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="made from the topic if left empty"
              className="w-full px-5 py-4 rounded-2xl bg-muted border-none focus:ring-2 focus:ring-primary font-mono text-sm"
            />
          </div>

          <div className="space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <label className="text-sm font-black ml-1 block">Target Global Languages ({langs.length} selected)</label>
                <p className="text-xs text-muted-foreground ml-1">Target world-class reach using Polyglot Multi-Language Audio (MLA)</p>
              </div>
              <div className="flex gap-2">
                <button
                  type="button"
                  onClick={() => setLangs(["en", "es", "pt", "hi"])}
                  className="px-3 py-1 bg-primary/10 text-primary hover:bg-primary/20 text-xs font-black rounded-lg transition-colors"
                >
                  Global Top 4 (US/LatAm/BR/IN)
                </button>
                <button
                  type="button"
                  onClick={() => setLangs(["en"])}
                  className="px-3 py-1 bg-muted hover:bg-muted/80 text-xs font-bold rounded-lg transition-colors"
                >
                  Reset
                </button>
              </div>
            </div>

            {[
              {
                tier: "Tier 1: Global Giants (Billions of Kids Views & Top RPM)",
                items: [
                  { id: "en", label: "English", flag: "🇺🇸", desc: "Global #1, Highest RPM ($5-$10)" },
                  { id: "es", label: "Spanish", flag: "🇪🇸", desc: "El Reino Infantil / Cocomelon Español (#2 Worldwide)" },
                  { id: "pt", label: "Portuguese", flag: "🇧🇷", desc: "Brazil & Portugal (Top-3 YouTube Watchtime)" },
                  { id: "hi", label: "Hindi", flag: "🇮🇳", desc: "ChuChu TV / Infobells (Massive Demographics)" },
                ]
              },
              {
                tier: "Tier 2: High Growth & High Screen Time",
                items: [
                  { id: "ar", label: "Arabic", flag: "🇸🇦", desc: "Middle East / Gulf States (Top Kids Engagement)" },
                  { id: "id", label: "Indonesian", flag: "🇮🇩", desc: "Southeast Asia Fast Growing Youth Population" },
                  { id: "fr", label: "French", flag: "🇫🇷", desc: "France, Canada & Francophone Africa" },
                  { id: "de", label: "German", flag: "🇩🇪", desc: "Central Europe High Monetization" },
                ]
              },
              {
                tier: "Tier 3: Regional Indian Powerhouses",
                items: [
                  { id: "te", label: "Telugu", flag: "🇮🇳", desc: "Toto & Mimi Core Original Home Channel" },
                  { id: "ta", label: "Tamil", flag: "🇮🇳", desc: "Tamil Nadu, Malaysia, Singapore" },
                  { id: "bn", label: "Bengali", flag: "🇮🇳", desc: "West Bengal & Bangladesh" },
                ]
              }
            ].map((section) => (
              <div key={section.tier} className="space-y-2">
                <p className="text-[11px] font-black uppercase tracking-wider text-muted-foreground ml-1">
                  {section.tier}
                </p>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  {section.items.map((lang) => {
                    const active = langs.includes(lang.id);
                    return (
                      <label
                        key={lang.id}
                        className={`flex items-start gap-3 p-3.5 rounded-2xl cursor-pointer border transition-all ${
                          active
                            ? "bg-primary/5 border-primary/40 shadow-xs"
                            : "bg-muted/50 border-transparent hover:bg-muted"
                        }`}
                      >
                        <input
                          type="checkbox"
                          checked={active}
                          onChange={(e) =>
                            setLangs(
                              e.target.checked
                                ? [...langs, lang.id]
                                : langs.filter((l) => l !== lang.id)
                            )
                          }
                          className="mt-0.5 w-4 h-4 rounded text-primary focus:ring-primary border-none bg-white"
                        />
                        <div className="flex-1 min-w-0">
                          <div className="flex items-center gap-2">
                            <span className="text-base">{lang.flag}</span>
                            <span className="font-black text-sm text-foreground">{lang.label}</span>
                          </div>
                          <p className="text-[11px] text-muted-foreground font-medium truncate mt-0.5">
                            {lang.desc}
                          </p>
                        </div>
                      </label>
                    );
                  })}
                </div>
              </div>
            ))}
          </div>

          <button
            disabled={loading}
            className="w-full bg-primary text-white text-lg font-black py-5 rounded-2xl shadow-xl hover:scale-[1.02] transition-all disabled:opacity-50"
          >
            {loading ? "Creating..." : "Create Production"}
          </button>
        </form>
      </div>
    </div>
  );
}

function ProductionPipelineTab() {
  const { data: pipeline, isLoading } = useQuery({
    queryKey: ["production-pipeline"],
    queryFn: () => api<any[]>("/api/pipeline/status"),
    refetchInterval: 10000,
  });

  const stageColor = (stage: string) =>
    stage === "failed"
      ? "bg-red-100 text-red-700"
      : stage === "awaiting_approval"
        ? "bg-yellow-100 text-yellow-700"
        : ["approved", "scheduled"].includes(stage)
          ? "bg-green-100 text-green-700"
          : ["timed", "images_done", "clips_done", "assembled"].includes(stage)
            ? "bg-orange-100 text-orange-700"
            : "bg-blue-100 text-blue-700";

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">Production Status</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {isLoading
          ? [1, 2, 3].map((i) => (
              <div
                key={i}
                className="bg-white h-48 rounded-[2rem] border border-border animate-pulse"
              />
            ))
          : pipeline?.map((item: any) => (
              <div
                key={item.id}
                className="bg-white p-6 rounded-[2rem] border border-border shadow-sm"
              >
                <div className="flex justify-between items-start mb-4">
                  <div className="w-12 h-12 bg-muted rounded-2xl flex items-center justify-center text-primary">
                    <Video size={24} />
                  </div>
                  <span
                    className={`px-3 py-1 rounded-full text-[10px] font-black uppercase ${stageColor(item.stage)}`}
                  >
                    {STAGE_LABEL[item.stage] || item.stage}
                  </span>
                </div>
                <h3 className="text-xl font-black mb-1">{item.title}</h3>
                <p className="text-xs font-bold text-muted-foreground uppercase mb-4">
                  {LANG_NAME[item.lang] || item.lang} · Updated{" "}
                  {new Date(item.updated_at).toLocaleString()}
                </p>
                {item.job && jobRunning(item.job) ? (
                  <>
                    <div className="w-full h-2 bg-muted rounded-full overflow-hidden">
                      <div
                        className="h-full bg-orange-500 transition-all"
                        style={{ width: `${item.job.progress || 2}%` }}
                      />
                    </div>
                    <p className="text-[10px] font-bold text-muted-foreground mt-2 truncate">
                      {item.job.message}
                    </p>
                  </>
                ) : item.error ? (
                  <p className="text-[10px] font-bold text-red-600 truncate" title={item.error}>
                    {item.error}
                  </p>
                ) : null}
              </div>
            ))}
        {!isLoading && pipeline?.length === 0 && (
          <div className="col-span-full py-20 text-center bg-white rounded-[2rem] border-2 border-dashed border-border">
            <Music size={48} className="mx-auto text-muted-foreground mb-4 opacity-20" />
            <p className="text-lg font-bold text-muted-foreground">Nothing in production.</p>
          </div>
        )}
      </div>
    </div>
  );
}

function CalendarTab() {
  const { data: upcoming = [], isLoading } = useQuery({
    queryKey: ["calendar"],
    queryFn: () => api<any[]>("/api/calendar"),
  });
  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">Release Calendar (IST)</h2>
      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              {["Publish time", "Video", "Language", "Stage"].map((h) => (
                <th
                  key={h}
                  className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {upcoming.map((v: any) => (
              <tr key={v.id}>
                <td className="px-6 py-4 font-bold text-sm">
                  {new Date(v.publish_at).toLocaleString("en-IN", { timeZone: "Asia/Kolkata" })}
                </td>
                <td className="px-6 py-4 font-bold">{v.title || v.topic}</td>
                <td className="px-6 py-4 text-sm">{LANG_NAME[v.lang] || v.lang}</td>
                <td className="px-6 py-4 text-xs font-black uppercase">
                  {STAGE_LABEL[v.stage] || v.stage}
                </td>
              </tr>
            ))}
            {!isLoading && upcoming.length === 0 && (
              <tr>
                <td colSpan={4} className="px-6 py-10 text-center font-bold text-muted-foreground">
                  Nothing scheduled yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function AdminSettingsTab() {
  const { data: secrets = [] } = useQuery({
    queryKey: ["secrets"],
    queryFn: () => api<any[]>("/api/admin/secrets"),
  });
  return (
    <div className="max-w-2xl space-y-4">
      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
        <h3 className="text-xl font-black mb-2">API Keys & Secrets</h3>
        <p className="text-xs font-bold text-muted-foreground mb-6">
          Read from /srv/toto/app/toto.env on the server. Values are never shown here.
        </p>
        <div className="space-y-3">
          {secrets.map((s: any) => (
            <div
              key={s.name}
              className="flex items-center justify-between p-4 bg-muted rounded-2xl"
            >
              <span className="font-mono text-sm font-bold">{s.name}</span>
              <span
                className={`text-[10px] font-black uppercase px-2 py-1 rounded-lg ${s.status === "configured" ? "bg-green-100 text-green-600" : s.status === "not used" ? "bg-muted text-muted-foreground" : "bg-red-100 text-red-600"}`}
              >
                {s.status}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function IntegrationsTab({ isAdmin }: { isAdmin: boolean }) {
  const qc = useQueryClient();
  const { data: sync } = useQuery({
    queryKey: ["sync-status"],
    queryFn: () => api<any>("/api/sync/status"),
    refetchInterval: 5000,
  });
  const { data: yt } = useQuery({
    queryKey: ["youtube-status"],
    queryFn: () => api<any>("/api/youtube/status"),
  });
  const { data: social } = useQuery({
    queryKey: ["social-status"],
    queryFn: () => api<any>("/api/social/status"),
  });
  const [metaForm, setMetaForm] = useState({ page_id: "", page_token: "", app_id: "", app_secret: "", user_token: "" });
  const [isConnectingMeta, setIsConnectingMeta] = useState(false);
  const [showMetaForm, setShowMetaForm] = useState(false);

  const connectMeta = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsConnectingMeta(true);
    try {
      const res = await api<any>("/api/social/connect", {
        method: "POST",
        json: metaForm,
      });
      toast.success(`Connected Facebook Page: ${res.page_name}`);
      qc.invalidateQueries({ queryKey: ["social-status"] });
      setShowMetaForm(false);
    } catch (err: any) {
      toast.error(err.message || "Failed to connect Meta account");
    } finally {
      setIsConnectingMeta(false);
    }
  };

  const disconnectMeta = async () => {
    try {
      await api("/api/social/disconnect", { method: "POST" });
      toast.success("Disconnected Facebook & Instagram");
      qc.invalidateQueries({ queryKey: ["social-status"] });
    } catch (err: any) {
      toast.error(err.message);
    }
  };
  const s = sync?.youtube;
  const running = s?.status === "running";

  const syncNow = async () => {
    try {
      await api("/api/sync/trigger?platform=youtube", { method: "POST" });
      qc.invalidateQueries({ queryKey: ["sync-status"] });
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  const uploadToken = async (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    try {
      await api("/api/youtube/token", { method: "POST", body: fd });
      toast.success("Toto & Mimi channel authorised");
      qc.invalidateQueries({ queryKey: ["youtube-status"] });
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">YouTube & Sync</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="bg-white p-8 rounded-[2.5rem] border border-border shadow-sm space-y-4">
          <div className="flex items-center gap-4">
            <div className="p-4 rounded-2xl bg-red-50 text-red-600">
              <Youtube size={32} />
            </div>
            <div>
              <h3 className="text-xl font-black">Channel authorisation</h3>
              <p className="text-xs font-bold text-muted-foreground">
                One Toto & Mimi global channel; all 11 global localized versions & Multi-Language Audio use this authorization
              </p>
            </div>
          </div>
          <div
            className={`p-3 rounded-xl text-xs font-bold ${yt?.client_secret ? "bg-green-50 text-green-700" : "bg-orange-50 text-orange-700"}`}
          >
            client_secret.json on server:{" "}
            {yt?.client_secret
              ? "yes"
              : "no (only needed to refresh tokens made elsewhere: the token file carries its own client id)"}
          </div>
          <div className="flex items-center justify-between p-4 bg-muted/40 rounded-2xl">
              <div>
                <span className="font-bold">{yt?.channel_name || "Toto & Mimi"}</span>
                <p className="text-xs text-muted-foreground">Global Polyglot Engine: 11 Languages (en, es, pt, hi, ar, id, fr, de, bn, te, ta)</p>
              </div>
              <div className="flex items-center gap-3">
                <span
                  className={`text-[10px] font-black uppercase px-2 py-1 rounded-lg ${yt?.authorized ? "bg-green-100 text-green-700" : "bg-muted text-muted-foreground"}`}
                >
                  {yt?.authorized ? "authorised" : "not authorised"}
                </span>
                {isAdmin && (
                  <label className="text-[10px] font-black text-primary cursor-pointer hover:underline">
                    Upload token
                    <input
                      type="file"
                      accept=".json,application/json"
                      className="hidden"
                      onChange={(e) => e.target.files?.[0] && uploadToken(e.target.files[0])}
                    />
                  </label>
                )}
              </div>
          </div>
          <p className="text-[11px] font-bold text-muted-foreground">
            Make the token on your PC:{" "}
            <code>python toto/scripts/youtube_authorise.py client_secret.json</code>{" "}
            (docs/GO_LIVE_TELUGU.md), then upload the file here.
          </p>
        </div>

        <div className="bg-white p-8 rounded-[2.5rem] border border-border shadow-sm space-y-4">
          <div className="flex items-center gap-4">
            <div className="p-4 rounded-2xl bg-blue-50 text-blue-600">
              <RefreshCw size={32} />
            </div>
            <div>
              <h3 className="text-xl font-black">Stats sync</h3>
              <span className="text-xs font-bold text-muted-foreground uppercase">
                {s?.status || "unknown"}
              </span>
            </div>
          </div>
          <div className="flex justify-between items-center">
            <span className="text-sm font-bold text-muted-foreground">Last sync</span>
            <span className="text-sm font-black">
              {s?.last_sync ? new Date(s.last_sync).toLocaleString() : "Never"}
            </span>
          </div>
          {s?.error && (
            <div className="p-3 bg-destructive/10 text-destructive rounded-xl text-xs font-bold">
              Error: {s.error}
            </div>
          )}
          {isAdmin && (
            <button
              disabled={running}
              onClick={syncNow}
              className="w-full flex items-center justify-center gap-2 bg-muted hover:bg-muted/80 disabled:opacity-50 py-4 rounded-2xl font-black"
            >
              <RefreshCw size={20} className={running ? "animate-spin" : ""} />{" "}
              {running ? "Syncing..." : "Sync subscribers & views now"}
            </button>
          )}
          <p className="text-[11px] font-bold text-muted-foreground">
            Automatic background stats sync runs daily for all 11 global languages.
          </p>
        </div>
      </div>

      {/* Meta (Facebook Page & Instagram Reels) Section */}
      <div className="bg-white p-8 rounded-[2.5rem] border border-border shadow-sm space-y-6">
        <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
          <div className="flex items-center gap-4">
            <div className="p-4 rounded-2xl bg-blue-50 text-blue-600 flex items-center gap-2">
              <Facebook size={26} />
              <Instagram size={26} className="text-pink-600" />
            </div>
            <div>
              <h3 className="text-xl font-black">Facebook Page & Instagram Reels</h3>
              <p className="text-xs font-bold text-muted-foreground">
                Automatic cross-posting of daily Shorts as Facebook Page Reels and Instagram Reels
              </p>
            </div>
          </div>
          {isAdmin && (
            <div className="flex items-center gap-3">
              {social?.facebook?.connected ? (
                <button
                  onClick={disconnectMeta}
                  className="px-4 py-2 bg-destructive/10 text-destructive hover:bg-destructive/20 rounded-xl text-xs font-black transition"
                >
                  Disconnect
                </button>
              ) : (
                <button
                  onClick={() => setShowMetaForm(!showMetaForm)}
                  className="px-5 py-2.5 bg-primary text-primary-foreground hover:bg-primary/90 rounded-xl text-xs font-black transition shadow-sm"
                >
                  {showMetaForm ? "Cancel" : "Connect Meta Account"}
                </button>
              )}
            </div>
          )}
        </div>

        {/* Live Status Badges */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div className="p-4 bg-muted/40 rounded-2xl flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Facebook size={20} className="text-blue-600" />
              <div>
                <span className="font-bold text-sm block">Facebook Page</span>
                <span className="text-xs text-muted-foreground">
                  {social?.facebook?.page_name || "Not connected"}
                </span>
              </div>
            </div>
            <span
              className={`text-[10px] font-black uppercase px-2.5 py-1 rounded-lg ${
                social?.facebook?.connected ? "bg-green-100 text-green-700" : "bg-muted text-muted-foreground"
              }`}
            >
              {social?.facebook?.connected ? "Connected" : "Not connected"}
            </span>
          </div>

          <div className="p-4 bg-muted/40 rounded-2xl flex items-center justify-between">
            <div className="flex items-center gap-3">
              <Instagram size={20} className="text-pink-600" />
              <div>
                <span className="font-bold text-sm block">Instagram Reels</span>
                <span className="text-xs text-muted-foreground">
                  {social?.instagram?.username ? `@${social.instagram.username}` : "Not connected"}
                </span>
              </div>
            </div>
            <span
              className={`text-[10px] font-black uppercase px-2.5 py-1 rounded-lg ${
                social?.instagram?.connected ? "bg-green-100 text-green-700" : "bg-muted text-muted-foreground"
              }`}
            >
              {social?.instagram?.connected ? "Connected" : "Not connected"}
            </span>
          </div>
        </div>

        {/* Connect Form Drawer / Panel */}
        {showMetaForm && (
          <form onSubmit={connectMeta} className="p-6 bg-muted/20 border border-border/50 rounded-2xl space-y-4">
            <h4 className="font-black text-sm uppercase tracking-wide">Connect Meta Page (Facebook & Instagram)</h4>
            <p className="text-xs text-muted-foreground">
              Enter your Facebook Page ID and Page Access Token from Facebook Business Suite / Meta Graph API Explorer:
            </p>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="text-xs font-bold block mb-1">Page ID</label>
                <input
                  type="text"
                  placeholder="e.g. 104829104928"
                  value={metaForm.page_id}
                  onChange={(e) => setMetaForm({ ...metaForm, page_id: e.target.value })}
                  className="w-full px-4 py-2.5 rounded-xl bg-white border border-border text-sm font-medium"
                />
              </div>
              <div>
                <label className="text-xs font-bold block mb-1">Page Access Token</label>
                <input
                  type="password"
                  placeholder="EAA..."
                  value={metaForm.page_token}
                  onChange={(e) => setMetaForm({ ...metaForm, page_token: e.target.value })}
                  className="w-full px-4 py-2.5 rounded-xl bg-white border border-border text-sm font-medium"
                />
              </div>
            </div>
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 pt-2">
              <span className="text-[11px] text-muted-foreground">
                Tip: Linked Instagram accounts will automatically sync Reels with zero extra setup.
              </span>
              <button
                type="submit"
                disabled={isConnectingMeta || (!metaForm.page_id && !metaForm.user_token)}
                className="px-6 py-2.5 bg-primary text-primary-foreground font-black text-xs rounded-xl hover:bg-primary/90 disabled:opacity-50"
              >
                {isConnectingMeta ? "Verifying..." : "Save & Verify"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}

function SettingsTab() {
  const [config, setConfig] = useState<any>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    api("/api/admin/config")
      .then(setConfig)
      .catch((e) => toast.error(e.message));
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await api("/api/admin/config", { method: "POST", json: config });
      toast.success("Settings saved");
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setSaving(false);
    }
  };

  if (!config)
    return <div className="p-10 animate-pulse font-black text-primary">Loading settings...</div>;

  const fields: { key: string; label: string; type?: string; placeholder: string }[] = [
    { key: "DOMAIN", label: "Primary Domain", placeholder: "totomimi.com" },
    {
      key: "SERVER_IP",
      label: "Lightsail static IP (for the DNS check)",
      placeholder: "13.200.x.x",
    },
    {
      key: "TELEGRAM_BOT_TOKEN",
      label: "Telegram Bot Token (alerts + reset codes)",
      type: "password",
      placeholder: "123456:ABC...",
    },
    { key: "TELEGRAM_CHAT_ID", label: "Telegram Chat ID", placeholder: "your chat id" },
    {
      key: "ALERT_WEBHOOK_URL",
      label: "Alert Webhook URL (optional)",
      placeholder: "https://hooks.slack.com/...",
    },
    {
      key: "ALERT_EMAIL_TO",
      label: "Alert Email (needs SMTP on the server)",
      type: "email",
      placeholder: "admin@example.com",
    },
  ];

  return (
    <div className="space-y-12">
      <div className="max-w-2xl">
        <div className="flex justify-between items-center mb-8">
          <h2 className="text-4xl font-black">Admin Settings</h2>
          <button
            onClick={handleSave}
            disabled={saving}
            className="bg-primary text-white px-8 py-4 rounded-[1.5rem] font-black shadow-xl shadow-primary/20 disabled:opacity-50"
          >
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </div>
        <div className="space-y-6 bg-white p-10 rounded-[2.5rem] border border-border shadow-sm">
          {fields.map((f) => (
            <div key={f.key} className="space-y-2">
              <label className="text-xs font-black uppercase text-muted-foreground ml-1">
                {f.label}
              </label>
              <input
                type={f.type || "text"}
                value={config[f.key] || ""}
                placeholder={f.placeholder}
                onChange={(e) => setConfig({ ...config, [f.key]: e.target.value })}
                className="w-full px-6 py-4 rounded-2xl bg-muted border-none font-bold"
              />
            </div>
          ))}
          <p className="text-[11px] font-bold text-muted-foreground">
            Values in toto.env on the server take priority over these.
          </p>
        </div>
      </div>
      <AdminSettingsTab />
    </div>
  );
}

function AuditLogTab() {
  const [filters, setFilters] = useState({ user: "", since: "7d" });
  const { data: logs = [], isLoading } = useQuery({
    queryKey: ["audit", filters],
    queryFn: () =>
      api<any[]>(`/api/audit?since=${filters.since}&user=${encodeURIComponent(filters.user)}`),
  });

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-black">Audit Log</h2>
        <button
          onClick={() => window.open("/api/audit/export", "_blank")}
          className="flex items-center gap-2 bg-primary text-white px-6 py-3 rounded-2xl font-black shadow-lg shadow-primary/20"
        >
          Export CSV
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 bg-white p-6 rounded-3xl border border-border shadow-sm">
        <div className="space-y-1">
          <label className="text-[10px] font-black uppercase text-muted-foreground ml-1">
            User
          </label>
          <input
            type="text"
            placeholder="Filter by email..."
            value={filters.user}
            onChange={(e) => setFilters({ ...filters, user: e.target.value })}
            className="w-full px-4 py-2 rounded-xl bg-muted border-none text-sm font-bold"
          />
        </div>
        <div className="space-y-1">
          <label className="text-[10px] font-black uppercase text-muted-foreground ml-1">
            Time Range
          </label>
          <select
            value={filters.since}
            onChange={(e) => setFilters({ ...filters, since: e.target.value })}
            className="w-full px-4 py-2 rounded-xl bg-muted border-none text-sm font-bold"
          >
            <option value="24h">Last 24 Hours</option>
            <option value="7d">Last 7 Days</option>
            <option value="all">All Time</option>
          </select>
        </div>
      </div>

      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              {["Time", "User", "Action", "Details"].map((h) => (
                <th
                  key={h}
                  className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {logs.map((log: any) => (
              <tr key={log.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 text-xs text-muted-foreground">
                  {new Date(log.ts).toLocaleString()}
                </td>
                <td className="px-6 py-4 text-xs font-bold">{log.user_email}</td>
                <td className="px-6 py-4 font-bold">{String(log.action).replace(/_/g, " ")}</td>
                <td className="px-6 py-4 text-sm font-medium">{log.details || "-"}</td>
              </tr>
            ))}
            {!isLoading && logs.length === 0 && (
              <tr>
                <td colSpan={4} className="px-6 py-10 text-center font-bold text-muted-foreground">
                  No entries for this filter.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function HealthTab() {
  const [running, setRunning] = useState(false);
  const [smokeResult, setSmokeResult] = useState<any>(null);

  const runSmokeTest = async () => {
    setRunning(true);
    try {
      setSmokeResult(await api("/api/admin/smoke-test", { method: "POST" }));
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setRunning(false);
    }
  };

  return (
    <div className="space-y-12">
      <div className="flex justify-between items-center">
        <h2 className="text-4xl font-black">System Health</h2>
        <button
          onClick={runSmokeTest}
          disabled={running}
          className="flex items-center gap-2 bg-primary text-white px-8 py-4 rounded-2xl font-black shadow-xl shadow-primary/20 disabled:opacity-50"
        >
          {running ? <RefreshCw className="animate-spin" /> : <Play size={20} />}
          Run Smoke Test
        </button>
      </div>

      {smokeResult && (
        <div
          className={`p-8 rounded-[2rem] border ${smokeResult.ok ? "bg-green-50 border-green-200" : "bg-red-50 border-red-200"}`}
        >
          <h3
            className={`text-xl font-black mb-4 ${smokeResult.ok ? "text-green-700" : "text-red-700"}`}
          >
            {smokeResult.ok ? "Everything checks out" : "Some checks failed"}
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {Object.entries(smokeResult.services || {}).map(([name, s]: [string, any]) => (
              <div
                key={name}
                className="flex items-center justify-between p-4 bg-white/60 rounded-xl gap-3"
              >
                <span className="font-bold">{name}</span>
                <span className="text-[10px] font-bold text-muted-foreground truncate">
                  {s.detail}
                </span>
                <span
                  className={`px-3 py-1 rounded-lg text-[10px] font-black uppercase ${s.ok ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"}`}
                >
                  {s.ok ? "OK" : "FAIL"}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      <HealthCheckTab />
    </div>
  );
}

function SessionsTab() {
  const {
    data: sessions = [],
    isLoading,
    refetch,
  } = useQuery({
    queryKey: ["sessions"],
    queryFn: () => api<any[]>("/api/auth/sessions"),
  });

  const handleRevoke = async (sessionId: number) => {
    try {
      await api("/api/auth/sessions/revoke", { method: "POST", json: { session_id: sessionId } });
      refetch();
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">Active Sessions</h2>
      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              {["User", "IP Address", "Last Activity", "2FA", "Status", ""].map((h) => (
                <th
                  key={h}
                  className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground"
                >
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {sessions.map((s: any) => (
              <tr key={s.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 text-xs font-bold">{s.email}</td>
                <td className="px-6 py-4 font-mono text-xs">{s.ip}</td>
                <td className="px-6 py-4 text-xs font-bold text-muted-foreground">
                  {new Date(s.last_seen_at).toLocaleString()}
                </td>
                <td className="px-6 py-4">
                  <span
                    className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${s.mfa_verified ? "bg-green-100 text-green-700" : "bg-muted text-muted-foreground"}`}
                  >
                    {s.mfa_verified ? "Verified" : "No"}
                  </span>
                </td>
                <td className="px-6 py-4">
                  <span
                    className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${s.revoked_at ? "bg-red-100 text-red-700" : "bg-green-100 text-green-700"}`}
                  >
                    {s.revoked_at ? "Ended" : "Active"}
                  </span>
                </td>
                <td className="px-6 py-4 text-right">
                  {!s.revoked_at ? (
                    <button
                      onClick={() => handleRevoke(s.id)}
                      className="text-xs font-black text-destructive hover:underline"
                    >
                      Revoke
                    </button>
                  ) : (
                    <span className="text-[9px] text-muted-foreground font-bold uppercase">
                      by {s.revoked_by_email || "expiry"}
                    </span>
                  )}
                </td>
              </tr>
            ))}
            {!isLoading && sessions.length === 0 && (
              <tr>
                <td colSpan={6} className="px-6 py-10 text-center font-bold text-muted-foreground">
                  No sessions found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function MFASetupTab({ user }: { user: User }) {
  const [enrollData, setEnrollData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [code, setCode] = useState("");
  const [success, setSuccess] = useState(false);
  const [pw, setPw] = useState({ current_password: "", new_password: "" });

  const startEnrollment = async () => {
    setLoading(true);
    try {
      setEnrollData(await api("/api/auth/mfa/setup"));
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  const verifyAndEnable = async () => {
    setLoading(true);
    try {
      await api("/api/auth/mfa/enroll", { method: "POST", json: { code } });
      setSuccess(true);
    } catch (e: any) {
      toast.error(e.message);
    } finally {
      setLoading(false);
    }
  };

  const changePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api("/api/auth/password", { method: "POST", json: pw });
      toast.success("Password changed. Other devices were signed out.");
      setPw({ current_password: "", new_password: "" });
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  return (
    <div className="max-w-2xl space-y-8">
      <h2 className="text-3xl font-black">Security & 2FA</h2>

      {user.totp_enabled && !success && (
        <div className="p-6 bg-green-50 border border-green-200 rounded-[2rem] font-bold text-green-700 flex items-center gap-3">
          <CheckCircle2 /> Two-step verification is on for {user.email}.
        </div>
      )}

      {!user.totp_enabled && !enrollData && !success && (
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm text-center">
          <ShieldCheck size={48} className="mx-auto text-primary mb-4" />
          <h3 className="text-xl font-black mb-2">Two-step verification</h3>
          <p className="text-sm text-muted-foreground mb-8">
            Strongly recommended for an admin account on a public server. You need Google
            Authenticator or Authy on your phone.
          </p>
          <button
            onClick={startEnrollment}
            disabled={loading}
            className="bg-primary text-white px-8 py-4 rounded-2xl font-black shadow-xl shadow-primary/20 disabled:opacity-50"
          >
            {loading ? "Starting..." : "Turn on 2FA"}
          </button>
        </div>
      )}

      {enrollData && !success && (
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-6">
          <div className="text-center">
            <h3 className="text-xl font-black mb-2">Scan with your authenticator app</h3>
          </div>
          <div className="flex flex-col items-center gap-6 p-6 bg-muted rounded-[2rem]">
            <img
              src={enrollData.qr_code}
              alt="2FA QR code"
              className="w-48 h-48 rounded-xl bg-white p-2"
            />
            <div className="w-full">
              <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
                Or type this key
              </p>
              <code className="bg-white px-3 py-2 rounded-lg border border-border text-xs font-mono break-all block">
                {enrollData.secret}
              </code>
            </div>
          </div>
          <input
            type="text"
            maxLength={6}
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="000000"
            className="w-full px-6 py-4 rounded-2xl bg-muted border-none text-xl font-black text-center tracking-widest"
          />
          <button
            onClick={verifyAndEnable}
            disabled={loading || code.length < 6}
            className="w-full bg-primary text-white py-4 rounded-2xl font-black disabled:opacity-50"
          >
            {loading ? "Verifying..." : "Verify & turn on"}
          </button>
        </div>
      )}

      {success && (
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm text-center">
          <h3 className="text-xl font-black mb-4">2FA is on</h3>
          {enrollData?.backup_codes && (
            <div className="p-6 bg-orange-50 rounded-2xl border border-orange-200 text-left">
              <h4 className="text-sm font-black text-orange-700 mb-2 uppercase">
                Backup codes. Save them now, they are shown once.
              </h4>
              <div className="grid grid-cols-2 gap-2">
                {enrollData.backup_codes.map((c: string) => (
                  <code
                    key={c}
                    className="bg-white px-2 py-1 rounded border border-orange-100 text-xs font-mono text-center"
                  >
                    {c}
                  </code>
                ))}
              </div>
            </div>
          )}
        </div>
      )}

      <form
        onSubmit={changePassword}
        className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-4"
      >
        <h3 className="text-xl font-black">Change password</h3>
        <input
          type="password"
          required
          placeholder="Current password"
          value={pw.current_password}
          autoComplete="current-password"
          onChange={(e) => setPw({ ...pw, current_password: e.target.value })}
          className="w-full px-6 py-4 rounded-2xl bg-muted border-none font-bold"
        />
        <input
          type="password"
          required
          minLength={12}
          placeholder="New password (12+ characters)"
          value={pw.new_password}
          autoComplete="new-password"
          onChange={(e) => setPw({ ...pw, new_password: e.target.value })}
          className="w-full px-6 py-4 rounded-2xl bg-muted border-none font-bold"
        />
        <button className="bg-primary text-white px-8 py-3 rounded-2xl font-black">
          Change password
        </button>
      </form>

      {user.role === "admin" && <MfaResetCard />}
    </div>
  );
}

function MfaResetCard() {
  const [email, setEmail] = useState("");
  const reset = async () => {
    if (!email || !confirm(`Turn off 2FA for ${email} and sign them out everywhere?`)) return;
    try {
      await api("/api/admin/mfa-reset", { method: "POST", json: { email } });
      toast.success("2FA reset");
      setEmail("");
    } catch (e: any) {
      toast.error(e.message);
    }
  };
  return (
    <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-4">
      <h3 className="text-xl font-black">Emergency 2FA reset (lost phone)</h3>
      <input
        type="email"
        value={email}
        onChange={(e) => setEmail(e.target.value)}
        placeholder="User email..."
        className="w-full px-6 py-4 rounded-2xl bg-muted border-none font-bold"
      />
      <button
        onClick={reset}
        className="w-full border-2 border-destructive text-destructive py-4 rounded-2xl font-black hover:bg-destructive hover:text-white transition-all"
      >
        Reset user 2FA
      </button>
    </div>
  );
}

function MLARolloutTab({ isAdmin }: { isAdmin: boolean }) {
  const qc = useQueryClient();
  const { data: published = [] } = useQuery({
    queryKey: ["videos", "published"],
    queryFn: () => api<any[]>("/api/videos?stage=published"),
  });
  const [form, setForm] = useState({ video_id: "", retention_30s: "" });

  const save = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      await api("/api/rollout/retention", {
        method: "POST",
        json: { video_id: Number(form.video_id), retention_30s: Number(form.retention_30s) },
      });
      toast.success("Retention saved");
      setForm({ video_id: "", retention_30s: "" });
      qc.invalidateQueries({ queryKey: ["rollout-status"] });
    } catch (err: any) {
      toast.error(err.message);
    }
  };

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">Rollout & Retention</h2>
      <Stage0Status />

      {isAdmin && (
        <form
          onSubmit={save}
          className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-4"
        >
          <h3 className="text-xl font-black">Enter retention from YouTube Studio</h3>
          <p className="text-xs font-bold text-muted-foreground">
            Studio → Content → the video → Analytics → Engagement → "Audience retention" at 0:30.
            The YouTube API does not give this number, so it is entered by hand.
          </p>
          <div className="flex flex-wrap gap-3 items-end">
            <select
              required
              value={form.video_id}
              onChange={(e) => setForm({ ...form, video_id: e.target.value })}
              className="px-4 py-3 rounded-xl bg-muted border-none font-bold text-sm min-w-[220px]"
            >
              <option value="">Published video...</option>
              {published.map((v: any) => (
                <option key={v.id} value={v.id}>
                  {v.title || v.topic} ({v.lang})
                </option>
              ))}
            </select>
            <input
              required
              type="number"
              step="0.1"
              min="0.1"
              max="100"
              placeholder="% at 30s"
              value={form.retention_30s}
              onChange={(e) => setForm({ ...form, retention_30s: e.target.value })}
              className="px-4 py-3 rounded-xl bg-muted border-none font-bold text-sm w-32"
            />
            <button className="bg-primary text-white px-6 py-3 rounded-xl font-black text-sm">
              Save
            </button>
          </div>
          {published.length === 0 && (
            <p className="text-xs font-bold text-orange-600">
              No published videos yet. Publish Magic Box first.
            </p>
          )}
        </form>
      )}

      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
        <h3 className="text-xl font-black mb-6">Stages (README section 6)</h3>
        <div className="space-y-4 text-sm font-bold">
          {[
            ["0", "Render Magic Box, measure retention", "Did 35% move?"],
            ["1", "8-10 more Telugu videos", "Does the format compound?"],
            [
              "2",
              "Multi-language audio tracks on the same channel",
              "Is non-primary watch time material?",
            ],
            ["3", "Instagram, parents-first content", "Only after stage 2 works"],
            ["4", "Separate channels", "Only if stage 2 data demands it"],
          ].map(([n, work, gate]) => (
            <div key={n} className="flex gap-4 items-start">
              <div className="w-8 h-8 rounded-full bg-primary/10 text-primary flex items-center justify-center font-black flex-shrink-0">
                {n}
              </div>
              <div>
                <p>{work}</p>
                <p className="text-xs text-muted-foreground">Gate: {gate}</p>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function MetricsPanel() {
  const { data: metrics, isLoading } = useQuery({
    queryKey: ["system-metrics"],
    queryFn: async () => {
      return api("/api/system/metrics");
    },
    refetchInterval: 60000, // Poll every 1m
  });

  if (isLoading || !metrics) {
    return (
      <div className="animate-pulse bg-white p-8 rounded-[2rem] border border-border/50 shadow-sm h-64"></div>
    );
  }

  const formatUptime = (seconds: number) => {
    const days = Math.floor(seconds / (24 * 3600));
    const hours = Math.floor((seconds % (24 * 3600)) / 3600);
    const mins = Math.floor((seconds % 3600) / 60);
    if (days > 0) return `${days}d ${hours}h ${mins}m`;
    if (hours > 0) return `${hours}h ${mins}m`;
    return `${mins}m`;
  };

  return (
    <div className="bg-white p-8 rounded-[2rem] border border-border/50 shadow-sm">
      <div className="flex items-center justify-between mb-8">
        <div>
          <h3 className="text-xl font-black">System Performance Metrics</h3>
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-widest mt-1">
            Real-time infrastructure data
          </p>
        </div>
        <TrendingUp size={20} className="text-primary" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        {/* Core Metrics */}
        <div className="space-y-6">
          <div className="p-5 bg-primary/5 rounded-2xl border border-primary/10">
            <div className="flex items-center gap-3 mb-2">
              <Clock size={16} className="text-primary" />
              <span className="text-xs font-black uppercase tracking-tight text-primary">
                System Uptime
              </span>
            </div>
            <h4 className="text-3xl font-black text-foreground">{formatUptime(metrics.uptime)}</h4>
            <p className="text-[10px] font-bold text-muted-foreground mt-1 uppercase">
              Since last FastAPI restart
            </p>
          </div>

          <div className="p-5 bg-green-50 rounded-2xl border border-green-100">
            <div className="flex items-center gap-3 mb-2">
              <RefreshCw size={16} className="text-green-600" />
              <span className="text-xs font-black uppercase tracking-tight text-green-700">
                Last Deployment
              </span>
            </div>
            <h4 className="text-2xl font-black text-foreground truncate">
              {metrics.last_deploy !== "Never"
                ? new Date(metrics.last_deploy).toLocaleString()
                : "Never"}
            </h4>
            <p className="text-[10px] font-bold text-muted-foreground mt-1 uppercase">
              Version: {metrics.current_rev}
            </p>
          </div>
        </div>

        {/* Latency Metrics */}
        <div className="p-6 bg-muted/20 rounded-[1.5rem] border border-border/50">
          <div className="flex items-center justify-between mb-6">
            <div className="flex items-center gap-3">
              <Activity size={18} className="text-orange-500" />
              <span className="text-sm font-black uppercase tracking-tight">API Latency</span>
            </div>
            <div className="text-right">
              <span className="text-xs font-bold text-muted-foreground uppercase">AVG</span>
              <div className="text-lg font-black">{metrics.latency_stats.avg}ms</div>
            </div>
          </div>

          <div className="h-24 flex items-end gap-1 mb-4 px-1">
            {metrics.latency_stats.recent.map((lat: number, i: number) => {
              const height = Math.min(100, (lat / (metrics.latency_stats.max || 1)) * 100);
              return (
                <div
                  key={i}
                  className="flex-1 bg-primary rounded-t-sm"
                  style={{ height: `${height}%`, opacity: 0.3 + (i / 10) * 0.7 }}
                  title={`${lat}ms`}
                />
              );
            })}
          </div>
          <div className="flex justify-between items-center text-[10px] font-black uppercase text-muted-foreground">
            <span>Recent Samples</span>
            <span>Max: {metrics.latency_stats.max}ms</span>
          </div>
        </div>

        {/* Deploy History */}
        <div className="p-6 bg-muted/20 rounded-[1.5rem] border border-border/50">
          <div className="flex items-center gap-3 mb-6">
            <History size={18} className="text-blue-500" />
            <span className="text-sm font-black uppercase tracking-tight">Deploy History</span>
          </div>

          <div className="space-y-4">
            {metrics.deploy_history.length > 0 ? (
              metrics.deploy_history.map((d: any, i: number) => (
                <div key={i} className="flex items-center justify-between gap-4">
                  <div className="flex items-center gap-3 min-w-0">
                    <div
                      className={`w-2 h-2 rounded-full shrink-0 ${d.status === "success" ? "bg-green-500" : "bg-red-500"}`}
                    />
                    <div className="min-w-0">
                      <p className="text-[11px] font-black truncate">
                        {new Date(d.ts).toLocaleString()}
                      </p>
                      <p className="text-[9px] font-bold text-muted-foreground uppercase truncate">
                        SHA: {d.rev?.slice(0, 7) || "N/A"}
                      </p>
                    </div>
                  </div>
                  <span
                    className={`text-[9px] font-black px-1.5 py-0.5 rounded uppercase ${
                      d.status === "success"
                        ? "bg-green-100 text-green-700"
                        : "bg-red-100 text-red-700"
                    }`}
                  >
                    {d.status}
                  </span>
                </div>
              ))
            ) : (
              <p className="text-xs font-bold text-muted-foreground italic">
                No deployment history recorded yet.
              </p>
            )}
          </div>
        </div>
      </div>
    </div>
  );
}

function HealthQuickWidget() {
  const { data: logs, isError } = useQuery({
    queryKey: ["health-logs-quick"],
    queryFn: () => api<any[]>("/api/health/status"),
    refetchInterval: 30000,
  });
  const { data: dnsStatus, isLoading: isDnsLoading } = useQuery({
    queryKey: ["dns-health-quick"],
    queryFn: () => getDnsStatus({ data: { domain: "totomimi.com" } }),
    refetchInterval: 180000,
  });
  const latest = (service: string) =>
    Array.isArray(logs) ? logs.find((l: any) => l.service === service) : undefined;
  const repo = latest("repo");
  const web = latest("website");

  const services = [
    {
      id: "api",
      label: "Server API",
      icon: Server,
      status: isError ? "fail" : logs ? "ok" : "unknown",
      detail: isError ? "Unreachable" : "Responding",
    },
    {
      id: "web",
      label: "Website",
      icon: Activity,
      status: web ? web.status : "unknown",
      detail: web?.error || (web ? "Responding" : "No check yet"),
    },
    {
      id: "repo",
      label: "Repo Sync",
      icon: RefreshCw,
      status: repo ? repo.status : "unknown",
      detail: repo ? (repo.status === "ok" ? "Up to date" : "Behind origin/main") : "No check yet",
    },
    {
      id: "dns",
      label: "DNS",
      icon: Cloud,
      status: isDnsLoading
        ? "unknown"
        : dnsStatus?.dns.status === "Success" && dnsStatus.dns.records?.length
          ? "ok"
          : "fail",
      detail: isDnsLoading
        ? "Resolving..."
        : dnsStatus?.dns.records?.[0]?.data || "No A record",
    },
    {
      id: "ssl",
      label: "HTTPS",
      icon: Shield,
      status: isDnsLoading
        ? "unknown"
        : dnsStatus?.ssl.valid
          ? "ok"
          : "fail",
      detail: isDnsLoading
        ? "Checking..."
        : dnsStatus?.ssl.valid
          ? "Valid"
          : dnsStatus?.ssl.error || "Invalid",
    },
  ];

  return (
    <div className="bg-white p-8 rounded-[2rem] border border-border/50 shadow-sm">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-xl font-black">Live Health</h3>
        <Activity size={20} className="text-primary" />
      </div>
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
        {services.map((s) => {
          const Icon = s.icon;
          const tone =
            s.status === "ok"
              ? "text-green-500"
              : s.status === "unknown"
                ? "text-muted-foreground"
                : "text-red-500";
          return (
            <div key={s.id} className="p-4 bg-muted/30 rounded-2xl border border-border/50">
              <div className="flex items-center gap-3 mb-2">
                <div className={`p-2 rounded-lg bg-white ${tone}`}>
                  <Icon size={16} />
                </div>
                <span className="text-xs font-black uppercase tracking-tight">{s.label}</span>
              </div>
              <div className="flex items-center justify-between gap-2">
                <span
                  className={`text-[9px] font-black px-2 py-0.5 rounded-md uppercase ${s.status === "ok" ? "bg-green-100 text-green-700" : s.status === "unknown" ? "bg-muted text-muted-foreground" : "bg-red-100 text-red-700"}`}
                >
                  {s.status}
                </span>
                <span
                  className="text-[9px] font-bold text-muted-foreground truncate"
                  title={s.detail}
                >
                  {s.detail}
                </span>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function HealthTimeline({ logs }: { logs: any[] }) {
  const queryClient = useQueryClient();
  const [busyId, setBusyId] = useState<number | null>(null);

  const refresh = () => {
    queryClient.invalidateQueries({ queryKey: ["health-logs"] });
    queryClient.invalidateQueries({ queryKey: ["health-logs-quick"] });
    queryClient.invalidateQueries({ queryKey: ["health-alerts"] });
  };

  const ackOne = async (id: number) => {
    setBusyId(id);
    try {
      await api(`/api/health/checks/${id}/ack`, { method: "POST" });
      refresh();
    } finally {
      setBusyId(null);
    }
  };

  const ackAll = async () => {
    setBusyId(-1);
    try {
      await api("/api/health/ack-all", { method: "POST" });
      refresh();
    } finally {
      setBusyId(null);
    }
  };

  if (!logs || logs.length === 0) return null;

  const displayLogs = logs.slice(0, 20);
  const openFailures = logs.filter((l: any) => l.status !== "ok" && !l.acked_at).length;

  return (
    <div className="bg-white p-8 rounded-[2rem] border border-border/50 shadow-sm">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-xl font-black flex items-center gap-2">
          <Clock size={20} className="text-primary" />
          Health History Timeline
        </h3>
        {openFailures > 0 && (
          <div className="flex gap-2">
            <button
              onClick={() => window.open("/api/health/export", "_blank")}
              className="px-4 py-2 rounded-xl bg-muted text-foreground text-[10px] font-black uppercase tracking-widest hover:bg-muted/80 transition-all"
            >
              Export CSV
            </button>
            <button
              onClick={ackAll}
              disabled={busyId === -1}
              className="px-4 py-2 rounded-xl bg-primary text-white text-[10px] font-black uppercase tracking-widest disabled:opacity-50"
            >
              {busyId === -1 ? "Acknowledging…" : `Acknowledge all (${openFailures})`}
            </button>
          </div>
        )}
      </div>

      <div className="relative space-y-6 before:absolute before:inset-0 before:ml-5 before:-translate-x-px before:h-full before:w-0.5 before:bg-gradient-to-b before:from-muted before:via-muted before:to-transparent">
        {displayLogs.map((log, i) => {
          const isOk = log.status === "ok";
          const isEscalated = !!log.escalated_at;
          const acked = Boolean(log.acked_at);
          return (
            <div
              key={log.id || i}
              className="relative flex items-center justify-between gap-4 group"
            >
              <div className="flex items-center gap-4">
                <div
                  className={`relative w-10 h-10 flex items-center justify-center rounded-2xl border-4 border-white shadow-sm shrink-0 transition-transform group-hover:scale-110 ${
                    isOk ? "bg-green-500" : acked ? "bg-orange-400" : "bg-red-500"
                  }`}
                >
                  {isOk ? (
                    <CheckCircle2 size={16} className="text-white" />
                  ) : (
                    <AlertCircle size={16} className="text-white" />
                  )}
                </div>
                <div>
                  <div className="flex items-center gap-2">
                    <span className="text-xs font-black uppercase tracking-tight">
                      {log.service}
                    </span>
                    <span
                      className={`text-[9px] font-black px-1.5 py-0.5 rounded uppercase ${
                        isOk ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
                      }`}
                    >
                      {log.status}
                    </span>
                    {!isOk && acked && (
                      <span className="text-[9px] font-black px-1.5 py-0.5 rounded uppercase bg-orange-100 text-orange-700">
                        Acknowledged
                      </span>
                    )}
                  </div>
                  <p className="text-[10px] font-bold text-muted-foreground mt-0.5">
                    {log.error ||
                      (isOk ? `Response time: ${log.latency_ms}ms` : "Service unavailable")}
                  </p>
                  {!isOk && acked && (
                    <p className="text-[10px] font-bold text-orange-600 mt-0.5">
                      Acked by {log.acked_by || "unknown"} ·{" "}
                      {new Date(log.acked_at).toLocaleString()}
                    </p>
                  )}
                </div>
              </div>
              <div className="flex items-center gap-3">
                {!isOk && !acked && (
                  <button
                    onClick={() => ackOne(log.id)}
                    disabled={busyId === log.id}
                    className="px-3 py-1.5 rounded-lg border border-border text-[9px] font-black uppercase tracking-widest hover:bg-muted disabled:opacity-50"
                  >
                    {busyId === log.id ? "…" : "Acknowledge"}
                  </button>
                )}
                <div className="text-right">
                  <p className="text-[10px] font-black text-muted-foreground uppercase tracking-widest">
                    {new Date(log.ts).toLocaleTimeString([], {
                      hour: "2-digit",
                      minute: "2-digit",
                      second: "2-digit",
                    })}
                  </p>
                  <p className="text-[8px] font-bold text-muted-foreground/50">
                    {new Date(log.ts).toLocaleDateString()}
                  </p>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function HealthCheckTab() {
  const { data: logs, isError } = useQuery({
    queryKey: ["health-logs"],
    queryFn: () => api<any[]>("/api/health/status"),
    refetchInterval: 5000,
  });
  const { data: metrics } = useQuery({
    queryKey: ["system-metrics"],
    queryFn: () => api<any>("/api/system/metrics"),
  });

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-black">System Health</h2>
        <div className="flex items-center gap-2 px-4 py-2 bg-green-100 text-green-600 rounded-2xl font-black text-xs">
          <Activity size={16} />
          Live Monitoring Active
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white p-6 rounded-3xl border border-border shadow-sm">
          <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">API Status</p>
          <div className="flex items-center gap-2">
            <div className={`w-2 h-2 rounded-full ${isError ? "bg-red-500" : "bg-green-500"}`} />
            <span className="text-lg font-black">{isError ? "Unreachable" : "Operational"}</span>
          </div>
        </div>
        <div className="bg-white p-6 rounded-3xl border border-border shadow-sm">
          <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
            Open failures
          </p>
          <span className="text-lg font-black">
            {(logs || []).filter((l: any) => l.status !== "ok" && !l.acked_at).length}
          </span>
        </div>
        <div className="bg-white p-6 rounded-3xl border border-border shadow-sm">
          <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
            Avg API latency
          </p>
          <span className="text-lg font-black">
            {metrics ? `${metrics.latency_stats.avg}ms` : "—"}
          </span>
        </div>
      </div>

      <HealthTimeline logs={logs || []} />

      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Time
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Service
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Status
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Latency
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {logs?.map((log: any) => (
              <tr key={log.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 text-xs font-medium text-muted-foreground">
                  {new Date(log.ts).toLocaleString()}
                </td>
                <td className="px-6 py-4 font-bold uppercase text-[10px]">{log.service}</td>
                <td className="px-6 py-4">
                  <span
                    className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${
                      log.status === "ok"
                        ? "bg-green-100 text-green-700"
                        : "bg-red-100 text-red-700"
                    }`}
                  >
                    {log.status}
                  </span>
                </td>
                <td className="px-6 py-4 text-xs font-mono">{log.latency_ms}ms</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

function AlertsTab() {
  const [filter, setFilter] = useState({ service: "", status: "fail" });
  const queryClient = useQueryClient();

  const { data: logs, isLoading } = useQuery({
    queryKey: ["health-alerts", filter],
    queryFn: () => {
      const params = new URLSearchParams();
      if (filter.service) params.append("service", filter.service);
      if (filter.status !== "all") params.append("status", filter.status);
      return api<any[]>(`/api/health/status?${params.toString()}`);
    },
    refetchInterval: 5000,
  });

  const handleAck = async (id: number) => {
    try {
      await api(`/api/health/checks/${id}/ack`, { method: "POST" });
      {
        queryClient.invalidateQueries({ queryKey: ["health-alerts"] });
        queryClient.invalidateQueries({ queryKey: ["health-logs-audit"] });
      }
    } catch (e) {
      alert("Ack failed");
    }
  };

  const handleAckAll = async () => {
    if (!confirm("Acknowledge ALL current failures?")) return;
    try {
      await api("/api/health/ack-all", { method: "POST" });
      {
        queryClient.invalidateQueries({ queryKey: ["health-alerts"] });
      }
    } catch (e) {
      alert("Ack all failed");
    }
  };

  const alerts = logs || [];

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-black">Active Alerts & Health History</h2>
        <button
          onClick={handleAckAll}
          className="bg-orange-500 text-white px-6 py-3 rounded-2xl font-black text-sm shadow-lg shadow-orange-500/20 hover:scale-[1.02] transition-all"
        >
          Acknowledge All
        </button>
      </div>

      {/* Search and Filters */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 bg-white p-6 rounded-3xl border border-border shadow-sm">
        <div className="space-y-1">
          <label className="text-[10px] font-black uppercase text-muted-foreground ml-1">
            Service Search
          </label>
          <input
            type="text"
            placeholder="e.g. nginx, db..."
            value={filter.service}
            onChange={(e) => setFilter({ ...filter, service: e.target.value })}
            className="w-full px-4 py-2 rounded-xl bg-muted border-none text-sm font-bold"
          />
        </div>
        <div className="space-y-1">
          <label className="text-[10px] font-black uppercase text-muted-foreground ml-1">
            Status Filter
          </label>
          <select
            value={filter.status}
            onChange={(e) => setFilter({ ...filter, status: e.target.value })}
            className="w-full px-4 py-2 rounded-xl bg-muted border-none text-sm font-bold"
          >
            <option value="fail">Failures Only</option>
            <option value="ok">Successes Only</option>
            <option value="all">All Logs</option>
          </select>
        </div>
        <div className="flex items-end">
          <button
            onClick={() => setFilter({ service: "", status: "fail" })}
            className="w-full py-2 text-sm font-bold text-muted-foreground hover:text-primary transition-colors"
          >
            Reset Filters
          </button>
        </div>
      </div>

      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Time
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Service
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Status
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Details
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Action
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {alerts.map((alert: any) => (
              <tr
                key={alert.id}
                className={`hover:bg-muted/30 transition-colors ${alert.status !== "ok" && !alert.acked_at ? "bg-red-50/30" : ""}`}
              >
                <td className="px-6 py-4 text-xs font-medium text-muted-foreground">
                  {new Date(alert.ts).toLocaleString()}
                </td>
                <td className="px-6 py-4 font-bold uppercase text-[10px]">{alert.service}</td>
                <td className="px-6 py-4">
                  <span
                    className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${
                      alert.status === "ok"
                        ? "bg-green-100 text-green-700"
                        : "bg-red-100 text-red-700"
                    }`}
                  >
                    {alert.status}
                  </span>
                </td>
                <td className="px-6 py-4 text-xs font-medium">
                  {alert.error ? (
                    <span className="text-red-600 font-bold">{alert.error}</span>
                  ) : (
                    <span className="text-muted-foreground">{alert.latency_ms}ms</span>
                  )}
                </td>
                <td className="px-6 py-4">
                  {alert.status !== "ok" &&
                    (alert.acked_at ? (
                      <div className="flex flex-col">
                        <span className="text-[9px] font-black text-orange-600 uppercase">
                          Acked
                        </span>
                        <span className="text-[8px] font-bold text-muted-foreground">
                          {alert.acked_by}
                        </span>
                      </div>
                    ) : (
                      <button
                        onClick={() => handleAck(alert.id)}
                        className="text-[9px] font-black text-white bg-primary px-3 py-1 rounded-lg hover:scale-105 transition-all"
                      >
                        Acknowledge
                      </button>
                    ))}
                </td>
              </tr>
            ))}
            {!isLoading && alerts.length === 0 && (
              <tr>
                <td colSpan={5} className="px-6 py-10 text-center font-bold text-muted-foreground">
                  No records found.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}

const DNS_POLL_INTERVAL_MS = 180000; // auto-refresh every 3 minutes

function DNSStatusTab() {
  const { data: config } = useQuery({
    queryKey: ["admin-config"],
    queryFn: () => api<any>("/api/admin/config"),
  });
  const domain = config?.DOMAIN || "totomimi.com";
  const expectedIp = config?.SERVER_IP || "";
  const { data, isLoading, refetch, isRefetching } = useQuery({
    queryKey: ["dns-status", domain],
    queryFn: () => getDnsStatus({ data: { domain } }),
    refetchInterval: DNS_POLL_INTERVAL_MS,
  });

  return (
    <div className="space-y-8 pb-20">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">DNS &amp; SSL Status</h2>
          <p className="text-sm font-bold text-muted-foreground mt-1">{domain}</p>
        </div>
        <button
          onClick={() => refetch()}
          disabled={isLoading || isRefetching}
          className="flex items-center gap-2 px-6 py-2 bg-primary text-white rounded-xl font-black text-sm disabled:opacity-50"
        >
          <RefreshCw size={18} className={isRefetching ? "animate-spin" : ""} /> Refresh
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-4">
          <h3 className="text-xl font-black flex items-center gap-2">
            <Cloud size={22} /> A records
          </h3>
          {isLoading ? (
            <div className="h-10 bg-muted rounded-xl animate-pulse" />
          ) : data && data.dns.records.length > 0 ? (
            data.dns.records.map((r: any, i: number) => {
              const match = expectedIp && r.data === expectedIp;
              return (
                <div
                  key={i}
                  className="flex items-center justify-between p-4 bg-muted/30 rounded-2xl border border-border/50"
                >
                  <span className="font-mono font-bold text-lg">{r.data}</span>
                  <span
                    className={`px-3 py-1 rounded-lg text-[10px] font-black uppercase ${!expectedIp ? "bg-muted text-muted-foreground" : match ? "bg-green-100 text-green-700" : "bg-orange-100 text-orange-700"}`}
                  >
                    {!expectedIp ? "set server IP in Settings" : match ? "Correct IP" : "Wrong IP?"}
                  </span>
                </div>
              );
            })
          ) : (
            <div className="p-4 bg-red-50 rounded-2xl border border-red-100 text-xs font-bold text-red-700">
              No A record. In GoDaddy add: Type A, Name @, Value = your Lightsail static IP.
            </div>
          )}
          {expectedIp && (
            <p className="text-[10px] font-black text-blue-700 uppercase">
              Expected: {expectedIp} (Lightsail)
            </p>
          )}
        </div>

        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-4">
          <h3 className="text-xl font-black flex items-center gap-2">
            <Shield size={22} /> HTTPS certificate
          </h3>
          {data?.ssl.valid ? (
            <div className="p-6 bg-green-50 rounded-[1.5rem] border border-green-200 font-bold text-green-800">
              Valid. The site is served over HTTPS.
            </div>
          ) : (
            <div className="p-6 bg-red-50 rounded-[1.5rem] border border-red-200 space-y-2">
              <p className="font-bold text-red-800">Not valid yet</p>
              <p className="text-[10px] font-mono text-red-900 break-all">
                {data?.ssl.error || "Connection refused or certificate mismatch"}
              </p>
              <p className="text-xs font-medium text-red-700">
                Usually DNS has not propagated yet, or certbot has not run (sudo certbot --nginx).
              </p>
            </div>
          )}
          <p className="text-[10px] font-black text-muted-foreground uppercase">
            Last check: {data?.timestamp ? new Date(data.timestamp).toLocaleTimeString() : "N/A"}
          </p>
        </div>
      </div>
    </div>
  );
}

function ProductionPipelineQuickView() {
  const { data: pipeline, isLoading } = useQuery({
    queryKey: ["production-pipeline-quick"],
    queryFn: () => api<any[]>("/api/pipeline/status"),
    refetchInterval: 10000,
  });
  const active = pipeline?.filter((p: any) => p.stage !== "planned") || [];

  return (
    <div className="bg-white p-8 rounded-[2rem] border border-border/50 shadow-sm">
      <div className="flex items-center justify-between mb-6">
        <h3 className="text-xl font-black">Active Production</h3>
        <Sparkles size={20} className="text-primary" />
      </div>
      <div className="space-y-4">
        {isLoading ? (
          <div className="h-20 bg-muted animate-pulse rounded-2xl" />
        ) : active.length > 0 ? (
          active.slice(0, 4).map((item: any) => (
            <div
              key={item.id}
              className="flex items-center justify-between p-4 bg-muted/30 rounded-2xl border border-border/50"
            >
              <div className="flex-grow min-w-0">
                <p className="text-xs font-black truncate">{item.title}</p>
                <p className="text-[10px] font-bold text-muted-foreground uppercase">
                  {STAGE_LABEL[item.stage] || item.stage}
                </p>
              </div>
              {item.job && jobRunning(item.job) && (
                <div className="w-24 h-2 bg-muted rounded-full overflow-hidden ml-4 flex-shrink-0">
                  <div
                    className="h-full bg-primary"
                    style={{ width: `${item.job.progress || 2}%` }}
                  />
                </div>
              )}
            </div>
          ))
        ) : (
          <div className="flex flex-col items-center justify-center py-6 text-center opacity-40">
            <Video size={32} className="mb-2" />
            <p className="text-sm font-bold text-muted-foreground">Nothing in production</p>
          </div>
        )}
      </div>
    </div>
  );
}

function RevenueQuickWidget() {
  const { data: revenue } = useQuery({
    queryKey: ["revenue-metrics"],
    queryFn: () => api<any>("/api/revenue/metrics"),
  });
  const { data: top = [] } = useQuery({
    queryKey: ["top-videos"],
    queryFn: () => api<any[]>("/api/top?limit=3"),
  });
  const latest = revenue?.metrics?.[0];
  return (
    <div className="bg-primary p-8 rounded-[2rem] text-white shadow-xl shadow-primary/20 relative overflow-hidden">
      <h3 className="text-xl font-black mb-1">Channel & Revenue</h3>
      <p className="text-xs font-bold text-white/80 uppercase tracking-widest mb-6">
        Real numbers only
      </p>
      <div className="grid grid-cols-2 gap-4">
        <div className="bg-white/10 p-4 rounded-2xl">
          <p className="text-[10px] font-bold uppercase text-white/60">Revenue (latest day)</p>
          <p className="text-xl font-black">
            {latest ? `$${Number(latest.revenue_usd || 0).toFixed(2)}` : "No data"}
          </p>
        </div>
        <div className="bg-white/10 p-4 rounded-2xl">
          <p className="text-[10px] font-bold uppercase text-white/60">Top video views</p>
          <p className="text-xl font-black">
            {top[0] ? Number(top[0].views).toLocaleString() : "No data"}
          </p>
        </div>
      </div>
      {top[0] && (
        <p className="mt-4 text-xs font-bold text-white/80 truncate">
          Top: {top[0].title || top[0].topic}
        </p>
      )}
    </div>
  );
}

function RevenueMotoTab({ activeTab }: { activeTab: string }) {
  const { data: revenue } = useQuery({
    queryKey: ["revenue-metrics"],
    queryFn: () => api<any>("/api/revenue/metrics"),
  });
  const { data: tasks = [] } = useQuery({
    queryKey: ["agent-tasks"],
    queryFn: () => api<any[]>("/api/agent/tasks"),
    refetchInterval: 10000,
  });

  const latest = revenue?.metrics?.[0];
  const isCommand = activeTab === "command-center";
  const counts = {
    completed: tasks.filter((t: any) => t.status === "completed").length,
    failed: tasks.filter((t: any) => t.status === "failed").length,
    retrying: tasks.filter((t: any) => (t.retry_count || 0) > 0 && t.status !== "completed").length,
  };

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">{isCommand ? "Agent Tasks" : "Revenue"}</h2>
          <p className="text-muted-foreground font-bold">
            {isCommand
              ? "Prototype task history; entries may include simulated work"
              : "Only real figures (Stripe, YouTube). Empty until money comes in."}
          </p>
        </div>
        <div
          className={`flex items-center gap-2 px-4 py-2 rounded-2xl font-black text-xs border ${revenue?.agents_enabled ? "bg-green-50 text-green-700 border-green-200" : "bg-muted text-muted-foreground border-border"}`}
        >
          <Activity size={16} /> Agents unavailable (prototype integrations)
        </div>
      </div>
      <div className="rounded-2xl border border-amber-300 bg-amber-50 p-4 text-sm font-bold text-amber-900">
        SEO/AEO research, marketing drafts, and agent-based social publishing are not connected to
        production services yet. These switches are intentionally disabled; task history and
        estimated metrics are not live marketing results.
      </div>

      {!isCommand && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          {[
            {
              label: "Revenue (latest day)",
              value: latest ? `$${Number(latest.revenue_usd || 0).toFixed(2)}` : "No data",
              color: "text-green-600",
            },
            {
              label: "Conversions",
              value: latest ? latest.conversions : "No data",
              color: "text-accent",
            },
            { label: "Leads", value: latest ? latest.leads : "No data", color: "text-primary" },
          ].map((c) => (
            <div
              key={c.label}
              className="bg-white p-8 rounded-[2rem] border border-border shadow-sm"
            >
              <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
                {c.label}
              </p>
              <span className={`text-3xl font-black ${c.color}`}>{c.value}</span>
            </div>
          ))}
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
          <h3 className="text-xl font-black mb-6 flex items-center gap-2">
            <Settings size={20} className="text-primary" /> Automation switches
          </h3>
          <div className="space-y-4">
            {[
              { key: "global", label: "Global autonomous mode" },
              { key: "seo", label: "SEO agent" },
              { key: "marketing", label: "Marketing agent" },
              { key: "traffic", label: "Traffic agent" },
            ].map((setting) => (
              <div
                key={setting.key}
                className="flex items-center justify-between p-4 bg-muted/20 rounded-2xl border border-border/50"
              >
                <p className="text-sm font-black">{setting.label}</p>
                <button
                  type="button"
                  disabled
                  aria-label={`${setting.label} unavailable`}
                  className="w-14 h-8 rounded-full relative cursor-not-allowed bg-muted-foreground/30 opacity-60"
                >
                  <div className="absolute top-1 left-1 w-6 h-6 bg-white rounded-full" />
                </button>
              </div>
            ))}
          </div>
          <p className="text-[11px] font-bold text-muted-foreground mt-4">
            Disabled until real integrations and human-reviewed publishing are implemented.
          </p>
        </div>

        {isCommand && (
          <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-3">
            <h3 className="text-xl font-black">Task summary (last 20)</h3>
            <div className="flex justify-between text-sm font-bold">
              <span>Completed</span>
              <span className="text-green-600">{counts.completed}</span>
            </div>
            <div className="flex justify-between text-sm font-bold">
              <span>Failed</span>
              <span className="text-red-600">{counts.failed}</span>
            </div>
            <div className="flex justify-between text-sm font-bold">
              <span>Retried</span>
              <span className="text-orange-600">{counts.retrying}</span>
            </div>
          </div>
        )}

        {isCommand && (
          <div className="lg:col-span-2 bg-slate-900 p-8 rounded-[2rem] font-mono text-xs text-green-400">
            <div className="flex items-center gap-2 mb-4 border-b border-slate-800 pb-4">
              <Terminal size={16} />
              <span className="font-black uppercase tracking-widest text-[10px]">
                Agent task log
              </span>
            </div>
            <div className="h-[400px] overflow-y-auto space-y-2">
              {tasks.map((task: any) => (
                <div key={task.id} className="flex flex-col border-l-2 border-slate-800 pl-4 py-2">
                  <div className="flex gap-4">
                    <span className="text-slate-500 text-[9px]">
                      [{new Date(task.updated_at).toLocaleTimeString()}]
                    </span>
                    <span className="text-blue-400 font-bold uppercase w-20">
                      [{task.agent_name}]
                    </span>
                    <span className="text-slate-300">{task.task_type}:</span>
                    <span
                      className={
                        task.status === "completed"
                          ? "text-green-400"
                          : task.status === "failed"
                            ? "text-red-400"
                            : "text-yellow-400"
                      }
                    >
                      {String(task.status).toUpperCase()}
                    </span>
                    {task.retry_count > 0 && (
                      <span className="text-orange-400">(Retry #{task.retry_count})</span>
                    )}
                  </div>
                  {task.agent_reasoning && (
                    <div className="mt-1 text-slate-400 italic text-[10px] pl-4">
                      ↳ {task.agent_reasoning}
                    </div>
                  )}
                </div>
              ))}
              {tasks.length === 0 && <div className="text-slate-500 italic">No agent tasks.</div>}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

function CommandCenterTab() {
  return <RevenueMotoTab activeTab="command-center" />;
}

function RoadmapTab({ isAdmin }: { isAdmin: boolean }) {
  const [selectedMilestoneId, setSelectedMilestoneId] = useState<number | null>(null);
  const {
    data: milestones,
    isLoading,
    refetch,
  } = useQuery({ queryKey: ["milestones"], queryFn: () => api<any[]>("/api/milestones") });
  const { data: logs, isLoading: isLogsLoading } = useQuery({
    queryKey: ["milestone-logs", selectedMilestoneId],
    queryFn: () => api<any[]>(`/api/milestones/${selectedMilestoneId}/logs`),
    enabled: !!selectedMilestoneId,
  });

  const updateStatus = async (id: number, status: string) => {
    try {
      await api(`/api/milestones/${id}/status`, { method: "POST", json: { status } });
      refetch();
    } catch (e: any) {
      toast.error(e.message);
    }
  };

  if (isLoading)
    return (
      <div className="animate-pulse py-20 text-center font-black text-muted-foreground">
        Loading roadmap...
      </div>
    );
  const open = milestones?.find((m: any) => m.status !== "completed");

  return (
    <div className="space-y-8">
      <div>
        <h2 className="text-3xl font-black">Roadmap</h2>
        <p className="text-muted-foreground font-bold">
          {open ? `Current: Stage ${open.phase}: ${open.task}` : "All milestones done"}
        </p>
      </div>

      <div className="grid grid-cols-1 gap-4">
        {milestones?.map((m: any) => (
          <div
            key={m.id}
            className="bg-white p-6 rounded-3xl border border-border shadow-sm flex flex-col"
          >
            <div className="flex items-center justify-between gap-4">
              <div className="flex items-center gap-6">
                <button
                  disabled={!isAdmin}
                  onClick={() =>
                    updateStatus(m.id, m.status === "completed" ? "pending" : "completed")
                  }
                  className={`w-8 h-8 rounded-full border-2 flex items-center justify-center flex-shrink-0 ${m.status === "completed" ? "bg-green-500 border-green-500 text-white" : "border-muted-foreground/30 hover:border-primary"}`}
                >
                  {m.status === "completed" && <CheckCircle2 size={16} />}
                </button>
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[10px] font-black bg-muted px-2 py-0.5 rounded text-muted-foreground uppercase">
                      Stage {m.phase}
                    </span>
                    <span className="text-[10px] font-black px-2 py-0.5 rounded uppercase bg-orange-100 text-orange-600">
                      Owner: {m.owner}
                    </span>
                  </div>
                  <h4
                    className={`text-lg font-black ${m.status === "completed" ? "text-muted-foreground line-through opacity-50" : ""}`}
                  >
                    {m.task}
                  </h4>
                  <p className="text-[10px] font-bold text-muted-foreground mt-1 uppercase">
                    Updated {new Date(m.updated_at).toLocaleString()}
                  </p>
                </div>
              </div>
              <div className="flex items-center gap-4">
                <button
                  onClick={() => setSelectedMilestoneId(selectedMilestoneId === m.id ? null : m.id)}
                  className={`p-2 rounded-xl ${selectedMilestoneId === m.id ? "bg-primary/10 text-primary" : "text-muted-foreground hover:bg-muted"}`}
                >
                  <History size={20} />
                </button>
                <select
                  disabled={!isAdmin}
                  value={m.status}
                  onChange={(e) => updateStatus(m.id, e.target.value)}
                  className="bg-muted/50 border-none rounded-xl px-4 py-2 text-xs font-black"
                >
                  <option value="pending">Pending</option>
                  <option value="working">Working</option>
                  <option value="completed">Completed</option>
                </select>
              </div>
            </div>
            {selectedMilestoneId === m.id && (
              <div className="mt-6 pt-6 border-t border-muted space-y-3">
                {isLogsLoading ? (
                  <div className="animate-pulse h-10 bg-muted rounded-xl" />
                ) : logs && logs.length > 0 ? (
                  logs.map((log: any) => (
                    <div
                      key={log.id}
                      className="flex items-center justify-between text-[11px] p-3 bg-muted/30 rounded-2xl"
                    >
                      <span>
                        <b className="text-primary">{log.changed_by}</b> → {log.new_status}
                      </span>
                      <span className="text-muted-foreground italic">
                        {new Date(log.ts).toLocaleString()}
                      </span>
                    </div>
                  ))
                ) : (
                  <p className="text-[11px] font-bold text-muted-foreground italic">
                    No changes recorded.
                  </p>
                )}
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}
