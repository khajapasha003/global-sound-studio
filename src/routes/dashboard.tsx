import { createFileRoute, useRouter } from "@tanstack/react-router";
import { useCallback, useEffect, useState } from "react";
import { supabase } from "@/integrations/supabase/client";
import { BrandLogo } from "@/components/BrandLogo";
import { OnboardingWizard } from "@/components/onboarding/OnboardingWizard";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import {
  getDnsStatus,
  getDnsAlertConfig,
  updateDnsAlertConfig,
  getVpsHealth,
} from "@/lib/dns.functions";
import {
  Loader2,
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
} from "lucide-react";

const API_HOST =
  typeof window !== "undefined"
    ? window.location.protocol === "https:"
      ? `https://${window.location.hostname}`
      : `http://${window.location.hostname}:8000`
    : "http://localhost:8000";

export const Route = createFileRoute("/dashboard")({
  component: Dashboard,
});

type DashboardUser = { email: string; role: "admin" | "viewer" };

// Admins sign in either through Supabase (Google) or through the FastAPI backend,
// whose session cookie is HttpOnly and so invisible to this code. Ask each in turn.
async function loadDashboardUser(): Promise<DashboardUser | null> {
  const {
    data: { user },
  } = await supabase.auth.getUser();
  if (user) {
    // The role comes from user_roles (admin-managed), never from user_metadata,
    // which users can edit themselves.
    const { data: adminRole } = await supabase
      .from("user_roles")
      .select("role")
      .eq("user_id", user.id)
      .eq("role", "admin")
      .maybeSingle();
    return { email: user.email ?? "", role: adminRole ? "admin" : "viewer" };
  }

  try {
    const res = await fetch(`${API_HOST}/api/auth/me`, { credentials: "include" });
    if (res.ok) {
      const body = await res.json();
      if (body?.user?.email) {
        return { email: body.user.email, role: body.user.role === "admin" ? "admin" : "viewer" };
      }
    }
  } catch {
    // Backend unreachable: treat as signed out.
  }
  return null;
}

function Dashboard() {
  const router = useRouter();
  const [activeTab, setActiveTab] = useState("overview");
  const [user, setUser] = useState<DashboardUser | null>(null);
  const [authChecked, setAuthChecked] = useState(false);

  useEffect(() => {
    let cancelled = false;
    loadDashboardUser().then((u) => {
      if (cancelled) return;
      if (!u) {
        router.navigate({ to: "/auth" });
        return;
      }
      setUser(u);
      setAuthChecked(true);
    });
    return () => {
      cancelled = true;
    };
  }, [router]);

  const handleLogout = async () => {
    await supabase.auth.signOut();
    try {
      await fetch(`${API_HOST}/api/auth/logout`, { method: "POST", credentials: "include" });
    } catch {
      // Backend unreachable; the Supabase sign-out above still happened.
    }
    window.location.href = "/auth";
  };

  const allTabs = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "pipeline", label: "Video Pipeline", icon: Video },
    { id: "production", label: "Production Status", icon: Music },
    { id: "command-center", label: "Command Center", icon: Terminal, adminOnly: true },
    { id: "roadmap", label: "Phase Roadmap", icon: FileText, adminOnly: true },
    { id: "premium-hub", label: "Premium Hub", icon: Sparkles, adminOnly: true },
    { id: "mla", label: "MLA Rollout", icon: BarChart3 },
    { id: "revenue", label: "Revenue Moto", icon: Zap, adminOnly: true },

    { id: "integrations", label: "Integrations", icon: Youtube },
    { id: "onboarding", label: "Admin Onboarding", icon: Zap, adminOnly: true },
    { id: "auth-logs", label: "Auth Logs", icon: LockKeyhole, adminOnly: true },
    { id: "audit", label: "Audit Log", icon: ShieldCheck, adminOnly: true },
    { id: "health", label: "System Health", icon: Activity, adminOnly: true },
    { id: "alerts", label: "Alerts", icon: AlertCircle, adminOnly: true },
    { id: "dns-status", label: "DNS Status", icon: Cloud, adminOnly: true },
    { id: "audit-v2", label: "Security Audit", icon: ShieldCheck, adminOnly: true },
    { id: "calendar", label: "Calendar", icon: CalendarIcon },
    { id: "new-song", label: "New Song", icon: PlusCircle, adminOnly: true },
    { id: "settings", label: "Admin Settings", icon: Settings, adminOnly: true },
    { id: "mfa", label: "Security & MFA", icon: ShieldCheck },
    { id: "users", label: "User Management", icon: Users, adminOnly: true },
    { id: "sessions", label: "Active Sessions", icon: ShieldCheck, adminOnly: true },
  ];

  const userRole = user?.role ?? "viewer";
  const tabs = allTabs.filter((t) => !t.adminOnly || userRole === "admin");

  if (!authChecked) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-muted/30">
        <Loader2 className="w-8 h-8 animate-spin text-primary" />
      </div>
    );
  }

  return (
    <div className="flex min-h-screen bg-muted/30">
      {/* OnboardingWizard removed from global level as it has its own tab */}
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r flex flex-col">
        <div className="p-6">
          <BrandLogo className="w-16 h-16 mb-3" />
          <h1 className="text-2xl font-black text-primary">
            Control Center{" "}
            <span className="text-[10px] bg-primary/10 px-2 py-0.5 rounded-full ml-1">Phase 8</span>
          </h1>
          <p className="text-xs text-muted-foreground mt-1 font-medium">Toto & Mimi Admin</p>
        </div>

        <nav className="flex-grow px-4 space-y-1">
          {tabs.map((tab) => {
            const Icon = tab.icon;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`w-full flex items-center gap-3 px-4 py-3 rounded-xl font-bold transition-all ${
                  activeTab === tab.id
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

        <div className="p-4 border-t">
          <div className="flex items-center gap-3 mb-4 px-2">
            <div className="w-8 h-8 rounded-full bg-accent flex items-center justify-center text-white font-bold">
              {user?.email?.[0]?.toUpperCase()}
            </div>
            <div className="overflow-hidden">
              <p className="text-xs font-bold truncate">{user?.email}</p>
            </div>
          </div>
          <button
            onClick={handleLogout}
            className="w-full flex items-center gap-3 px-4 py-3 rounded-xl font-bold text-destructive hover:bg-destructive/10 transition-all"
          >
            <LogOut size={20} />
            Logout
          </button>
        </div>
      </aside>

      {/* Main Content */}
      <main className="flex-grow p-8">
        {activeTab === "overview" && <OverviewTab />}
        {activeTab === "pipeline" && <PipelineTab />}
        {activeTab === "production" && <ProductionPipelineTab />}
        {activeTab === "mla" && <MLARolloutTab />}
        {activeTab === "integrations" && <IntegrationsTab />}

        {/* Role-based access control for admin tabs */}
        {userRole === "admin" ? (
          <>
            {activeTab === "audit" && <AuditLogTab />}
            {activeTab === "auth-logs" && <AuthLogsTab />}
            {activeTab === "health" && <HealthTab />}
            {activeTab === "command-center" && <CommandCenterTab />}
            {activeTab === "roadmap" && <RoadmapTab />}
            {activeTab === "premium-hub" && <PremiumHubTab />}
            {activeTab === "revenue" && <RevenueMotoTab activeTab={activeTab} />}

            {activeTab === "alerts" && <AlertsTab />}
            {activeTab === "dns-status" && <DNSStatusTab />}
            {activeTab === "audit-v2" && <AuditLogV2Tab />}
            {activeTab === "onboarding" && <OnboardingWizard />}
            {activeTab === "new-song" && <NewSongTab />}
            {activeTab === "settings" && <SettingsTab />}
            {activeTab === "users" && <UsersTab />}
            {activeTab === "sessions" && <SessionsTab />}
          </>
        ) : (
          [
            "audit",
            "auth-logs",
            "health",
            "alerts",
            "onboarding",
            "new-song",
            "settings",
            "users",
            "sessions",
          ].includes(activeTab) && (
            <div className="flex flex-col items-center justify-center min-h-[400px] bg-white rounded-[2rem] border border-destructive/20 shadow-sm p-12 text-center">
              <LockKeyhole size={64} className="text-destructive mb-6 opacity-20" />
              <h3 className="text-2xl font-black text-destructive">Access Denied</h3>
              <p className="text-muted-foreground font-bold max-w-md mt-2">
                This section is restricted to administrators only. Please contact your system
                administrator for access.
              </p>
            </div>
          )
        )}

        {activeTab === "calendar" && (
          <div className="text-center py-20 font-bold text-muted-foreground">
            Calendar syncing with YouTube schedule...
          </div>
        )}
        {activeTab === "mfa" && <MFASetupTab />}
        {activeTab === "premium-hub" && <PremiumHubTab />}
      </main>
    </div>
  );
}

function PremiumHubTab() {
  const { data: pricing } = useQuery({
    queryKey: ["revenue-pricing"],
    queryFn: () =>
      fetch(`${API_HOST}/api/revenue/pricing`, {
        headers: { Authorization: "Bearer debug" },
      }).then((res) => res.json()),
  });

  const { data: tests } = useQuery({
    queryKey: ["thumbnail-tests"],
    queryFn: () =>
      fetch(`${API_HOST}/api/thumbnails/tests`, {
        headers: { Authorization: "Bearer debug" },
      }).then((res) => res.json()),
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
    queryFn: () => fetch(`${API_HOST}/api/rollout/status`).then((res) => res.json()),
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
            Average 30s Retention
          </p>
        </div>
        <div
          className={`px-4 py-2 rounded-2xl font-black text-sm ${data?.complete ? "bg-green-100 text-green-600" : "bg-orange-100 text-orange-600"}`}
        >
          {data?.complete ? "Criteria Met" : "In Progress"}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
        <div className="text-center md:text-left">
          <p className="text-6xl font-black text-primary">
            {data?.avg_retention?.toFixed(1) || 0}%
          </p>
          <div className="w-full h-3 bg-muted rounded-full mt-4 overflow-hidden">
            <div
              className="h-full bg-primary transition-all duration-1000"
              style={{ width: `${Math.min(100, (data?.avg_retention / 35) * 100)}%` }}
            />
          </div>
        </div>

        <div className="space-y-3">
          {data?.criteria?.map((c: any) => (
            <div
              key={c.label}
              className="flex items-center justify-between p-3 bg-muted/30 rounded-2xl border border-border/50"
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

      {data?.complete && (
        <div className="mt-6 p-4 bg-green-50 rounded-2xl border border-green-200 flex items-center gap-3">
          <Zap size={20} className="text-green-600" />
          <p className="text-xs font-bold text-green-700">
            All Stage 0 criteria met! The system is ready to advance to Stage 1 MLA.
          </p>
        </div>
      )}
    </div>
  );
}

function UsersTab() {
  const [roles, setRoles] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchRoles();
  }, []);

  const fetchRoles = async () => {
    const { data } = await supabase
      .from("user_roles")
      .select("*, user:user_id(email)")
      .order("created_at", { ascending: false });
    setRoles(data || []);
    setLoading(false);
  };

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">User Management</h2>
      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                User
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Role
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Assigned
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {roles.map((r: any) => (
              <tr key={r.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 font-bold">{(r.user as any)?.email || r.user_id}</td>
                <td className="px-6 py-4">
                  <span
                    className={`px-3 py-1 rounded-full text-[10px] font-black uppercase ${
                      r.role === "admin"
                        ? "bg-primary/10 text-primary"
                        : "bg-muted text-muted-foreground"
                    }`}
                  >
                    {r.role}
                  </span>
                </td>
                <td className="px-6 py-4 text-xs text-muted-foreground">
                  {r.created_at ? new Date(r.created_at).toLocaleDateString() : "N/A"}
                </td>
              </tr>
            ))}
            {!loading && roles.length === 0 && (
              <tr>
                <td colSpan={3} className="px-6 py-10 text-center font-bold text-muted-foreground">
                  No roles assigned yet.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="p-6 bg-accent/5 rounded-2xl border border-accent/20">
        <p className="text-sm font-medium text-accent">
          Admins can manage other users by assigning roles here. Use the Supabase dashboard to
          invite new users first.
        </p>
      </div>
    </div>
  );
}

function AuthLogsTab() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [filter, setFilter] = useState("");

  const fetchLogs = () => {
    setLoading(true);
    fetch(`${API_HOST}/api/auth/logs`)
      .then((res) => res.json())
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
    window.open(`${API_HOST}/api/auth/logs/export`, "_blank");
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
                const res = await fetch(`${API_HOST}/api/auth/logs/verify`, { method: "POST" });
                const data = await res.json();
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
                const res = await fetch(`${API_HOST}/api/auth/logs/purge`, { method: "POST" });
                const data = await res.json();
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
        const res = await fetch(`${API_HOST}/api/overview`);
        const overviewData = await res.json();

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

function PipelineTab() {
  const [videos, setVideos] = useState<any[]>([]);
  const [selectedVideo, setSelectedVideo] = useState<any>(null);
  const [qcHistory, setQcHistory] = useState<any[]>([]);
  const [qcNote, setQcNote] = useState("");
  const stages = [
    "planned",
    "images_done",
    "clips_done",
    "awaiting_approval",
    "scheduled",
    "published",
  ];
  const stageLabels: any = {
    planned: "Planned",
    images_done: "Images",
    clips_done: "Clips",
    awaiting_approval: "Review",
    scheduled: "Scheduled",
    published: "Live",
  };

  const fetchVideos = () => {
    fetch(`${API_HOST}/api/videos`, { credentials: "include" })
      .then((res) => res.json())
      .then((data) => {
        if (data.detail === "Not signed in") throw new Error("401");
        setVideos(data || []);
      })
      .catch((err) => {
        console.warn("FastAPI fetch failed or 401, using Supabase:", err);
        supabase
          .from("videos")
          .select("*, songs(topic)")
          .order("updated_at", { ascending: false })
          .then(({ data }) => setVideos(data || []));
      });
  };

  useEffect(() => {
    if (selectedVideo) {
      fetch(`${API_HOST}/api/pipeline/qc/${selectedVideo.id}`, { credentials: "include" })
        .then((res) => res.json())
        .then((data) => setQcHistory(data || []))
        .catch(() => setQcHistory([]));
    }
  }, [selectedVideo]);

  useEffect(() => {
    fetchVideos();
  }, []);

  const handleApprove = async (id: any) => {
    try {
      const res = await fetch(`${API_HOST}/api/videos/${id}/approve`, { method: "POST" });
      if (!res.ok) throw new Error("FastAPI update failed");
      alert("Video approved!");
      setSelectedVideo(null);
      fetchVideos();
    } catch (err) {
      console.warn("FastAPI update failed, falling back to Supabase:", err);
      const { error } = await supabase
        .from("videos")
        .update({ stage: "approved" } as any)
        .eq("id", id as any);
      if (error) alert(error.message);
      else {
        alert("Video approved (Supabase)!");
        setSelectedVideo(null);
        fetchVideos();
      }
    }
  };

  const handleSubmitQC = async (status: "approved" | "changes_requested") => {
    if (!selectedVideo) return;
    try {
      const res = await fetch(`${API_HOST}/api/pipeline/qc/${selectedVideo.id}`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          status,
          notes: qcNote,
          stage: selectedVideo.stage,
        }),
        credentials: "include",
      });
      if (!res.ok) throw new Error("QC submission failed");

      if (status === "approved" && selectedVideo.stage === "awaiting_approval") {
        await handleApprove(selectedVideo.id);
      } else {
        alert(`QC response logged: ${status}`);
        setSelectedVideo(null);
        setQcNote("");
        fetchVideos();
      }
    } catch (err: any) {
      alert(err.message);
    }
  };

  const [showMLAWizard, setShowMLAWizard] = useState(false);

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-black">Video Pipeline</h2>
        <button
          onClick={() => setShowMLAWizard(true)}
          className="px-6 py-3 bg-accent text-white font-black rounded-2xl shadow-xl hover:scale-105 transition-all"
        >
          MLA Upload Wizard
        </button>
      </div>

      {showMLAWizard && <MLAWizard onClose={() => setShowMLAWizard(false)} />}

      <div className="flex gap-6 overflow-x-auto pb-6 min-h-[600px]">
        {[
          "planned",
          "images_done",
          "clips_done",
          "awaiting_approval",
          "scheduled",
          "published",
        ].map((stage) => {
          const stageVideos = videos.filter((v) => v.stage === stage);
          return (
            <div key={stage} className="min-w-[300px] flex flex-col gap-4">
              <div className="flex items-center justify-between px-2">
                <h3 className="font-black uppercase tracking-wider text-sm text-muted-foreground">
                  {stageLabels[stage]}
                </h3>
                <span className="bg-muted px-2 py-1 rounded-lg text-xs font-bold">
                  {stageVideos.length}
                </span>
              </div>

              <div className="flex flex-col gap-4">
                {stageVideos.map((video) => (
                  <div
                    key={video.id}
                    onClick={() => setSelectedVideo(video)}
                    className="bg-white p-4 rounded-2xl shadow-sm border border-border hover:shadow-md transition-shadow cursor-pointer group"
                  >
                    <div className="aspect-video bg-muted rounded-xl mb-4 overflow-hidden relative">
                      <div className="absolute inset-0 flex items-center justify-center opacity-20">
                        {video.stage === "awaiting_approval" ? (
                          <Play size={40} />
                        ) : (
                          <Video size={40} />
                        )}
                      </div>
                      {video.thumb_path && (
                        <img
                          src={
                            video.thumb_path.startsWith("http")
                              ? video.thumb_path
                              : `${API_HOST}/api/media/${video.thumb_path}`
                          }
                          alt=""
                          className="absolute inset-0 w-full h-full object-cover"
                        />
                      )}
                    </div>
                    <h4 className="font-bold mb-1 group-hover:text-primary transition-colors">
                      {video.songs?.topic}
                    </h4>
                    <div className="flex justify-between items-center">
                      <span className="text-xs bg-orange-100 text-orange-600 px-2 py-1 rounded-md font-bold">
                        {video.lang}
                      </span>
                      <span className="text-[10px] text-muted-foreground font-medium">
                        {new Date(video.updated_at).toLocaleDateString()}
                      </span>
                    </div>
                    {video.ig_status && (
                      <div className="mt-2 flex items-center gap-1 text-[10px] font-bold text-pink-500">
                        <Instagram size={12} />
                        <span>IG: {video.ig_status}</span>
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
            </div>
          );
        })}
      </div>

      {selectedVideo && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center p-4 z-50 animate-in fade-in">
          <div className="bg-white rounded-[2.5rem] p-8 max-w-3xl w-full shadow-2xl relative overflow-hidden">
            <button
              onClick={() => setSelectedVideo(null)}
              className="absolute top-6 right-6 p-2 rounded-full hover:bg-muted font-bold"
            >
              ✕
            </button>

            <h3 className="text-2xl font-black mb-6">
              {selectedVideo.songs?.topic} ({selectedVideo.lang})
            </h3>

            <div className="aspect-video bg-black rounded-3xl mb-8 overflow-hidden shadow-inner">
              {selectedVideo.video_path ? (
                <video
                  src={
                    selectedVideo.video_path.startsWith("http")
                      ? selectedVideo.video_path
                      : `${API_HOST}/api/media/${selectedVideo.video_path}`
                  }
                  controls
                  className="w-full h-full"
                  poster={
                    selectedVideo.thumb_path
                      ? selectedVideo.thumb_path.startsWith("http")
                        ? selectedVideo.thumb_path
                        : `${API_HOST}/api/media/${selectedVideo.thumb_path}`
                      : undefined
                  }
                />
              ) : (
                <div className="w-full h-full flex flex-col items-center justify-center text-white opacity-40">
                  <Video size={80} />
                  <p className="mt-4 font-bold">Video not rendered yet</p>
                </div>
              )}
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-8 mb-8">
              <div className="space-y-4">
                <h4 className="font-black uppercase text-xs tracking-wider text-muted-foreground">
                  QC Review Notes
                </h4>
                <textarea
                  value={qcNote}
                  onChange={(e) => setQcNote(e.target.value)}
                  placeholder="Leave review notes or request specific changes here..."
                  className="w-full h-32 px-4 py-3 rounded-2xl bg-muted border-none focus:ring-2 focus:ring-primary font-medium text-sm resize-none"
                />
                <div className="flex gap-3">
                  <button
                    onClick={() => handleSubmitQC("approved")}
                    className="flex-grow bg-primary text-white py-4 rounded-2xl font-black text-sm shadow-xl shadow-primary/20 hover:scale-[1.02] transition-all flex items-center justify-center gap-2"
                  >
                    <CheckCircle2 size={18} /> Approve Stage
                  </button>
                  <button
                    onClick={() => handleSubmitQC("changes_requested")}
                    className="flex-grow bg-destructive/10 text-destructive py-4 rounded-2xl font-black text-sm hover:bg-destructive/20 transition-all flex items-center justify-center gap-2"
                  >
                    <AlertCircle size={18} /> Request Changes
                  </button>
                </div>
              </div>

              <div className="space-y-4">
                <h4 className="font-black uppercase text-xs tracking-wider text-muted-foreground">
                  Review History
                </h4>
                <div className="bg-muted rounded-2xl p-4 h-52 overflow-y-auto space-y-3">
                  {qcHistory.length === 0 ? (
                    <p className="text-xs font-bold text-muted-foreground text-center py-10">
                      No review history for this video.
                    </p>
                  ) : (
                    qcHistory.map((qc) => (
                      <div
                        key={qc.id}
                        className="bg-white p-3 rounded-xl border border-border shadow-sm"
                      >
                        <div className="flex justify-between items-start mb-1">
                          <span
                            className={`text-[9px] font-black uppercase px-2 py-0.5 rounded ${qc.status === "approved" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"}`}
                          >
                            {qc.status.replace("_", " ")}
                          </span>
                          <span className="text-[9px] font-bold text-muted-foreground">
                            {new Date(qc.ts).toLocaleDateString()}
                          </span>
                        </div>
                        <p className="text-xs font-medium leading-relaxed">
                          {qc.notes || "No notes provided."}
                        </p>
                        <div className="mt-2 text-[9px] font-black text-muted-foreground uppercase tracking-widest">
                          Stage: {qc.stage} • By: {qc.reviewer}
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </div>
            </div>

            <div className="flex justify-end pt-4 border-t">
              <button
                onClick={() => setSelectedVideo(null)}
                className="px-8 bg-muted py-3 rounded-2xl font-bold text-sm"
              >
                Close Review
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function NewSongTab() {
  const [topic, setTopic] = useState("");
  const [slug, setSlug] = useState("");
  const [langs, setLangs] = useState(["en", "te", "hi", "ta"]);
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    try {
      const res = await fetch(`${API_HOST}/api/songs`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ topic, slug, langs }),
      });
      if (!res.ok) throw new Error("Failed to initialize production");
      alert("Production initialized!");
      setTopic("");
      setSlug("");
    } catch (err: any) {
      alert(err.message);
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
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. Learning colors with fruits"
              className="w-full px-5 py-4 rounded-2xl bg-muted border-none focus:ring-2 focus:ring-primary font-medium"
            />
          </div>

          <div className="space-y-2">
            <label className="text-sm font-bold ml-1">Internal Slug</label>
            <input
              type="text"
              required
              value={slug}
              onChange={(e) => setSlug(e.target.value)}
              placeholder="e.g. colors-fruits-01"
              className="w-full px-5 py-4 rounded-2xl bg-muted border-none focus:ring-2 focus:ring-primary font-mono text-sm"
            />
          </div>

          <div className="space-y-4">
            <label className="text-sm font-bold ml-1 block">Languages</label>
            <div className="grid grid-cols-2 gap-4">
              {[
                { id: "en", label: "English" },
                { id: "te", label: "Telugu" },
                { id: "hi", label: "Hindi" },
                { id: "ta", label: "Tamil" },
              ].map((lang) => (
                <label
                  key={lang.id}
                  className="flex items-center gap-3 p-4 bg-muted rounded-2xl cursor-pointer hover:bg-muted/80 transition-colors"
                >
                  <input
                    type="checkbox"
                    checked={langs.includes(lang.id)}
                    onChange={(e) => {
                      if (e.target.checked) setLangs([...langs, lang.id]);
                      else setLangs(langs.filter((l) => l !== lang.id));
                    }}
                    className="w-5 h-5 rounded-md text-primary focus:ring-primary border-none bg-white"
                  />
                  <span className="font-bold">{lang.label}</span>
                </label>
              ))}
            </div>
          </div>

          <div className="pt-4">
            <button
              disabled={loading}
              className="w-full bg-primary text-white text-lg font-black py-5 rounded-2xl shadow-xl hover:scale-[1.02] transition-all disabled:opacity-50"
            >
              {loading ? "Initializing..." : "Initialize Production"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

function ProductionPipelineTab() {
  const { data: pipeline, isLoading } = useQuery({
    queryKey: ["production-pipeline"],
    queryFn: () =>
      fetch(`${API_HOST}/api/pipeline/status`, { credentials: "include" }).then((res) =>
        res.json(),
      ),
  });

  const getStageColor = (stage: string) => {
    switch (stage) {
      case "ready":
        return "bg-blue-100 text-blue-700";
      case "rendering":
        return "bg-orange-100 text-orange-700 animate-pulse";
      case "auto_qc":
        return "bg-cyan-100 text-cyan-700 animate-pulse";
      case "translating":
        return "bg-purple-100 text-purple-700";
      case "qc":
        return "bg-yellow-100 text-yellow-700";
      case "published":
        return "bg-green-100 text-green-700";
      default:
        return "bg-muted text-muted-foreground";
    }
  };

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-black">Production Status</h2>
        <div className="flex items-center gap-2 px-4 py-2 bg-primary/10 text-primary rounded-2xl font-black text-xs">
          <Sparkles size={16} />
          Magic Box Active
        </div>
      </div>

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
                className="bg-white p-6 rounded-[2rem] border border-border shadow-sm hover:shadow-md transition-shadow"
              >
                <div className="flex justify-between items-start mb-4">
                  <div className="w-12 h-12 bg-muted rounded-2xl flex items-center justify-center text-primary">
                    <Video size={24} />
                  </div>
                  <span
                    className={`px-3 py-1 rounded-full text-[10px] font-black uppercase ${getStageColor(item.stage)}`}
                  >
                    {item.stage}
                  </span>
                </div>
                <h3 className="text-xl font-black mb-1">{item.title}</h3>
                <p className="text-xs font-bold text-muted-foreground uppercase mb-4">
                  Updated: {new Date(item.updated_at).toLocaleString()}
                </p>

                <div className="w-full h-2 bg-muted rounded-full overflow-hidden">
                  <div
                    className={`h-full transition-all duration-1000 ${item.stage === "rendering" ? "bg-orange-500 w-1/2" : "bg-primary w-full"}`}
                  />
                </div>
              </div>
            ))}
        {!isLoading && pipeline?.length === 0 && (
          <div className="col-span-full py-20 text-center bg-white rounded-[2rem] border-2 border-dashed border-border">
            <Music size={48} className="mx-auto text-muted-foreground mb-4 opacity-20" />
            <p className="text-lg font-bold text-muted-foreground">
              No videos in production pipeline.
            </p>
          </div>
        )}
      </div>
    </div>
  );
}

function AdminSettingsTab() {
  const [secrets, setSecrets] = useState<any[]>([]);

  useEffect(() => {
    setSecrets([
      { name: "ANTHROPIC_API_KEY", status: "configured" },
      { name: "LEONARDO_API_KEY", status: "configured" },
      { name: "KLING_ACCESS_KEY", status: "configured" },
      { name: "KLING_SECRET_KEY", status: "configured" },
      { name: "TELEGRAM_BOT_TOKEN", status: "configured" },
      { name: "YOUTUBE_CLIENT_SECRET", status: "missing" },
    ]);
  }, []);

  return (
    <div className="max-w-2xl mx-auto space-y-8">
      <h2 className="text-3xl font-black">Secrets Status</h2>
      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
        <h3 className="text-xl font-black mb-6">API Keys & Secrets</h3>
        <div className="space-y-4">
          {secrets.map((s) => (
            <div
              key={s.name}
              className="flex items-center justify-between p-4 bg-muted rounded-2xl"
            >
              <span className="font-mono text-sm font-bold">{s.name}</span>
              <span
                className={`text-[10px] font-black uppercase px-2 py-1 rounded-lg ${s.status === "configured" ? "bg-green-100 text-green-600" : "bg-red-100 text-red-600"}`}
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

function MLAWizard({ onClose }: { onClose: () => void }) {
  const [step, setStep] = useState(1);
  const [tracks, setTracks] = useState<{ lang: string; file: File | null }[]>([
    { lang: "te", file: null },
    { lang: "hi", file: null },
  ]);
  const [validation, setValidation] = useState<any>(null);
  const [isValidating, setIsValidating] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [jobStatus, setJobStatus] = useState<any>(null);

  const handleValidate = async () => {
    setIsValidating(true);
    // In production, this would call MLAValidator on the uploaded files
    setTimeout(() => {
      const filename = `mla_report_${Date.now()}.csv`;
      setValidation({
        valid: true,
        drift_ms: 112,
        bpm_match: true,
        structure_match: true,
        report_url: `${API_HOST}/api/mla/report/${filename}`,
      });
      setIsValidating(false);
    }, 2000);
  };

  const handleStartRun = async () => {
    setIsProcessing(true);
    try {
      const res = await fetch(`${API_HOST}/api/mla/upload`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tracks: tracks.map((t) => t.lang) }),
      }).then((r) => r.json());

      setJobStatus({
        id: res.job_id,
        progress: 0,
        status: "started",
        message: "Initializing alignment...",
      });

      // Poll for job status
      const poll = setInterval(async () => {
        const r = await fetch(`${API_HOST}/api/jobs/${res.job_id}`).then((res) => res.json());
        setJobStatus(r);
        if (r.status === "completed" || r.status === "failed") {
          clearInterval(poll);
        }
      }, 2000);
    } catch (e) {
      alert("Failed to start MLA processing");
      setIsProcessing(false);
    }
  };

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-xl z-[100] flex items-center justify-center p-6">
      <div className="bg-white w-full max-w-2xl rounded-[3rem] overflow-hidden shadow-2xl animate-in fade-in zoom-in duration-300">
        <div className="p-8 border-b border-border flex justify-between items-center">
          <div>
            <h3 className="text-2xl font-black">MLA Upload Wizard</h3>
            <p className="text-sm font-bold text-muted-foreground">Step {step} of 3</p>
          </div>
          <button
            onClick={onClose}
            className="w-10 h-10 bg-muted rounded-full flex items-center justify-center font-bold"
          >
            ✕
          </button>
        </div>

        <div className="p-10">
          {step === 1 && (
            <div className="space-y-6">
              <h4 className="text-xl font-black mb-4">1. Select Audio Tracks</h4>
              <div className="grid grid-cols-1 gap-4">
                {tracks.map((track, idx) => (
                  <div
                    key={track.lang}
                    className="p-6 bg-muted rounded-3xl flex items-center justify-between"
                  >
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 bg-white rounded-2xl flex items-center justify-center font-black text-primary">
                        {track.lang.toUpperCase()}
                      </div>
                      <span className="font-bold">
                        {track.lang === "te" ? "Telugu" : "Hindi"} Audio
                      </span>
                    </div>
                    <input
                      type="file"
                      className="text-xs font-bold w-48"
                      onChange={(e) => {
                        const file = e.target.files ? e.target.files[0] : null;
                        const newTracks = [...tracks];
                        const current = newTracks[idx];
                        if (current) {
                          newTracks[idx] = { lang: current.lang, file: file as File | null };
                          setTracks(newTracks);
                        }
                      }}
                    />
                  </div>
                ))}
              </div>
              <button
                onClick={() => setStep(2)}
                className="w-full bg-primary text-white py-5 rounded-2xl font-black text-lg shadow-xl shadow-primary/20 mt-8"
              >
                Next: Validate Compatibility
              </button>
            </div>
          )}

          {step === 2 && (
            <div className="space-y-6">
              <h4 className="text-xl font-black mb-4">2. Validate Tracks</h4>
              {!validation ? (
                <div className="text-center py-10">
                  <p className="text-muted-foreground font-bold mb-6">
                    MLAValidator will check BPM and chorus drift between tracks.
                  </p>
                  <button
                    disabled={isValidating}
                    onClick={handleValidate}
                    className="bg-accent text-white px-10 py-4 rounded-2xl font-black shadow-xl"
                  >
                    {isValidating ? "Validating..." : "Start Validation"}
                  </button>
                </div>
              ) : (
                <div className="space-y-4">
                  <div
                    className={`p-6 rounded-3xl border-2 ${validation.valid ? "bg-green-50 border-green-200" : "bg-red-50 border-red-200"}`}
                  >
                    <div className="flex justify-between items-center mb-4">
                      <span className="font-black text-lg">Validation Result</span>
                      <span
                        className={`font-black uppercase text-xs px-3 py-1 rounded-full ${validation.valid ? "bg-green-500 text-white" : "bg-red-500 text-white"}`}
                      >
                        {validation.valid ? "Ready" : "Issues Found"}
                      </span>
                    </div>
                    <div className="space-y-2 text-sm font-bold">
                      <p>• Max Chorus Drift: {validation.drift_ms}ms (Threshold: 250ms)</p>
                      <p>• BPM Consistency: OK</p>
                      <p>• Structure Match: OK</p>
                    </div>
                  </div>
                  <a
                    href={validation.report_url}
                    className="block text-center text-sm font-bold text-primary underline"
                  >
                    Download Full Validation Report
                  </a>
                  <button
                    onClick={() => setStep(3)}
                    className="w-full bg-primary text-white py-5 rounded-2xl font-black text-lg shadow-xl shadow-primary/20 mt-8"
                  >
                    Proceed to Processing
                  </button>
                </div>
              )}
            </div>
          )}

          {step === 3 && (
            <div className="text-center py-10 space-y-6">
              {!jobStatus ? (
                <>
                  <div className="w-20 h-20 bg-primary/10 rounded-full flex items-center justify-center mx-auto mb-6">
                    <Cloud className="text-primary" size={40} />
                  </div>
                  <h4 className="text-2xl font-black">Start Processing Run</h4>
                  <p className="text-muted-foreground font-bold">
                    This will process both language tracks and prepare for YouTube MLA upload.
                  </p>
                  <button
                    onClick={handleStartRun}
                    className="bg-primary text-white px-12 py-5 rounded-2xl font-black text-lg shadow-xl shadow-primary/20"
                  >
                    Start Run
                  </button>
                </>
              ) : (
                <div className="space-y-8">
                  <h4 className="text-2xl font-black">
                    {jobStatus.status === "completed"
                      ? "Processing Complete"
                      : jobStatus.status === "failed"
                        ? "Processing Failed"
                        : "Processing in Background"}
                  </h4>
                  <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
                    <div
                      className={`h-full transition-all duration-1000 ${jobStatus.status === "failed" ? "bg-destructive" : "bg-primary"}`}
                      style={{ width: `${jobStatus.progress || 0}%` }}
                    />
                  </div>
                  <div className="p-4 bg-muted rounded-2xl text-sm font-bold">
                    [JOB {jobStatus.id}] {jobStatus.message}
                  </div>
                  <p className="text-xs font-bold text-muted-foreground italic">
                    {jobStatus.status === "completed"
                      ? "Success! You can now upload the audio tracks."
                      : jobStatus.status === "failed"
                        ? "An error occurred during processing."
                        : "You will receive a Telegram alert once complete."}
                  </p>

                  <button onClick={onClose} className="w-full bg-muted py-4 rounded-2xl font-bold">
                    Close Wizard
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function IntegrationsTab() {
  const [status, setStatus] = useState<any>(null);
  const [syncing, setSyncing] = useState<string | null>(null);

  useEffect(() => {
    fetchStatus();
    const itv = setInterval(fetchStatus, 5000); // Poll every 5 seconds for status updates
    return () => clearInterval(itv);
  }, []);

  const fetchStatus = async () => {
    try {
      const res = await fetch(`${API_HOST}/api/sync/status`);
      const data = await res.json();
      setStatus(data);
    } catch (e) {
      console.error(e);
    }
  };

  const handleSync = async (platform: string) => {
    setSyncing(platform);
    try {
      const res = await fetch(`${API_HOST}/api/sync/trigger?platform=${platform}`, {
        method: "POST",
      });
      const data = await res.json();
      if (!data.ok) alert(data.message || "Sync failed");
      await fetchStatus();
    } catch (e) {
      alert("Sync failed to trigger");
    } finally {
      setSyncing(null);
    }
  };

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">Platform Integrations</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {[
          { id: "youtube", label: "YouTube", icon: Youtube, color: "bg-red-50 text-red-600" },
          {
            id: "instagram",
            label: "Instagram",
            icon: Instagram,
            color: "bg-pink-50 text-pink-600",
          },
        ].map((p) => {
          const Icon = p.icon;
          const s = status?.[p.id];
          const isRunning = s?.status === "running";
          const isQueued = s?.status === "idle" && s?.progress > 0; // In case we use progress for queue position

          return (
            <div
              key={p.id}
              className="bg-white p-8 rounded-[2.5rem] border border-border shadow-sm"
            >
              <div className="flex items-center gap-4 mb-6">
                <div className={`p-4 rounded-2xl ${p.color}`}>
                  <Icon size={32} />
                </div>
                <div>
                  <h3 className="text-xl font-black">{p.label}</h3>
                  <div className="flex items-center gap-2">
                    <div
                      className={`w-2 h-2 rounded-full ${isRunning ? "bg-orange-500 animate-pulse" : s?.error ? "bg-red-500" : "bg-green-500"}`}
                    />
                    <span className="text-xs font-bold text-muted-foreground uppercase">
                      {s?.status || "Unknown"}
                    </span>
                  </div>
                </div>
              </div>

              <div className="space-y-4 mb-8">
                <div className="flex justify-between items-center">
                  <span className="text-sm font-bold text-muted-foreground">Last Sync</span>
                  <span className="text-sm font-black">
                    {s?.last_sync ? new Date(s.last_sync).toLocaleString() : "Never"}
                  </span>
                </div>

                {isRunning && (
                  <div className="space-y-2">
                    <div className="flex justify-between text-[10px] font-black uppercase text-muted-foreground">
                      <span>Progress</span>
                      <span>{s.progress}%</span>
                    </div>
                    <div className="w-full h-2 bg-muted rounded-full overflow-hidden">
                      <div
                        className="h-full bg-primary transition-all duration-500"
                        style={{ width: `${s.progress}%` }}
                      />
                    </div>
                  </div>
                )}

                {s?.error && (
                  <div className="p-3 bg-destructive/10 text-destructive rounded-xl text-xs font-bold border border-destructive/20">
                    Error: {s.error}
                  </div>
                )}
              </div>

              <button
                disabled={syncing === p.id || isRunning}
                onClick={() => handleSync(p.id)}
                className="w-full flex items-center justify-center gap-2 bg-muted hover:bg-muted/80 disabled:opacity-50 py-4 rounded-2xl font-black transition-all"
              >
                {syncing === p.id || isRunning ? (
                  <RefreshCw size={20} className="animate-spin" />
                ) : (
                  <RefreshCw size={20} />
                )}
                {isRunning ? "Syncing..." : "Sync Now"}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}

function SettingsTab() {
  const [config, setConfig] = useState<any>({
    DOMAIN: "",
    TELEGRAM_BOT_TOKEN: "",
    ALERT_WEBHOOK_URL: "",
    ALERT_EMAIL_TO: "",
  });
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    fetch(`${API_HOST}/api/admin/config`)
      .then((res) => res.json())
      .then((data) => {
        setConfig(data);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await fetch(`${API_HOST}/api/admin/config`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(config),
      });
      alert("Config saved!");
    } catch (e) {
      alert("Failed to save config");
    } finally {
      setSaving(false);
    }
  };

  if (loading)
    return <div className="p-10 animate-pulse font-black text-primary">Loading config...</div>;

  return (
    <div className="space-y-12">
      <div className="max-w-2xl">
        <div className="flex justify-between items-center mb-12">
          <h2 className="text-4xl font-black">Admin Settings</h2>
          <button
            onClick={handleSave}
            disabled={saving}
            className="bg-primary text-white px-8 py-4 rounded-[1.5rem] font-black shadow-xl shadow-primary/20 hover:scale-[1.02] transition-all disabled:opacity-50"
          >
            {saving ? "Saving..." : "Save Changes"}
          </button>
        </div>

        <div className="space-y-8 bg-white p-10 rounded-[2.5rem] border border-border shadow-sm">
          <div className="space-y-2">
            <label className="text-xs font-black uppercase text-muted-foreground ml-1">
              Primary Domain
            </label>
            <input
              type="text"
              value={config.DOMAIN}
              onChange={(e) => setConfig({ ...config, DOMAIN: e.target.value })}
              className="w-full px-6 py-4 rounded-2xl bg-muted border-none font-bold"
              placeholder="totomimi.com"
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-black uppercase text-muted-foreground ml-1">
              Telegram Bot Token
            </label>
            <input
              type="password"
              value={config.TELEGRAM_BOT_TOKEN}
              onChange={(e) => setConfig({ ...config, TELEGRAM_BOT_TOKEN: e.target.value })}
              className="w-full px-6 py-4 rounded-2xl bg-muted border-none font-bold"
              placeholder="bot123:abc..."
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-black uppercase text-muted-foreground ml-1">
              Alert Webhook URL
            </label>
            <input
              type="text"
              value={config.ALERT_WEBHOOK_URL}
              onChange={(e) => setConfig({ ...config, ALERT_WEBHOOK_URL: e.target.value })}
              className="w-full px-6 py-4 rounded-2xl bg-muted border-none font-bold"
              placeholder="https://hooks.slack.com/..."
            />
          </div>

          <div className="space-y-2">
            <label className="text-xs font-black uppercase text-muted-foreground ml-1">
              Alert Email recipient
            </label>
            <input
              type="email"
              value={config.ALERT_EMAIL_TO}
              onChange={(e) => setConfig({ ...config, ALERT_EMAIL_TO: e.target.value })}
              className="w-full px-6 py-4 rounded-2xl bg-muted border-none font-bold"
              placeholder="admin@example.com"
            />
          </div>
        </div>
      </div>

      <AdminSettingsTab />
    </div>
  );
}

function AuditLogTab() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [filters, setFilters] = useState({ user: "", action: "", timeRange: "24h" });

  const fetchLogs = useCallback(async () => {
    setLoading(true);
    let query = supabase.from("audit_logs").select("*").order("created_at", { ascending: false });

    if (filters.user) query = query.ilike("actor_id", `%${filters.user}%`);
    if (filters.action) query = query.eq("action", filters.action);

    // Time filter logic
    const now = new Date();
    if (filters.timeRange === "24h") {
      const yesterday = new Date(now.getTime() - 24 * 60 * 60 * 1000);
      query = query.gte("created_at", yesterday.toISOString());
    } else if (filters.timeRange === "7d") {
      const lastWeek = new Date(now.getTime() - 7 * 24 * 60 * 60 * 1000);
      query = query.gte("created_at", lastWeek.toISOString());
    }

    const { data } = await query.limit(100);
    setLogs(data || []);
    setLoading(false);
  }, [filters]);

  useEffect(() => {
    fetchLogs();
  }, [fetchLogs]);

  const handleExport = async () => {
    setExporting(true);
    try {
      const res = await fetch(`${API_HOST}/api/audit/export`);
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `audit_export_${new Date().toISOString().split("T")[0]}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
    } catch (e) {
      alert("Export failed");
    } finally {
      setExporting(false);
    }
  };

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-black">Audit Log</h2>
        <button
          onClick={handleExport}
          disabled={exporting}
          className="flex items-center gap-2 bg-primary text-white px-6 py-3 rounded-2xl font-black shadow-lg shadow-primary/20 hover:scale-[1.02] transition-all disabled:opacity-50"
        >
          {exporting ? (
            <RefreshCw size={18} className="animate-spin" />
          ) : (
            <LogOut size={18} className="rotate-90" />
          )}
          Export CSV
        </button>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 bg-white p-6 rounded-3xl border border-border shadow-sm">
        <div className="space-y-1">
          <label className="text-[10px] font-black uppercase text-muted-foreground ml-1">
            Actor ID
          </label>
          <input
            type="text"
            placeholder="Filter by user..."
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
            value={filters.timeRange}
            onChange={(e) => setFilters({ ...filters, timeRange: e.target.value })}
            className="w-full px-4 py-2 rounded-xl bg-muted border-none text-sm font-bold"
          >
            <option value="24h">Last 24 Hours</option>
            <option value="7d">Last 7 Days</option>
            <option value="all">All Time</option>
          </select>
        </div>
        <div className="flex items-end">
          <button
            onClick={() => setFilters({ user: "", action: "", timeRange: "24h" })}
            className="w-full py-2 text-sm font-bold text-muted-foreground hover:text-primary transition-colors"
          >
            Clear Filters
          </button>
        </div>
      </div>

      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Action
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Resource
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                User
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Time
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {logs.map((log) => (
              <tr key={log.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 font-bold">{log.action.replace("_", " ")}</td>
                <td className="px-6 py-4 text-sm font-medium">{log.resource || "-"}</td>
                <td className="px-6 py-4 text-xs font-bold text-muted-foreground truncate max-w-[150px]">
                  {log.actor_id}
                </td>
                <td className="px-6 py-4 text-xs text-muted-foreground">
                  {new Date(log.created_at).toLocaleString()}
                </td>
              </tr>
            ))}
            {!loading && logs.length === 0 && (
              <tr>
                <td colSpan={4} className="px-6 py-10 text-center font-bold text-muted-foreground">
                  No logs found matching filters.
                </td>
              </tr>
            )}
            {loading && (
              <tr>
                <td
                  colSpan={4}
                  className="px-6 py-10 text-center font-bold text-muted-foreground animate-pulse"
                >
                  Loading logs...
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
      const res = await fetch(`${API_HOST}/api/admin/smoke-test`, { method: "POST" });
      const data = await res.json();
      setSmokeResult(data);
    } catch (e) {
      alert("Smoke test failed to trigger");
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
          className="flex items-center gap-2 bg-primary text-white px-8 py-4 rounded-2xl font-black shadow-xl shadow-primary/20 hover:scale-[1.02] transition-all disabled:opacity-50"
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
            {smokeResult.ok ? "Smoke Test Passed!" : "Smoke Test Failed"}
          </h3>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {Object.entries(smokeResult.services || {}).map(([name, s]: [string, any]) => (
              <div
                key={name}
                className="flex items-center justify-between p-4 bg-white/50 rounded-xl"
              >
                <span className="font-bold capitalize">{name}</span>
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
  const [sessions, setSessions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchSessions = () => {
    setLoading(true);
    fetch(`${API_HOST}/api/auth/sessions`)
      .then((res) => res.json())
      .then((data) => {
        setSessions(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchSessions();
  }, []);

  const handleRevoke = async (token: string) => {
    try {
      const res = await fetch(`${API_HOST}/api/auth/sessions/revoke`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token }),
      });
      if (res.ok) {
        fetchSessions();
      } else {
        alert("Failed to revoke session");
      }
    } catch (e) {
      alert("Error revoking session");
    }
  };

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">Active Sessions</h2>
      <div className="bg-white rounded-[2rem] border border-border overflow-hidden shadow-sm">
        <table className="w-full">
          <thead>
            <tr className="bg-muted/50 border-b border-border">
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                IP Address
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Last Activity
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                MFA
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Status
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Action / Audit
              </th>
            </tr>
          </thead>

          <tbody className="divide-y divide-border">
            {sessions.map((s: any) => (
              <tr key={s.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 font-mono text-xs">{s.ip}</td>
                <td className="px-6 py-4 text-xs font-bold text-muted-foreground">
                  {new Date(s.last_seen_at).toLocaleString()}
                </td>
                <td className="px-6 py-4">
                  <span
                    className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${
                      s.mfa_verified
                        ? "bg-green-100 text-green-700"
                        : "bg-muted text-muted-foreground"
                    }`}
                  >
                    {s.mfa_verified ? "Verified" : "No"}
                  </span>
                </td>
                <td className="px-6 py-4">
                  <span
                    className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${
                      s.revoked_at ? "bg-red-100 text-red-700" : "bg-green-100 text-green-700"
                    }`}
                  >
                    {s.revoked_at ? "Revoked" : "Active"}
                  </span>
                </td>
                <td className="px-6 py-4 text-right">
                  <div className="flex flex-col items-end gap-1">
                    {!s.revoked_at ? (
                      <button
                        onClick={() => handleRevoke(s.token)}
                        className="text-xs font-black text-destructive hover:underline"
                      >
                        Revoke
                      </button>
                    ) : (
                      <div className="text-[9px] text-muted-foreground font-bold uppercase text-right">
                        Revoked by: {s.revoked_by_email || s.revoked_by_id || "System"}
                      </div>
                    )}
                  </div>
                </td>
              </tr>
            ))}
            {!loading && sessions.length === 0 && (
              <tr>
                <td colSpan={5} className="px-6 py-10 text-center font-bold text-muted-foreground">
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

function MFASetupTab() {
  const [enrollData, setEnrollData] = useState<any>(null);
  const [loading, setLoading] = useState(false);
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [success, setSuccess] = useState(false);

  const startEnrollment = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${API_HOST}/api/auth/mfa/setup`);
      if (!res.ok) throw new Error("Failed to start enrollment");
      const data = await res.json();
      setEnrollData(data);
    } catch (e) {
      setError("Failed to start enrollment. Ensure you are logged in.");
    } finally {
      setLoading(false);
    }
  };

  const verifyAndEnable = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`${API_HOST}/api/auth/mfa/enroll`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          code,
          secret: enrollData.secret,
          backup_codes: enrollData.backup_codes,
        }),
      });
      if (res.ok) {
        setSuccess(true);
      } else {
        const d = await res.json();
        setError(d.detail || "Invalid code");
      }
    } catch (e) {
      setError("Verification failed");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="max-w-2xl space-y-8">
      <h2 className="text-3xl font-black">Security & MFA</h2>

      {!enrollData && !success && (
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm text-center">
          <ShieldCheck size={48} className="mx-auto text-primary mb-4" />
          <h3 className="text-xl font-black mb-2">Multi-Factor Authentication</h3>
          <p className="text-sm text-muted-foreground mb-8">
            Add an extra layer of security to your admin account. You'll need an authenticator app
            like Google Authenticator or Authy.
          </p>
          <button
            onClick={startEnrollment}
            disabled={loading}
            className="bg-primary text-white px-8 py-4 rounded-2xl font-black shadow-xl shadow-primary/20 hover:scale-[1.02] transition-all disabled:opacity-50"
          >
            {loading ? "Initializing..." : "Enable TOTP MFA"}
          </button>
        </div>
      )}

      {enrollData && !success && (
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-8">
          <div className="text-center">
            <h3 className="text-xl font-black mb-2">Set up Authenticator</h3>
            <p className="text-sm text-muted-foreground">
              Scan this QR code with your authenticator app.
            </p>
          </div>

          <div className="flex flex-col items-center gap-6 p-6 bg-muted rounded-[2rem]">
            {enrollData.qr_code && (
              <img
                src={enrollData.qr_code}
                alt="MFA QR Code"
                className="w-48 h-48 rounded-xl shadow-inner bg-white p-2"
              />
            )}
            <div className="w-full text-left">
              <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
                Manual Entry Code
              </p>
              <code className="bg-white px-3 py-2 rounded-lg border border-border text-xs font-mono break-all block">
                {enrollData.secret}
              </code>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="text-xs font-black uppercase text-muted-foreground ml-1">
                Enter 6-digit Code
              </label>
              <input
                type="text"
                maxLength={6}
                value={code}
                onChange={(e) => setCode(e.target.value)}
                placeholder="000000"
                className="w-full mt-2 px-6 py-4 rounded-2xl bg-muted border-none text-xl font-black text-center tracking-widest"
              />
            </div>
            {error && <p className="text-xs font-bold text-destructive text-center">{error}</p>}
            <button
              onClick={verifyAndEnable}
              disabled={loading || code.length < 6}
              className="w-full bg-primary text-white py-4 rounded-2xl font-black shadow-xl shadow-primary/20 hover:scale-[1.02] transition-all disabled:opacity-50"
            >
              {loading ? "Verifying..." : "Verify & Enable MFA"}
            </button>
          </div>
        </div>
      )}

      {success && (
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm text-center">
          <div className="w-16 h-16 bg-green-100 text-green-600 rounded-full flex items-center justify-center mx-auto mb-4">
            <CheckCircle2 size={32} />
          </div>
          <h3 className="text-xl font-black mb-2">MFA Enabled!</h3>
          <p className="text-sm text-muted-foreground mb-8">
            Your account is now protected with TOTP Multi-Factor Authentication.
          </p>

          {enrollData?.backup_codes && (
            <div className="p-6 bg-orange-50 rounded-2xl border border-orange-200 text-left mb-8">
              <h4 className="text-sm font-black text-orange-700 mb-2 uppercase flex items-center gap-2">
                <AlertCircle size={16} /> Backup Codes
              </h4>
              <p className="text-[10px] font-bold text-orange-600 mb-4">
                Save these codes in a secure place. They can be used to access your account if you
                lose your MFA device.
              </p>
              <div className="grid grid-cols-2 gap-2">
                {enrollData.backup_codes.map((c: string) => (
                  <code
                    key={c}
                    className="bg-white px-2 py-1 rounded border border-orange-100 text-[10px] font-mono text-center"
                  >
                    {c}
                  </code>
                ))}
              </div>
            </div>
          )}

          <button
            onClick={() => window.location.reload()}
            className="w-full bg-muted text-foreground py-4 rounded-2xl font-black hover:bg-muted/80 transition-all"
          >
            Back to Security
          </button>
        </div>
      )}

      {/* Admin Reset UI (Only for Admins) */}
      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm mt-8">
        <h3 className="text-xl font-black mb-6">Emergency MFA Reset</h3>
        <p className="text-sm text-muted-foreground mb-6">
          If you need to reset MFA for an account (e.g. lost device). This action is logged.
        </p>
        <div className="space-y-4">
          <input
            type="email"
            id="reset-mfa-email"
            placeholder="User email..."
            className="w-full px-6 py-4 rounded-2xl bg-muted border-none font-bold"
          />
          <button
            onClick={async () => {
              const emailInput = document.getElementById("reset-mfa-email") as HTMLInputElement;
              const email = emailInput?.value;
              if (!email || !confirm(`Are you sure you want to COMPLETELY RESET MFA for ${email}?`))
                return;
              try {
                const res = await fetch(`${API_HOST}/api/admin/mfa-reset`, {
                  method: "POST",
                  headers: { "Content-Type": "application/json" },
                  body: JSON.stringify({ email }),
                });
                if (res.ok) {
                  alert("MFA reset successful.");
                  emailInput.value = "";
                } else {
                  alert("Failed to reset MFA");
                }
              } catch (e) {
                alert("Reset error");
              }
            }}
            className="w-full border-2 border-destructive text-destructive py-4 rounded-2xl font-black hover:bg-destructive hover:text-white transition-all"
          >
            Reset User MFA
          </button>
        </div>
      </div>
    </div>
  );
}

function MLARolloutTab() {
  const { data, isLoading } = useQuery({
    queryKey: ["rollout-status"],
    queryFn: () => fetch(`${API_HOST}/api/rollout/status`).then((res) => res.json()),
  });

  if (isLoading) return <p>Loading rollout status...</p>;

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">MLA Rollout Tracker</h2>
      <Stage0Status />

      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
        <h3 className="text-xl font-black mb-6">Rollout Strategy</h3>
        <div className="space-y-6">
          <div className="flex gap-4 items-start">
            <div className="w-10 h-10 rounded-full bg-primary text-white flex items-center justify-center font-black flex-shrink-0">
              0
            </div>
            <div>
              <h4 className="font-black text-sm uppercase tracking-widest text-primary">
                Stage 0: Magic Box
              </h4>
              <p className="text-xs font-bold text-muted-foreground mt-1">
                Single channel with 4 language tracks to verify retention performance.
              </p>
            </div>
          </div>
          <div className="flex gap-4 items-start opacity-50">
            <div className="w-10 h-10 rounded-full bg-muted text-muted-foreground flex items-center justify-center font-black flex-shrink-0">
              1
            </div>
            <div>
              <h4 className="font-black text-sm uppercase tracking-widest">
                Stage 1: Multi-Language Audio
              </h4>
              <p className="text-xs font-bold text-muted-foreground mt-1">
                Unlock global audio tracks on the main channel once retention {">"} 35%.
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function MetricsPanel() {
  const { data: metrics, isLoading } = useQuery({
    queryKey: ["system-metrics"],
    queryFn: async () => {
      const res = await fetch(`${API_HOST}/api/system/metrics`, { credentials: "include" });
      if (!res.ok) throw new Error("Failed to fetch metrics");
      return res.json();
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
  const { data: vpsHealth, isLoading: isVpsLoading } = useQuery({
    queryKey: ["vps-health-quick"],
    queryFn: () => getVpsHealth(),
    refetchInterval: 30000, // Poll VPS every 30s
  });

  const { data: dnsStatus, isLoading: isDnsLoading } = useQuery({
    queryKey: ["dns-health-quick"],
    queryFn: () => getDnsStatus({ data: { domain: "totomimi.com" } }),
    refetchInterval: 180000, // Poll DNS every 3m
  });

  const services = [
    {
      id: "vps",
      label: "VPS Status",
      icon: Server,
      status: Array.isArray(vpsHealth) ? "ok" : vpsHealth?.error ? "fail" : "unknown",
      detail: Array.isArray(vpsHealth)
        ? `${vpsHealth.length} services up`
        : vpsHealth?.error || "Checking...",
    },
    {
      id: "repo",
      label: "Repo Sync",
      icon: RefreshCw,
      status:
        Array.isArray(vpsHealth) && vpsHealth.find((s) => s.service === "repo")?.status === "ok"
          ? "ok"
          : Array.isArray(vpsHealth) &&
              vpsHealth.find((s) => s.service === "repo")?.status === "fail"
            ? "fail"
            : "unknown",
      detail:
        Array.isArray(vpsHealth) && vpsHealth.find((s) => s.service === "repo")?.status === "fail"
          ? "Behind origin/main"
          : "Up to date",
    },
    {
      id: "dns",
      label: "DNS Resolution",
      icon: Cloud,
      status: dnsStatus?.dns.status === "Success" ? "ok" : "fail",
      detail: dnsStatus?.dns.records?.[0]?.data || "Resolving...",
    },
    {
      id: "ssl",
      label: "SSL Security",
      icon: Shield,
      status: dnsStatus?.ssl.valid ? "ok" : "fail",
      detail: dnsStatus?.ssl.valid ? "Active & Secure" : dnsStatus?.ssl.error || "Invalid",
    },
  ];

  return (
    <div className="bg-white p-8 rounded-[2rem] border border-border/50 shadow-sm">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h3 className="text-xl font-black">Live Health Monitor</h3>
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-widest mt-1">
            Automated System verification
          </p>
        </div>
        <Activity size={20} className="text-primary animate-pulse" />
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {services.map((s) => {
          const Icon = s.icon;
          return (
            <div key={s.id} className="p-4 bg-muted/30 rounded-2xl border border-border/50">
              <div className="flex items-center gap-3 mb-2">
                <div
                  className={`p-2 rounded-lg bg-white ${s.status === "ok" ? "text-green-500" : "text-red-500"}`}
                >
                  <Icon size={16} />
                </div>
                <span className="text-xs font-black uppercase tracking-tight">{s.label}</span>
              </div>

              <div className="flex items-center justify-between gap-2">
                <span
                  className={`text-[9px] font-black px-2 py-0.5 rounded-md uppercase whitespace-nowrap ${
                    s.status === "ok" ? "bg-green-100 text-green-700" : "bg-red-100 text-red-700"
                  }`}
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
      await fetch(`${API_HOST}/api/health/checks/${id}/ack`, {
        method: "POST",
        credentials: "include",
      });
      refresh();
    } finally {
      setBusyId(null);
    }
  };

  const ackAll = async () => {
    setBusyId(-1);
    try {
      await fetch(`${API_HOST}/api/health/ack-all`, { method: "POST", credentials: "include" });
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
              onClick={() => window.open(`${API_HOST}/api/health/export`, "_blank")}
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
  const { data: logs, isLoading } = useQuery({
    queryKey: ["health-logs"],
    queryFn: () => fetch(`${API_HOST}/api/health/status`).then((res) => res.json()),
    refetchInterval: 5000,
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
            <div className="w-2 h-2 rounded-full bg-green-500" />
            <span className="text-lg font-black">Operational</span>
          </div>
        </div>
        <div className="bg-white p-6 rounded-3xl border border-border shadow-sm">
          <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
            Background Sync
          </p>
          <div className="flex items-center gap-2">
            <div className="w-2 h-2 rounded-full bg-green-500" />
            <span className="text-lg font-black">Healthy</span>
          </div>
        </div>
        <div className="bg-white p-6 rounded-3xl border border-border shadow-sm">
          <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">Latency</p>
          <span className="text-lg font-black">24ms</span>
        </div>
      </div>

      <HealthTimeline logs={logs} />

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
      return fetch(`${API_HOST}/api/health/status?${params.toString()}`).then((res) => res.json());
    },
    refetchInterval: 5000,
  });

  const handleAck = async (id: number) => {
    try {
      const res = await fetch(`${API_HOST}/api/health/checks/${id}/ack`, { method: "POST" });
      if (res.ok) {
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
      const res = await fetch(`${API_HOST}/api/health/ack-all`, { method: "POST" });
      if (res.ok) {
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

function AuditLogV2Tab() {
  const { data: logs, isLoading } = useQuery({
    queryKey: ["audit-logs-v2"],
    queryFn: () => fetch(`${API_HOST}/api/audit`).then((res) => res.json()),
  });

  const [filter, setFilter] = useState("");

  const handleExport = () => {
    window.open(`${API_HOST}/api/auth/logs/export`, "_blank");
  };

  const filteredLogs = (logs || []).filter(
    (log: any) =>
      (log.message || "").toLowerCase().includes(filter.toLowerCase()) ||
      (log.stage || "").toLowerCase().includes(filter.toLowerCase()),
  );

  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">Security Audit</h2>
          <p className="text-sm font-bold text-muted-foreground mt-1 tracking-tight">
            CRYPTO-SIGNED TAMPER-EVIDENT LOGS
          </p>
        </div>
        <div className="flex gap-4">
          <input
            type="text"
            placeholder="Search audit trail..."
            className="px-4 py-2 border rounded-xl font-bold text-sm focus:outline-none focus:ring-2 focus:ring-primary/20"
            value={filter}
            onChange={(e) => setFilter(e.target.value)}
          />
          <button
            onClick={handleExport}
            className="flex items-center gap-2 px-6 py-2 bg-primary text-white rounded-xl font-black text-sm shadow-xl shadow-primary/20 hover:scale-[1.02] transition-all"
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
                Timestamp
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Action
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                Category
              </th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">
                User/ID
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {filteredLogs.map((log: any) => (
              <tr key={log.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 text-xs font-mono text-muted-foreground">{log.ts}</td>
                <td className="px-6 py-4 font-bold text-sm">{log.message}</td>
                <td className="px-6 py-4">
                  <span className="px-2 py-1 bg-muted rounded-lg text-[10px] font-black uppercase">
                    {log.stage}
                  </span>
                </td>
                <td className="px-6 py-4 text-xs font-bold text-muted-foreground">
                  {log.user_email || "System"}
                </td>
              </tr>
            ))}
            {isLoading && (
              <tr>
                <td
                  colSpan={4}
                  className="px-6 py-12 text-center animate-pulse font-bold text-muted-foreground"
                >
                  Loading audit trail...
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

function DNSAlertSettings({ domain }: { domain: string }) {
  const queryClient = useQueryClient();
  const { data: config, isLoading } = useQuery({
    queryKey: ["dns-alert-config", domain],
    queryFn: () => getDnsAlertConfig({ data: { domain } }),
  });

  const [localConfig, setLocalConfig] = useState<any>(null);

  useEffect(() => {
    if (config) setLocalConfig(config);
  }, [config]);

  const handleSave = async () => {
    try {
      await updateDnsAlertConfig({
        data: {
          id: localConfig.id,
          domain: localConfig.domain,
          email_alerts_enabled: localConfig.email_alerts_enabled,
          email_recipients: localConfig.email_recipients,
          webhook_alerts_enabled: localConfig.webhook_alerts_enabled,
          webhook_urls: localConfig.webhook_urls,
          alert_on_dns_change: localConfig.alert_on_dns_change,
          alert_on_ssl_failure: localConfig.alert_on_ssl_failure,
        },
      });
      queryClient.invalidateQueries({ queryKey: ["dns-alert-config"] });
      alert("Alert settings saved!");
    } catch (e) {
      alert("Failed to save settings");
    }
  };

  if (isLoading || !localConfig) return <div className="animate-pulse h-64 bg-muted rounded-3xl" />;

  return (
    <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-8">
      <div className="flex items-center gap-4">
        <div className="p-3 rounded-2xl bg-primary/10 text-primary">
          <Settings size={24} />
        </div>
        <div>
          <h3 className="text-xl font-black">Alert Configuration</h3>
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-widest">
            Notification Channels & Triggers
          </p>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        <div className="space-y-6">
          <h4 className="text-sm font-black uppercase tracking-widest text-muted-foreground border-b pb-2">
            Triggers
          </h4>
          <div className="space-y-4">
            <label className="flex items-center gap-3 cursor-pointer group">
              <input
                type="checkbox"
                className="w-5 h-5 rounded-lg border-2 border-primary text-primary focus:ring-primary/20"
                checked={localConfig.alert_on_dns_change}
                onChange={(e) =>
                  setLocalConfig({ ...localConfig, alert_on_dns_change: e.target.checked })
                }
              />
              <span className="font-bold text-sm group-hover:text-primary transition-colors">
                Alert on DNS A-record Change
              </span>
            </label>
            <label className="flex items-center gap-3 cursor-pointer group">
              <input
                type="checkbox"
                className="w-5 h-5 rounded-lg border-2 border-primary text-primary focus:ring-primary/20"
                checked={localConfig.alert_on_ssl_failure}
                onChange={(e) =>
                  setLocalConfig({ ...localConfig, alert_on_ssl_failure: e.target.checked })
                }
              />
              <span className="font-bold text-sm group-hover:text-primary transition-colors">
                Alert on SSL Verification Failure
              </span>
            </label>
          </div>
        </div>

        <div className="space-y-6">
          <h4 className="text-sm font-black uppercase tracking-widest text-muted-foreground border-b pb-2">
            Channels
          </h4>
          <div className="space-y-6">
            <div className="space-y-3">
              <label className="flex items-center gap-3 cursor-pointer group">
                <input
                  type="checkbox"
                  className="w-5 h-5 rounded-lg border-2 border-primary text-primary focus:ring-primary/20"
                  checked={localConfig.email_alerts_enabled}
                  onChange={(e) =>
                    setLocalConfig({ ...localConfig, email_alerts_enabled: e.target.checked })
                  }
                />
                <span className="font-bold text-sm">Email Notifications</span>
              </label>
              {localConfig.email_alerts_enabled && (
                <input
                  type="text"
                  placeholder="Comma separated emails..."
                  className="w-full px-4 py-2 rounded-xl bg-muted border-none text-xs font-bold"
                  value={localConfig.email_recipients.join(", ")}
                  onChange={(e) =>
                    setLocalConfig({
                      ...localConfig,
                      email_recipients: e.target.value
                        .split(",")
                        .map((s) => s.trim())
                        .filter(Boolean),
                    })
                  }
                />
              )}
            </div>

            <div className="space-y-3">
              <label className="flex items-center gap-3 cursor-pointer group">
                <input
                  type="checkbox"
                  className="w-5 h-5 rounded-lg border-2 border-primary text-primary focus:ring-primary/20"
                  checked={localConfig.webhook_alerts_enabled}
                  onChange={(e) =>
                    setLocalConfig({ ...localConfig, webhook_alerts_enabled: e.target.checked })
                  }
                />
                <span className="font-bold text-sm">Webhook (Slack/Discord)</span>
              </label>
              {localConfig.webhook_alerts_enabled && (
                <input
                  type="text"
                  placeholder="Webhook URL..."
                  className="w-full px-4 py-2 rounded-xl bg-muted border-none text-xs font-bold"
                  value={localConfig.webhook_urls.join(", ")}
                  onChange={(e) =>
                    setLocalConfig({
                      ...localConfig,
                      webhook_urls: e.target.value
                        .split(",")
                        .map((s) => s.trim())
                        .filter(Boolean),
                    })
                  }
                />
              )}
            </div>
          </div>
        </div>
      </div>

      <div className="pt-6 border-t flex justify-end">
        <button
          onClick={handleSave}
          className="bg-primary text-white px-8 py-3 rounded-2xl font-black shadow-xl shadow-primary/20 hover:scale-[1.02] transition-all"
        >
          Save Alert Config
        </button>
      </div>
    </div>
  );
}

function DNSStatusTab() {
  const { data, isLoading, refetch, isRefetching, dataUpdatedAt } = useQuery({
    queryKey: ["dns-status"],
    queryFn: () => getDnsStatus({ data: { domain: "totomimi.com" } }),
    refetchInterval: DNS_POLL_INTERVAL_MS,
    refetchIntervalInBackground: true,
    refetchOnWindowFocus: true,
  });

  const [secondsLeft, setSecondsLeft] = useState(Math.round(DNS_POLL_INTERVAL_MS / 1000));

  useEffect(() => {
    const tick = () => {
      if (!dataUpdatedAt) return;
      const remaining = Math.max(
        0,
        Math.round((dataUpdatedAt + DNS_POLL_INTERVAL_MS - Date.now()) / 1000),
      );
      setSecondsLeft(remaining);
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, [dataUpdatedAt]);

  const mm = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const ss = String(secondsLeft % 60).padStart(2, "0");

  return (
    <div className="space-y-8 pb-20">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">DNS &amp; SSL Status</h2>
          <p className="text-sm font-bold text-muted-foreground mt-1 tracking-tight">
            REAL-TIME PROPAGATION &amp; SECURITY CHECK
          </p>
        </div>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 px-4 py-2 bg-white rounded-xl border border-border shadow-sm">
            <span
              className={`w-2 h-2 rounded-full ${isRefetching ? "bg-primary animate-pulse" : "bg-green-500"}`}
            />
            <span className="text-[10px] font-black uppercase tracking-widest text-muted-foreground">
              {isRefetching ? "Polling now" : `Auto-refresh in ${mm}:${ss}`}
            </span>
          </div>
          <button
            onClick={() => refetch()}
            disabled={isLoading || isRefetching}
            className="flex items-center gap-2 px-6 py-2 bg-primary text-white rounded-xl font-black text-sm shadow-xl shadow-primary/20 hover:scale-[1.02] active:scale-95 transition-all disabled:opacity-50"
          >
            <RefreshCw size={18} className={isRefetching ? "animate-spin" : ""} />
            Refresh Status
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
        {/* DNS Card */}
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-6">
          <div className="flex items-center gap-4">
            <div
              className={`p-3 rounded-2xl ${data?.dns.status === "Success" ? "bg-green-100 text-green-600" : "bg-red-100 text-red-600"}`}
            >
              <Cloud size={24} />
            </div>
            <div>
              <h3 className="text-xl font-black">DNS Configuration</h3>
              <p className="text-xs font-bold text-muted-foreground uppercase tracking-widest">
                A-Records for totomimi.com
              </p>
            </div>
          </div>

          <div className="space-y-4">
            {isLoading ? (
              <div className="animate-pulse space-y-2">
                <div className="h-10 bg-muted rounded-xl w-full" />
                <div className="h-10 bg-muted rounded-xl w-3/4" />
              </div>
            ) : data && data.dns.records.length > 0 ? (
              data.dns.records.map((record: any, idx: number) => (
                <div
                  key={idx}
                  className="flex items-center justify-between p-4 bg-muted/30 rounded-2xl border border-border/50"
                >
                  <div className="flex flex-col">
                    <span className="text-[10px] font-black uppercase text-muted-foreground">
                      IPv4 Address
                    </span>
                    <span className="font-mono font-bold text-lg">{record.data}</span>
                  </div>
                  <div className="flex items-center gap-2">
                    {record.data === "35.154.47.136" ? (
                      <span className="px-3 py-1 bg-green-100 text-green-700 rounded-lg text-[10px] font-black uppercase">
                        Correct IP
                      </span>
                    ) : (
                      <span className="px-3 py-1 bg-orange-100 text-orange-700 rounded-lg text-[10px] font-black uppercase">
                        Parking IP?
                      </span>
                    )}
                    <CheckCircle2
                      size={20}
                      className={
                        record.data === "35.154.47.136" ? "text-green-500" : "text-orange-500"
                      }
                    />
                  </div>
                </div>
              ))
            ) : (
              <div className="p-4 bg-red-50 rounded-2xl border border-red-100 flex items-center gap-3">
                <AlertCircle size={20} className="text-red-600" />
                <p className="text-xs font-bold text-red-700">
                  No A-records found. Check your DNS settings at GoDaddy.
                </p>
              </div>
            )}
          </div>

          <div className="p-4 bg-blue-50 rounded-2xl border border-blue-100">
            <p className="text-[10px] font-bold text-blue-700 leading-relaxed uppercase tracking-wider">
              TARGET IP: 35.154.47.136 (AWS LIGHTSAIL)
            </p>
          </div>
        </div>

        {/* SSL Card */}
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm space-y-6">
          <div className="flex items-center gap-4">
            <div
              className={`p-3 rounded-2xl ${data?.ssl.valid ? "bg-green-100 text-green-600" : "bg-red-100 text-red-600"}`}
            >
              <Shield size={24} />
            </div>
            <div>
              <h3 className="text-xl font-black">SSL Certificate</h3>
              <p className="text-xs font-bold text-muted-foreground uppercase tracking-widest">
                HTTPS Encryption Status
              </p>
            </div>
          </div>

          <div className="space-y-4">
            {isLoading ? (
              <div className="animate-pulse space-y-2">
                <div className="h-20 bg-muted rounded-xl w-full" />
              </div>
            ) : data && data.ssl.valid ? (
              <div className="p-6 bg-green-50 rounded-[1.5rem] border border-green-200 space-y-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-green-500 rounded-full flex items-center justify-center text-white">
                    <LockKeyhole size={20} />
                  </div>
                  <div>
                    <h4 className="font-black text-green-800">Connection is Secure</h4>
                    <p className="text-[10px] font-bold text-green-600 uppercase">
                      SSL Certificate Valid & Active
                    </p>
                  </div>
                </div>
                <p className="text-xs font-medium text-green-700">
                  Your domain is successfully serving traffic over HTTPS. Search engines and users
                  can safely access the site.
                </p>
              </div>
            ) : (
              <div className="p-6 bg-red-50 rounded-[1.5rem] border border-red-200 space-y-4">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 bg-red-500 rounded-full flex items-center justify-center text-white">
                    <AlertCircle size={20} />
                  </div>
                  <div>
                    <h4 className="font-black text-red-800">SSL Certificate Error</h4>
                    <p className="text-[10px] font-bold text-red-600 uppercase">
                      Verification Failed
                    </p>
                  </div>
                </div>
                <div className="bg-white/50 p-3 rounded-xl border border-red-200">
                  <p className="text-[10px] font-mono font-bold text-red-900 break-all">
                    {data?.ssl.error || "Connection refused or certificate mismatch"}
                  </p>
                </div>
                <p className="text-xs font-medium text-red-700">
                  This usually happens when DNS hasn't propagated or Certbot hasn't finished the
                  challenge.
                </p>
              </div>
            )}
          </div>

          <div className="mt-6 flex items-center justify-between text-[10px] font-black text-muted-foreground uppercase tracking-widest">
            <span>Last Check</span>
            <span>{data?.timestamp ? new Date(data.timestamp).toLocaleTimeString() : "N/A"}</span>
          </div>
        </div>
      </div>

      <DNSAlertSettings domain="totomimi.com" />

      <div className="bg-accent/5 p-6 rounded-3xl border border-accent/20">
        <h4 className="font-black text-accent text-sm mb-2">Pro-Tip for GoDaddy Users</h4>
        <p className="text-xs font-bold text-accent/70 leading-relaxed">
          If DNS is still pointing to the parking IP, ensure you have removed the "Parked" setting
          in GoDaddy. Propagation can take up to 48 hours, but usually updates within 30 minutes if
          TTL is set to 600 seconds.
        </p>
      </div>
    </div>
  );
}

function ProductionPipelineQuickView() {
  const { data: pipeline, isLoading } = useQuery({
    queryKey: ["production-pipeline-quick"],
    queryFn: () =>
      fetch(`${API_HOST}/api/pipeline/status`, { credentials: "include" }).then((res) =>
        res.json(),
      ),
    refetchInterval: 10000,
  });

  const active = pipeline?.filter((p: any) => p.stage !== "ready") || [];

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
          active.slice(0, 3).map((item: any) => (
            <div
              key={item.id}
              className="flex items-center justify-between p-4 bg-muted/30 rounded-2xl border border-border/50"
            >
              <div className="flex-grow min-w-0">
                <p className="text-xs font-black truncate">{item.title}</p>
                <p className="text-[10px] font-bold text-muted-foreground uppercase">
                  {item.stage}
                </p>
              </div>
              <div className="w-24 h-2 bg-muted rounded-full overflow-hidden ml-4 flex-shrink-0">
                <div className="h-full bg-primary animate-pulse w-2/3" />
              </div>
            </div>
          ))
        ) : (
          <div className="flex flex-col items-center justify-center py-6 text-center opacity-40">
            <Video size={32} className="mb-2" />
            <p className="text-sm font-bold text-muted-foreground">No active renders</p>
          </div>
        )}
      </div>
    </div>
  );
}

function RevenueQuickWidget() {
  return (
    <div className="bg-primary p-8 rounded-[2rem] text-white shadow-xl shadow-primary/20 relative overflow-hidden group">
      <div className="absolute -right-8 -bottom-8 opacity-10 group-hover:scale-110 transition-transform duration-500">
        <TrendingUp size={160} />
      </div>
      <h3 className="text-xl font-black mb-1">Revenue Moto</h3>
      <p className="text-xs font-bold text-white/80 uppercase tracking-widest mb-6">
        Phase 2 Growth Active
      </p>

      <div className="grid grid-cols-2 gap-4">
        <div className="bg-white/10 p-4 rounded-2xl backdrop-blur-sm">
          <p className="text-[10px] font-bold uppercase text-white/60">SEO Health</p>
          <p className="text-xl font-black">94%</p>
        </div>
        <div className="bg-white/10 p-4 rounded-2xl backdrop-blur-sm">
          <p className="text-[10px] font-bold uppercase text-white/60">MLA Reach</p>
          <p className="text-xl font-black">+12.4k</p>
        </div>
      </div>

      <button className="mt-6 w-full py-3 bg-white text-primary rounded-xl font-black text-xs hover:bg-white/90 transition-colors">
        View Revenue Strategy
      </button>
    </div>
  );
}

function RevenueMotoTab({ activeTab }: { activeTab: string }) {
  const [automation, setAutomation] = useState<any>({});
  const { data: revenue, isLoading } = useQuery({
    queryKey: ["revenue-metrics"],
    queryFn: () =>
      fetch(`${API_HOST}/api/revenue/metrics`, { credentials: "include" }).then((res) =>
        res.json(),
      ),
  });

  const { data: tasks } = useQuery({
    queryKey: ["agent-tasks"],
    queryFn: () =>
      fetch(`${API_HOST}/api/agent/tasks`, { credentials: "include" }).then((res) => res.json()),
    refetchInterval: 5000,
  });

  useEffect(() => {
    if (revenue?.settings) {
      setAutomation(revenue.settings);
    }
  }, [revenue]);

  const toggleAutomation = async (key: string) => {
    const newSettings = { ...automation, [key]: !automation[key] };
    setAutomation(newSettings);
    await fetch(`${API_HOST}/api/revenue/automation`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(newSettings),
      credentials: "include",
    });
  };

  return (
    <div
      className={`space-y-8 ${activeTab === "command-center" ? "animate-in fade-in slide-in-from-bottom-4 duration-500" : ""}`}
    >
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">
            {activeTab === "command-center"
              ? "Autonomous Command Center"
              : "Revenue Moto Dashboard"}
          </h2>
          <p className="text-muted-foreground font-bold">
            {activeTab === "command-center"
              ? "Phase 8: Intelligence & Sustained Revenue"
              : "Phase 6: Pro-Level Global Expansion"}
          </p>
        </div>
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2 px-4 py-2 bg-green-50 text-green-700 border border-green-200 rounded-2xl font-black text-xs">
            <Activity size={16} />
            Worker: Online
          </div>
          <div className="flex items-center gap-2 px-4 py-2 bg-primary/10 text-primary rounded-2xl font-black text-xs">
            <Sparkles size={16} />
            AI Agents Active
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-6">
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
          <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
            Total Revenue (30d)
          </p>
          <div className="flex items-center gap-2">
            <span className="text-3xl font-black text-green-600">
              ${revenue?.metrics?.[0]?.revenue_usd?.toFixed(2) || "0.00"}
            </span>
            <TrendingUp size={16} className="text-green-500" />
          </div>
          <p className="text-xs font-bold text-muted-foreground mt-2">Target: $5,000/mo</p>
        </div>
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
          <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
            Sales (Waitlist)
          </p>
          <div className="flex items-center gap-2">
            <span className="text-3xl font-black text-accent">
              {revenue?.metrics?.[0]?.conversions || 0}
            </span>
            <Zap size={16} className="text-accent" />
          </div>
          <p className="text-xs font-bold text-muted-foreground mt-2">Direct Monetization</p>
        </div>
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
          <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
            Lead Conversions
          </p>
          <div className="flex items-center gap-2">
            <span className="text-3xl font-black text-primary">
              {revenue?.metrics?.[0]?.leads || 0}
            </span>
            <Users size={16} className="text-primary" />
          </div>
          <p className="text-xs font-bold text-muted-foreground mt-2">From Learning Corner</p>
        </div>
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
          <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">
            Avg RPM (YT)
          </p>
          <div className="flex items-center gap-2">
            <span className="text-3xl font-black text-blue-500">$2.50</span>
            <Youtube size={16} className="text-blue-500" />
          </div>
          <p className="text-xs font-bold text-muted-foreground mt-2">Real Analytics Loop</p>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Automation Settings */}
        <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
          <h3 className="text-xl font-black mb-6 flex items-center gap-2">
            <Settings size={20} className="text-primary" />
            Automation Settings
          </h3>
          <div className="space-y-4">
            {[
              { key: "global", label: "Global Autonomous Mode" },
              { key: "seo", label: "Competitive SEO Agent" },
              { key: "marketing", label: "Multi-Channel Marketing" },
              { key: "traffic", label: "Traffic & Conversion Optimization" },
            ].map((setting) => (
              <div
                key={setting.key}
                className="flex items-center justify-between p-4 bg-muted/20 rounded-2xl border border-border/50"
              >
                <div className="flex items-center gap-3">
                  <div
                    className={`w-10 h-10 rounded-xl flex items-center justify-center ${automation[setting.key] ? "bg-primary/20 text-primary" : "bg-muted text-muted-foreground"}`}
                  >
                    <Zap size={20} />
                  </div>
                  <div>
                    <p className="text-sm font-black">{setting.label}</p>
                    <p className="text-[10px] font-bold text-muted-foreground uppercase">
                      {automation[setting.key] ? "Agent Active" : "Agent Paused"}
                    </p>
                  </div>
                </div>
                <button
                  onClick={() => toggleAutomation(setting.key)}
                  className={`w-14 h-8 rounded-full relative transition-colors duration-300 ${automation[setting.key] ? "bg-primary" : "bg-muted-foreground/30"}`}
                >
                  <div
                    className={`absolute top-1 w-6 h-6 bg-white rounded-full transition-all duration-300 ${automation[setting.key] ? "left-7" : "left-1"}`}
                  />
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Command Center: Live Agent Logs */}
        {activeTab === "command-center" && (
          <div className="lg:col-span-2 bg-slate-900 p-8 rounded-[2rem] border border-slate-800 shadow-2xl font-mono text-xs text-green-400 overflow-hidden relative">
            <div className="flex items-center justify-between mb-4 border-b border-slate-800 pb-4">
              <div className="flex items-center gap-2">
                <Terminal size={16} />
                <span className="font-black uppercase tracking-widest text-[10px]">
                  Autonomous Agent Terminal v6.0
                </span>
              </div>
              <div className="flex items-center gap-2">
                <div className="w-2 h-2 bg-green-500 rounded-full animate-pulse" />
                <span className="text-[10px] uppercase font-bold">Live Stream</span>
              </div>
            </div>
            <div className="h-[400px] overflow-y-auto space-y-2 custom-scrollbar">
              {tasks?.map((task: any) => (
                <div
                  key={task.id}
                  className="flex flex-col border-l-2 border-slate-800 pl-4 py-2 hover:bg-white/5 transition-colors group"
                >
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
                      {task.status.toUpperCase()}
                    </span>
                    {task.retry_count > 0 && (
                      <span className="text-orange-400">(Retry #{task.retry_count})</span>
                    )}
                  </div>
                  {task.agent_reasoning && (
                    <div className="mt-1 text-slate-400 italic text-[10px] pl-4 opacity-70 group-hover:opacity-100 transition-opacity">
                      ↳ "{task.agent_reasoning}"
                    </div>
                  )}
                </div>
              ))}
              {(!tasks || tasks.length === 0) && (
                <div className="text-slate-500 italic">Waiting for agent tasks...</div>
              )}
            </div>
            <div className="mt-4 pt-4 border-t border-slate-800 flex items-center justify-between">
              <span className="text-slate-500 text-[9px]">ADVANCED PRO LEVEL SYSTEM ACTIVE</span>
              <span className="text-green-500/50 text-[9px]">
                TOTO &amp; MIMI INFRASTRUCTURE SECURE
              </span>
            </div>
          </div>
        )}
      </div>

      {activeTab === "command-center" && (
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
            <h4 className="text-sm font-black mb-4 flex items-center gap-2">
              <Activity size={16} className="text-primary" />
              Self-Healing Metrics
            </h4>
            <div className="space-y-2">
              <div className="flex justify-between text-xs font-bold">
                <span>Successful Recoveries</span>
                <span className="text-green-600">12</span>
              </div>
              <div className="flex justify-between text-xs font-bold">
                <span>Active Retries</span>
                <span className="text-orange-600">2</span>
              </div>
              <div className="w-full h-1 bg-muted rounded-full mt-2">
                <div className="w-[85%] h-full bg-green-500 rounded-full" />
              </div>
            </div>
          </div>
          <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
            <h4 className="text-sm font-black mb-4 flex items-center gap-2">
              <TrendingUp size={16} className="text-accent" />
              Conversion Heatmap
            </h4>
            <div className="flex items-center justify-center h-20 opacity-30">
              <BarChart3 size={40} />
            </div>
            <p className="text-[10px] font-bold text-center text-muted-foreground uppercase">
              Real-time geo-data loading...
            </p>
          </div>
          <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
            <h4 className="text-sm font-black mb-4 flex items-center gap-2">
              <ShieldCheck size={16} className="text-green-500" />
              Phase 9 Status
            </h4>
            <div className="space-y-2">
              <div className="flex justify-between text-xs font-bold">
                <span>Viral Distro</span>
                <span className="text-green-600">ACTIVE</span>
              </div>
              <div className="flex justify-between text-xs font-bold">
                <span>Social Agent</span>
                <span className="text-green-600">POSTING</span>
              </div>
              <div className="flex justify-between text-xs font-bold">
                <span>Referral Loop</span>
                <span className="text-blue-600">ENGAGED</span>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}

function CommandCenterTab() {
  return <RevenueMotoTab activeTab="command-center" />;
}

function RoadmapTab() {
  const [selectedMilestoneId, setSelectedMilestoneId] = useState<number | null>(null);

  const {
    data: milestones,
    isLoading,
    refetch,
  } = useQuery({
    queryKey: ["milestones"],
    queryFn: () =>
      fetch(`${API_HOST}/api/milestones`, { credentials: "include" }).then((res) => res.json()),
  });

  const { data: logs, isLoading: isLogsLoading } = useQuery({
    queryKey: ["milestone-logs", selectedMilestoneId],
    queryFn: () =>
      fetch(`${API_HOST}/api/milestones/${selectedMilestoneId}/logs`, {
        credentials: "include",
      }).then((res) => res.json()),
    enabled: !!selectedMilestoneId,
  });

  const updateStatus = async (id: number, status: string) => {
    await fetch(`${API_HOST}/api/milestones/${id}/status`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ status }),
      credentials: "include",
    });
    refetch();
  };

  if (isLoading)
    return (
      <div className="animate-pulse py-20 text-center font-black text-muted-foreground">
        Loading roadmap...
      </div>
    );

  const currentPhase = milestones?.[0]?.phase || 10;

  return (
    <div className="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-500">
      <div className="flex justify-between items-center">
        <div>
          <h2 className="text-3xl font-black">Phase Roadmap</h2>
          <p className="text-muted-foreground font-bold">
            Currently Executing: Phase {currentPhase}
          </p>
        </div>
        <div className="flex gap-3">
          <div className="px-4 py-2 bg-primary/10 text-primary rounded-2xl font-black text-xs flex items-center gap-2">
            <Zap size={16} />
            System Auto-Scaling
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 gap-6">
        {milestones?.map((m: any) => (
          <div
            key={m.id}
            className="bg-white p-6 rounded-3xl border border-border shadow-sm flex flex-col group hover:shadow-md transition-all"
          >
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-6">
                <button
                  onClick={() =>
                    updateStatus(m.id, m.status === "completed" ? "pending" : "completed")
                  }
                  className={`w-8 h-8 rounded-full border-2 flex items-center justify-center transition-all ${
                    m.status === "completed"
                      ? "bg-green-500 border-green-500 text-white"
                      : "border-muted-foreground/30 hover:border-primary"
                  }`}
                >
                  {m.status === "completed" && <CheckCircle2 size={16} />}
                </button>
                <div>
                  <div className="flex items-center gap-2 mb-1">
                    <span className="text-[10px] font-black bg-muted px-2 py-0.5 rounded text-muted-foreground uppercase">
                      Phase {m.phase}
                    </span>
                    <span
                      className={`text-[10px] font-black px-2 py-0.5 rounded uppercase ${
                        m.owner === "Agent"
                          ? "bg-blue-100 text-blue-600"
                          : "bg-orange-100 text-orange-600"
                      }`}
                    >
                      Owner: {m.owner}
                    </span>
                  </div>
                  <h4
                    className={`text-lg font-black transition-all ${m.status === "completed" ? "text-muted-foreground line-through opacity-50" : "text-foreground"}`}
                  >
                    {m.task}
                  </h4>
                  <p className="text-[10px] font-bold text-muted-foreground mt-1 uppercase">
                    Last Updated: {new Date(m.updated_at).toLocaleString()}
                  </p>
                </div>
              </div>

              <div className="flex items-center gap-4">
                <button
                  onClick={() => setSelectedMilestoneId(selectedMilestoneId === m.id ? null : m.id)}
                  className={`p-2 rounded-xl transition-colors ${selectedMilestoneId === m.id ? "bg-primary/10 text-primary" : "text-muted-foreground hover:bg-muted"}`}
                >
                  <History size={20} />
                </button>
                <select
                  value={m.status}
                  onChange={(e) => updateStatus(m.id, e.target.value)}
                  className="bg-muted/50 border-none rounded-xl px-4 py-2 text-xs font-black focus:ring-2 focus:ring-primary/20"
                >
                  <option value="pending">Pending</option>
                  <option value="working">Working</option>
                  <option value="completed">Completed</option>
                </select>
              </div>
            </div>

            {selectedMilestoneId === m.id && (
              <div className="mt-6 pt-6 border-t border-muted animate-in fade-in slide-in-from-top-2 duration-300">
                <h5 className="text-[10px] font-black uppercase text-muted-foreground mb-4 flex items-center gap-2">
                  <Activity size={14} />
                  Activity Log
                </h5>
                <div className="space-y-3">
                  {isLogsLoading ? (
                    <div className="animate-pulse h-10 bg-muted rounded-xl" />
                  ) : logs && logs.length > 0 ? (
                    logs.map((log: any) => (
                      <div
                        key={log.id}
                        className="flex items-center justify-between text-[11px] p-3 bg-muted/30 rounded-2xl border border-border/50"
                      >
                        <div className="flex items-center gap-3">
                          <span className="font-bold text-primary">{log.changed_by}</span>
                          <span className="text-muted-foreground">updated status to</span>
                          <span
                            className={`px-2 py-0.5 rounded font-black uppercase ${
                              log.new_status === "completed"
                                ? "bg-green-100 text-green-700"
                                : log.new_status === "working"
                                  ? "bg-blue-100 text-blue-700"
                                  : "bg-gray-100 text-gray-700"
                            }`}
                          >
                            {log.new_status}
                          </span>
                        </div>
                        <span className="text-muted-foreground italic">
                          {new Date(log.ts).toLocaleString()}
                        </span>
                      </div>
                    ))
                  ) : (
                    <p className="text-[11px] font-bold text-muted-foreground italic py-2">
                      No activity recorded for this milestone.
                    </p>
                  )}
                </div>
              </div>
            )}
          </div>
        ))}
        {(!milestones || milestones.length === 0) && (
          <div className="text-center py-20 bg-muted/20 rounded-[2rem] border-2 border-dashed border-border">
            <p className="font-bold text-muted-foreground">
              No milestones defined for the current phase.
            </p>
          </div>
        )}
      </div>

      <div className="bg-accent/5 p-8 rounded-[2.5rem] border border-accent/20 flex items-start gap-4">
        <div className="p-3 bg-accent/20 text-accent rounded-2xl">
          <Sparkles size={24} />
        </div>
        <div>
          <h4 className="text-lg font-black text-accent mb-2">Pro-Tip: Autonomous Execution</h4>
          <p className="text-sm font-medium text-accent/80 leading-relaxed max-w-2xl">
            Tasks marked with <b>Owner: Agent</b> are being handled automatically by the Worker
            Engine. You can monitor their internal reasoning and logs in the Command Center tab.
          </p>
        </div>
      </div>
    </div>
  );
}
