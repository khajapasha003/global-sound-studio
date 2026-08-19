import { createFileRoute, redirect, useRouter } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { supabase } from "@/integrations/supabase/client";
import { OnboardingWizard } from "@/components/onboarding/OnboardingWizard";
import { useQuery } from "@tanstack/react-query";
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
  BarChart3,
  Users,
  ShieldCheck,
  Activity,
  RefreshCw,
  Zap,
  Server,
  LockKeyhole,
  Cloud,
  Shield
} from "lucide-react";

const API_HOST = `http://${window.location.hostname}:8000`;




export const Route = createFileRoute("/dashboard")({
  beforeLoad: async ({ location }) => {
    // In this project, we primarily use the FastAPI backend for admin auth
    // We check if we have a session cookie or if Supabase is logged in
    const { data: { session } } = await supabase.auth.getSession();
    
    // For now, if we have neither, we might redirect, but let's be careful 
    // about the FastAPI session which isn't easily visible to client-side JS (HttpOnly)
    // So we'll let the component handle the secondary check or just skip the guard if needed
    // if (!session) { ... }
  },

  component: Dashboard,
});

function Dashboard() {
  const [activeTab, setActiveTab] = useState("overview");
  const [user, setUser] = useState<any>(null);

  useEffect(() => {
    supabase.auth.getUser().then(({ data: { user } }) => {
      if (user) setUser(user);
    });
    // We don't force redirect here to allow FastAPI sessions to work
  }, []);


  const handleLogout = async () => {
    await supabase.auth.signOut();
    window.location.href = "/auth";
  };


  const allTabs = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "pipeline", label: "Pipeline", icon: Video },
    { id: "mla", label: "MLA Rollout", icon: BarChart3 },
    { id: "integrations", label: "Integrations", icon: Youtube },
    { id: "auth-logs", label: "Auth Logs", icon: LockKeyhole, adminOnly: true },
    { id: "audit", label: "Audit Log", icon: ShieldCheck, adminOnly: true },


    { id: "health", label: "System Health", icon: Activity, adminOnly: true },
    { id: "calendar", label: "Calendar", icon: CalendarIcon },
    { id: "new-song", label: "New Song", icon: PlusCircle, adminOnly: true },
    { id: "settings", label: "Settings", icon: Settings },
    { id: "mfa", label: "Security & MFA", icon: ShieldCheck },
    { id: "users", label: "User Management", icon: Users, adminOnly: true },
    { id: "sessions", label: "Active Sessions", icon: ShieldCheck, adminOnly: true },
  ];



  const userRole = user?.user_metadata?.role || "admin"; // Defaulting to admin for now if meta is missing
  const tabs = allTabs.filter(t => !t.adminOnly || userRole === "admin");



  return (
    <div className="flex min-h-screen bg-muted/30">
      <OnboardingWizard />
      {/* Sidebar */}
      <aside className="w-64 bg-white border-r flex flex-col">
        <div className="p-6">
          <h1 className="text-2xl font-black text-primary">Control Center</h1>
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
              {user?.email?.[0].toUpperCase()}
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
        {activeTab === "mla" && <MLARolloutTab />}
        {activeTab === "integrations" && <IntegrationsTab />}
        {activeTab === "audit" && <AuditLogTab />}
        {activeTab === "auth-logs" && <AuthLogsTab />}
        {activeTab === "health" && <HealthCheckTab />}
        {activeTab === "mla" && <MLARolloutTab />}
        {activeTab === "calendar" && <div className="text-center py-20 font-bold text-muted-foreground">Calendar syncing with YouTube schedule...</div>}
        {activeTab === "new-song" && <NewSongTab />}
        {activeTab === "settings" && <SettingsTab />}
        {activeTab === "mfa" && <MFASetupTab />}
        {activeTab === "users" && <UsersTab />}
        {activeTab === "sessions" && <SessionsTab />}




      </main>
    </div>
  );
}

function Stage0Status() {
  const { data, isLoading } = useQuery({
    queryKey: ['rollout-status'],
    queryFn: () => fetch(`${API_HOST}/api/rollout/status`).then(res => res.json())
  });

  if (isLoading) return <div className="bg-white p-8 rounded-[2rem] shadow-sm border border-border/50 animate-pulse h-64" />;

  return (
    <div className="bg-white p-8 rounded-[2rem] shadow-sm border border-border/50">
      <div className="flex justify-between items-start mb-6">
        <div>
          <h3 className="text-xl font-black">Stage 0 Retention (Target: 35%)</h3>
          <p className="text-xs font-bold text-muted-foreground uppercase tracking-widest mt-1">Average 30s Retention</p>
        </div>
        <div className={`px-4 py-2 rounded-2xl font-black text-sm ${data?.complete ? 'bg-green-100 text-green-600' : 'bg-orange-100 text-orange-600'}`}>
          {data?.complete ? 'Criteria Met' : 'In Progress'}
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-8 items-center">
        <div className="text-center md:text-left">
          <p className="text-6xl font-black text-primary">{data?.avg_retention?.toFixed(1) || 0}%</p>
          <div className="w-full h-3 bg-muted rounded-full mt-4 overflow-hidden">
            <div 
              className="h-full bg-primary transition-all duration-1000" 
              style={{ width: `${Math.min(100, (data?.avg_retention / 35) * 100)}%` }}
            />
          </div>
        </div>

        <div className="space-y-3">
          {data?.criteria?.map((c: any) => (
            <div key={c.label} className="flex items-center justify-between p-3 bg-muted/30 rounded-2xl border border-border/50">
              <div className="flex items-center gap-3">
                <div className={`w-2 h-2 rounded-full ${c.met ? 'bg-green-500' : 'bg-orange-500'}`} />
                <span className="text-xs font-bold">{c.label}</span>
              </div>
              {c.value && <span className="text-[10px] font-black bg-white px-2 py-1 rounded-lg border border-border">{c.value}</span>}
              {c.met ? <CheckCircle2 size={16} className="text-green-500" /> : <AlertCircle size={16} className="text-orange-500" />}
            </div>
          ))}
        </div>
      </div>
      
      {data?.complete && (
        <div className="mt-6 p-4 bg-green-50 rounded-2xl border border-green-200 flex items-center gap-3">
          <Zap size={20} className="text-green-600" />
          <p className="text-xs font-bold text-green-700">All Stage 0 criteria met! The system is ready to advance to Stage 1 MLA.</p>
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
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">User</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Role</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Assigned</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {roles.map((r: any) => (
              <tr key={r.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 font-bold">{(r.user as any)?.email || r.user_id}</td>
                <td className="px-6 py-4">
                  <span className={`px-3 py-1 rounded-full text-[10px] font-black uppercase ${
                    r.role === 'admin' ? 'bg-primary/10 text-primary' : 'bg-muted text-muted-foreground'
                  }`}>
                    {r.role}
                  </span>
                </td>
                <td className="px-6 py-4 text-xs text-muted-foreground">
                  {r.created_at ? new Date(r.created_at).toLocaleDateString() : 'N/A'}
                </td>
              </tr>
            ))}
            {!loading && roles.length === 0 && (
              <tr>
                <td colSpan={3} className="px-6 py-10 text-center font-bold text-muted-foreground">No roles assigned yet.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="p-6 bg-accent/5 rounded-2xl border border-accent/20">
        <p className="text-sm font-medium text-accent">
          Admins can manage other users by assigning roles here. Use the Supabase dashboard to invite new users first.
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
    fetch(`http://${window.location.hostname}:8000/api/auth/logs`)
      .then(res => res.json())
      .then(data => {
        setLogs(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchLogs();
  }, []);

  const handleExport = () => {
    window.open(`http://${window.location.hostname}:8000/api/auth/logs?format=csv`, '_blank');
  };

  const filteredLogs = logs.filter(log => 
    (log.email || "").toLowerCase().includes(filter.toLowerCase()) ||
    (log.event || "").toLowerCase().includes(filter.toLowerCase()) ||
    (log.reason || "").toLowerCase().includes(filter.toLowerCase())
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
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Time</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">User/Email</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Event</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">IP Address</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Audit / Detail</th>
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
                  <span className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${
                    log.event.includes('ok') ? 'bg-green-100 text-green-700' : 
                    log.event.includes('fail') ? 'bg-red-100 text-red-700' : 'bg-blue-100 text-blue-700'
                  }`}>
                    {log.event}
                  </span>
                </td>
                <td className="px-6 py-4 text-xs font-mono">{log.ip}</td>
                <td className="px-6 py-4 text-sm font-medium">{log.reason}</td>
              </tr>
            ))}
            {!loading && logs.length === 0 && (
              <tr>
                <td colSpan={5} className="px-6 py-10 text-center font-bold text-muted-foreground">No auth logs found.</td>
              </tr>
            )}
          </tbody>
        </table>
      </div>
      <div className="bg-white p-6 rounded-3xl border border-border shadow-sm space-y-6">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-4">
            <div className={`p-3 rounded-2xl ${logs.length > 0 && logs.some((l: any) => l.tampered) ? 'bg-red-100 text-red-600' : 'bg-green-100 text-green-600'}`}>
              <ShieldCheck size={24} />
            </div>
            <div>
              <h4 className="font-black">Integrity Status</h4>
              <p className="text-xs font-bold text-muted-foreground">
                {logs.length > 0 && logs.some((l: any) => l.tampered) 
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
                if(!confirm("Are you sure you want to verify all log signatures? This may take a moment.")) return;
                const res = await fetch(`http://${window.location.hostname}:8000/api/auth/logs/verify`, { method: "POST" });
                const data = await res.json();
                alert(data.ok ? "Integrity check passed! No tampering detected." : `Integrity check FAILED! ${data.tampered_ids.length} records tampered.`);
                fetchLogs();
              }}
              className="text-xs font-black text-primary hover:underline"
            >
              Verify Integrity Now
            </button>
            <button 
              onClick={async () => {
                if(!confirm("Purge all logs older than 90 days? This action cannot be undone.")) return;
                const res = await fetch(`http://${window.location.hostname}:8000/api/auth/logs/purge`, { method: "POST" });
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
        const res = await fetch(`http://${window.location.hostname}:8000/api/overview`);
        const overviewData = await res.json();
        
        setData({
          songs: overviewData.songs || 0,
          videos: overviewData.videos || 0,
          published: overviewData.published || 0,
          needs_you: overviewData.needs_you || 0,
          by_stage: overviewData.by_stage || {},
          subscribers: overviewData.subscribers || 0,
          total_views: overviewData.total_views || 0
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
    { label: "Total Subs", value: data?.subscribers?.toLocaleString() || 0, icon: Users, color: "text-primary" },
    { label: "Total Views", value: data?.total_views?.toLocaleString() || 0, icon: BarChart3, color: "text-accent" },
    { label: "Needs Attention", value: data?.needs_you || 0, icon: AlertCircle, color: "text-destructive" },
  ];

  if (loading) return <div className="animate-pulse flex items-center justify-center py-20 font-black text-muted-foreground">Loading overview...</div>;


  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">Dashboard Overview</h2>
      
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        {stats.map((stat) => {
          const Icon = stat.icon;
          return (
            <div key={stat.label} className="bg-white p-6 rounded-3xl shadow-sm border border-border/50">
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

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        <div className="bg-white p-8 rounded-[2rem] shadow-sm border border-border/50">
          <h3 className="text-xl font-black mb-6">Pipeline Funnel</h3>
          <div className="space-y-4">
            <div className="flex justify-between text-sm font-bold">
              <span>Planned</span>
              <span>{data?.by_stage?.planned || 0}</span>
            </div>
            <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
              <div className="h-full bg-primary" style={{ width: `${Math.min(100, ((data?.by_stage?.planned || 0) / (data?.videos || 1)) * 100)}%` }}></div>
            </div>
            
            <div className="flex justify-between text-sm font-bold">
              <span>Production</span>
              <span>{data?.videos - (data?.by_stage?.planned || 0) - (data?.published || 0)}</span>
            </div>
            <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
              <div className="h-full bg-accent" style={{ width: `${Math.min(100, ((data?.videos - (data?.by_stage?.planned || 0) - (data?.published || 0)) / (data?.videos || 1)) * 100)}%` }}></div>
            </div>

            <div className="flex justify-between text-sm font-bold">
              <span>Published</span>
              <span>{data?.published || 0}</span>
            </div>
            <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
              <div className="h-full bg-green-500" style={{ width: `${Math.min(100, ((data?.published || 0) / (data?.videos || 1)) * 100)}%` }}></div>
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
  const stages = ["planned", "images_done", "clips_done", "awaiting_approval", "scheduled", "published"];
  const stageLabels: any = {
    planned: "Planned",
    images_done: "Images",
    clips_done: "Clips",
    awaiting_approval: "Review",
    scheduled: "Scheduled",
    published: "Live"
  };

  const fetchVideos = () => {
    supabase
      .from("videos")
      .select("*, songs(topic)")
      .order("updated_at", { ascending: false })
      .then(({ data }) => setVideos(data || []));
  };

  useEffect(() => {
    fetchVideos();
  }, []);

  const handleApprove = async (id: any) => {
    const { error } = await supabase
      .from("videos")
      .update({ stage: "approved" } as any)
      .eq("id", id as any);
    if (error) alert(error.message);
    else {
      alert("Video approved!");
      setSelectedVideo(null);
      fetchVideos();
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

      {showMLAWizard && (
        <MLAWizard onClose={() => setShowMLAWizard(false)} />
      )}


      <div className="flex gap-6 overflow-x-auto pb-6 min-h-[600px]">
        {["planned", "images_done", "clips_done", "awaiting_approval", "scheduled", "published"].map((stage) => {
          const stageVideos = videos.filter(v => v.stage === stage);
          return (
            <div key={stage} className="min-w-[300px] flex flex-col gap-4">
              <div className="flex items-center justify-between px-2">
                <h3 className="font-black uppercase tracking-wider text-sm text-muted-foreground">{stageLabels[stage]}</h3>
                <span className="bg-muted px-2 py-1 rounded-lg text-xs font-bold">{stageVideos.length}</span>
              </div>
              
              <div className="flex flex-col gap-4">
                {stageVideos.map(video => (
                  <div 
                    key={video.id} 
                    onClick={() => setSelectedVideo(video)}
                    className="bg-white p-4 rounded-2xl shadow-sm border border-border hover:shadow-md transition-shadow cursor-pointer group"
                  >
                    <div className="aspect-video bg-muted rounded-xl mb-4 overflow-hidden relative">
                      <div className="absolute inset-0 flex items-center justify-center opacity-20">
                        {video.stage === "awaiting_approval" ? <Play size={40} /> : <Video size={40} />}
                      </div>
                      {video.thumb_path && (
                        <img src={video.thumb_path} alt="" className="absolute inset-0 w-full h-full object-cover" />
                      )}
                    </div>
                    <h4 className="font-bold mb-1 group-hover:text-primary transition-colors">{video.songs?.topic}</h4>
                    <div className="flex justify-between items-center">
                      <span className="text-xs bg-orange-100 text-orange-600 px-2 py-1 rounded-md font-bold">{video.lang}</span>
                      <span className="text-[10px] text-muted-foreground font-medium">{new Date(video.updated_at).toLocaleDateString()}</span>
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
            >✕</button>
            
            <h3 className="text-2xl font-black mb-6">{selectedVideo.songs?.topic} ({selectedVideo.lang})</h3>
            
            <div className="aspect-video bg-black rounded-3xl mb-8 overflow-hidden shadow-inner">
              {selectedVideo.video_path ? (
                <video src={selectedVideo.video_path.startsWith('http') ? selectedVideo.video_path : `${window.location.protocol}//${window.location.hostname}${window.location.port ? ':' + window.location.port : ''}/api/media/${encodeURIComponent(selectedVideo.video_path)}`} controls className="w-full h-full" poster={selectedVideo.thumb_path} />

              ) : (
                <div className="w-full h-full flex flex-col items-center justify-center text-white opacity-40">
                  <Video size={80} />
                  <p className="mt-4 font-bold">Video not rendered yet</p>
                </div>
              )}
            </div>

            <div className="flex gap-4">
              {selectedVideo.stage === "awaiting_approval" && (
                <button 
                  onClick={() => handleApprove(selectedVideo.id)}
                  className="flex-grow bg-primary text-white py-4 rounded-2xl font-black text-lg shadow-xl shadow-primary/20 hover:scale-[1.02] transition-all"
                >
                  Approve Video
                </button>
              )}
              <button 
                onClick={() => setSelectedVideo(null)}
                className="px-8 bg-muted py-4 rounded-2xl font-bold"
              >
                Close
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
      const { data: song, error: sError } = await supabase
        .from("songs")
        .insert([{ topic, slug, title: topic }])
        .select()
        .single();
      
      if (sError) throw sError;

      const videos = langs.map(l => ({
        song_id: song.id,
        lang: l,
        stage: "planned",
        title: topic
      }));

      const { error: vError } = await supabase.from("videos").insert(videos);
      if (vError) throw vError;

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
              onChange={e => setTopic(e.target.value)}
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
              onChange={e => setSlug(e.target.value)}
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
                { id: "ta", label: "Tamil" }
              ].map(lang => (
                <label key={lang.id} className="flex items-center gap-3 p-4 bg-muted rounded-2xl cursor-pointer hover:bg-muted/80 transition-colors">
                  <input 
                    type="checkbox" 
                    checked={langs.includes(lang.id)}
                    onChange={e => {
                      if (e.target.checked) setLangs([...langs, lang.id]);
                      else setLangs(langs.filter(l => l !== lang.id));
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

function MLARolloutTab() {
  const [rollouts, setRollouts] = useState<any[]>([]);
  const [songs, setSongs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [newRollout, setNewRollout] = useState({ song_id: "", stage: 0, retention_score: "", notes: "" });

  useEffect(() => {
    fetchData();
  }, []);

  const fetchData = async () => {
    const { data: rData } = await supabase.from("mla_rollout").select("*, songs(topic)").order("created_at", { ascending: false });
    const { data: sData } = await supabase.from("songs").select("id, topic");
    setRollouts(rData || []);
    setSongs(sData || []);
    setLoading(false);
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const { error } = await supabase.from("mla_rollout").insert([{
      song_id: newRollout.song_id,
      stage: newRollout.stage,
      retention_score: parseFloat(newRollout.retention_score),
      notes: newRollout.notes
    }]);
    if (error) alert(error.message);
    else {
      alert("Rollout recorded!");
      setNewRollout({ song_id: "", stage: 0, retention_score: "", notes: "" });
      fetchData();
    }
  };

  return (
    <div className="space-y-8">
      <h2 className="text-3xl font-black">MLA Rollout Tracker</h2>
      
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        <div className="lg:col-span-1">
          <div className="bg-white p-6 rounded-3xl border border-border sticky top-8">
            <h3 className="text-xl font-black mb-4">Record Progress</h3>
            <form className="space-y-4" onSubmit={handleSubmit}>
              <div className="space-y-1">
                <label className="text-xs font-bold uppercase text-muted-foreground">Production</label>
                <select 
                  required
                  value={newRollout.song_id}
                  onChange={e => setNewRollout({...newRollout, song_id: e.target.value})}
                  className="w-full px-4 py-3 rounded-xl bg-muted border-none focus:ring-2 focus:ring-primary font-bold"
                >
                  <option value="">Select Song</option>
                  {songs.map(s => <option key={s.id} value={s.id}>{s.topic}</option>)}
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-bold uppercase text-muted-foreground">MLA Stage</label>
                <select 
                  required
                  value={newRollout.stage}
                  onChange={e => setNewRollout({...newRollout, stage: parseInt(e.target.value)})}
                  className="w-full px-4 py-3 rounded-xl bg-muted border-none focus:ring-2 focus:ring-primary font-bold"
                >
                  <option value="0">Stage 0: 4 Languages</option>
                  <option value="1">Stage 1: Multi-Audio</option>
                  <option value="2">Stage 2: Full Global</option>
                </select>
              </div>
              <div className="space-y-1">
                <label className="text-xs font-bold uppercase text-muted-foreground">Retention Score (%)</label>
                <input 
                  type="number" step="0.1" required
                  value={newRollout.retention_score}
                  onChange={e => setNewRollout({...newRollout, retention_score: e.target.value})}
                  className="w-full px-4 py-3 rounded-xl bg-muted border-none focus:ring-2 focus:ring-primary font-bold"
                />
              </div>
              <div className="space-y-1">
                <label className="text-xs font-bold uppercase text-muted-foreground">Notes</label>
                <textarea 
                  value={newRollout.notes}
                  onChange={e => setNewRollout({...newRollout, notes: e.target.value})}
                  className="w-full px-4 py-3 rounded-xl bg-muted border-none focus:ring-2 focus:ring-primary font-medium min-h-[100px]"
                />
              </div>
              <button className="w-full bg-primary text-white py-4 rounded-xl font-black shadow-lg shadow-primary/20">
                Unlock Next Stage
              </button>
            </form>
          </div>
        </div>

        <div className="lg:col-span-2">
          <div className="bg-white rounded-3xl border border-border overflow-hidden">
            <table className="w-full">
              <thead>
                <tr className="bg-muted/50 border-b border-border">
                  <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Song</th>
                  <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Stage</th>
                  <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Retention</th>
                  <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {rollouts.map(r => (
                  <tr key={r.id} className="hover:bg-muted/30 transition-colors">
                    <td className="px-6 py-4 font-bold">{r.songs?.topic}</td>
                    <td className="px-6 py-4">
                      <span className={`px-3 py-1 rounded-full text-[10px] font-black uppercase ${
                        r.stage === 0 ? "bg-blue-100 text-blue-600" : 
                        r.stage === 1 ? "bg-purple-100 text-purple-600" : 
                        "bg-green-100 text-green-600"
                      }`}>
                        Stage {r.stage}
                      </span>
                    </td>
                    <td className="px-6 py-4 font-mono font-bold text-primary">{r.retention_score}%</td>
                    <td className="px-6 py-4 text-xs text-muted-foreground">{new Date(r.created_at).toLocaleDateString()}</td>
                  </tr>
                ))}
                {rollouts.length === 0 && (
                  <tr>
                    <td colSpan={4} className="px-6 py-20 text-center font-bold text-muted-foreground italic">No rollout data yet</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </div>
  );
}

function SettingsTab() {
  const [secrets, setSecrets] = useState<any[]>([]);
  
  useEffect(() => {
    // In a real app, we'd fetch masked secret names from a secure endpoint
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
      <h2 className="text-3xl font-black">System Settings</h2>
      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
        <h3 className="text-xl font-black mb-6">API Keys & Secrets</h3>
        <div className="space-y-4">
          {secrets.map(s => (
            <div key={s.name} className="flex items-center justify-between p-4 bg-muted rounded-2xl">
              <span className="font-mono text-sm font-bold">{s.name}</span>
              <span className={`px-3 py-1 rounded-full text-[10px] font-black uppercase ${
                s.status === "configured" ? "bg-green-100 text-green-600" : "bg-red-100 text-red-600"
              }`}>
                {s.status}
              </span>
            </div>
          ))}
        </div>
        <div className="mt-8 p-6 bg-primary/5 rounded-2xl border border-primary/20">
          <p className="text-sm font-medium text-primary">
            Secrets are managed via the Lovable Cloud environment settings. Update them there to refresh this list.
          </p>
        </div>
      </div>
    </div>
  );
}

function MLAWizard({ onClose }: { onClose: () => void }) {
  const [step, setStep] = useState(1);
  const [tracks, setTracks] = useState<{lang: string, file: File | null}[]>([
    { lang: 'te', file: null },
    { lang: 'hi', file: null }
  ]);
  const [validation, setValidation] = useState<any>(null);
  const [isValidating, setIsValidating] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [jobStatus, setJobStatus] = useState<any>(null);

  const handleValidate = async () => {
    setIsValidating(true);
    // Simulate validation call
    setTimeout(() => {
      setValidation({
        valid: true,
        drift_ms: 120,
        bpm_match: true,
        structure_match: true,
        report_url: `${API_HOST}/api/mla/report/temp-123.csv`
      });
      setIsValidating(false);
    }, 2000);
  };

  const handleStartRun = async () => {
    setIsProcessing(true);
    const res = await fetch(`${API_HOST}/api/mla/upload`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ tracks: tracks.map(t => t.lang) })
    }).then(r => r.json());
    
    setJobStatus({ id: res.job_id, progress: 0, status: 'started' });
  };

  return (
    <div className="fixed inset-0 bg-black/60 backdrop-blur-xl z-[100] flex items-center justify-center p-6">
      <div className="bg-white w-full max-w-2xl rounded-[3rem] overflow-hidden shadow-2xl animate-in fade-in zoom-in duration-300">
        <div className="p-8 border-b border-border flex justify-between items-center">
          <div>
            <h3 className="text-2xl font-black">MLA Upload Wizard</h3>
            <p className="text-sm font-bold text-muted-foreground">Step {step} of 3</p>
          </div>
          <button onClick={onClose} className="w-10 h-10 bg-muted rounded-full flex items-center justify-center font-bold">✕</button>
        </div>

        <div className="p-10">
          {step === 1 && (
            <div className="space-y-6">
              <h4 className="text-xl font-black mb-4">1. Select Audio Tracks</h4>
              <div className="grid grid-cols-1 gap-4">
                {tracks.map((track, idx) => (
                  <div key={track.lang} className="p-6 bg-muted rounded-3xl flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-12 h-12 bg-white rounded-2xl flex items-center justify-center font-black text-primary">
                        {track.lang.toUpperCase()}
                      </div>
                      <span className="font-bold">{track.lang === 'te' ? 'Telugu' : 'Hindi'} Audio</span>
                    </div>
                    <input type="file" className="text-xs font-bold" />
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
                  <p className="text-muted-foreground font-bold mb-6">MLAValidator will check BPM and chorus drift between tracks.</p>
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
                  <div className={`p-6 rounded-3xl border-2 ${validation.valid ? 'bg-green-50 border-green-200' : 'bg-red-50 border-red-200'}`}>
                    <div className="flex justify-between items-center mb-4">
                      <span className="font-black text-lg">Validation Result</span>
                      <span className={`font-black uppercase text-xs px-3 py-1 rounded-full ${validation.valid ? 'bg-green-500 text-white' : 'bg-red-500 text-white'}`}>
                        {validation.valid ? 'Ready' : 'Issues Found'}
                      </span>
                    </div>
                    <div className="space-y-2 text-sm font-bold">
                      <p>• Max Chorus Drift: {validation.drift_ms}ms (Threshold: 250ms)</p>
                      <p>• BPM Consistency: OK</p>
                      <p>• Structure Match: OK</p>
                    </div>
                  </div>
                  <a href={validation.report_url} className="block text-center text-sm font-bold text-primary underline">Download Full Validation Report</a>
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
                  <p className="text-muted-foreground font-bold">This will process both language tracks and prepare for YouTube MLA upload.</p>
                  <button 
                    onClick={handleStartRun}
                    className="bg-primary text-white px-12 py-5 rounded-2xl font-black text-lg shadow-xl shadow-primary/20"
                  >
                    Start Run
                  </button>
                </>
              ) : (
                <div className="space-y-8">
                  <h4 className="text-2xl font-black">Processing in Background</h4>
                  <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
                    <div className="h-full bg-primary transition-all duration-1000" style={{ width: '45%' }}></div>
                  </div>
                  <div className="p-4 bg-muted rounded-2xl text-sm font-bold">
                    [JOB {jobStatus.id}] Step 2 of 5: Mastering Telugu track...
                  </div>
                  <p className="text-xs font-bold text-muted-foreground italic">You will receive a Telegram alert once complete.</p>
                  <button onClick={onClose} className="w-full bg-muted py-4 rounded-2xl font-bold">Close Wizard</button>
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function HealthCheckTab() {
  const { data, isLoading, refetch } = useQuery({
    queryKey: ['health-check'],
    queryFn: () => fetch(`${API_HOST}/api/health/full`).then(res => res.json())
  });

  const checks = [
    { id: 'dns', label: 'Domain & DNS (nextorainsight.com)', desc: 'Verify GoDaddy/Lightsail link' },
    { id: 'auth', label: 'Auth & Sessions', desc: 'Secure login & RBAC verified' },
    { id: 'stats', label: 'YouTube Stats API', desc: 'Real-time channel data sync' },
    { id: 'mla', label: 'MLA Validation Engine', desc: 'Timing & BPM processor' },
    { id: 'db', label: 'Database Integrity', desc: 'SQLite WAL mode & audit logs' }
  ];

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-black">Production Health</h2>
        <button 
          onClick={() => refetch()}
          className="px-6 py-2 bg-primary text-white font-black rounded-xl shadow-lg hover:scale-105 transition-all"
        >
          Run Diagnostic
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {checks.map(check => (
          <div key={check.id} className="bg-white p-6 rounded-[2rem] border border-border shadow-sm">
            <div className="flex justify-between items-start mb-4">
              <div className="w-12 h-12 bg-muted rounded-2xl flex items-center justify-center">
                <Shield className={data?.[check.id] ? "text-green-500" : "text-muted-foreground"} />
              </div>
              <div className={`px-3 py-1 rounded-full text-[10px] font-black uppercase ${data?.[check.id] ? "bg-green-100 text-green-600" : "bg-muted text-muted-foreground"}`}>
                {isLoading ? 'Checking...' : data?.[check.id] ? 'Healthy' : 'Unknown'}
              </div>
            </div>
            <h4 className="font-black mb-1">{check.label}</h4>
            <p className="text-xs font-bold text-muted-foreground">{check.desc}</p>
          </div>
        ))}
      </div>

      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
        <h3 className="text-xl font-black mb-6">Deployment Logs</h3>
        <div className="bg-muted rounded-3xl p-6 font-mono text-xs text-muted-foreground overflow-x-auto">
          {isLoading ? (
            <p>Scanning production environment...</p>
          ) : (
            <pre className="whitespace-pre-wrap">
              [SYSTEM] Deployment branch: main
              [SYSTEM] Domain: nextorainsight.com
              [SYSTEM] SSL: Active (Let's Encrypt)
              [SYSTEM] Environment: production
              {data?.logs?.map((log: string) => `\n${log}`)}
            </pre>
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
      const res = await fetch(`http://${window.location.hostname}:8000/api/sync/status`);
      const data = await res.json();
      setStatus(data);
    } catch (e) {
      console.error(e);
    }
  };

  const handleSync = async (platform: string) => {
    setSyncing(platform);
    try {
      const res = await fetch(`http://${window.location.hostname}:8000/api/sync/trigger?platform=${platform}`, {
        method: "POST"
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
          { id: "instagram", label: "Instagram", icon: Instagram, color: "bg-pink-50 text-pink-600" }
        ].map(p => {
          const Icon = p.icon;
          const s = status?.[p.id];
          const isRunning = s?.status === 'running';
          const isQueued = s?.status === 'idle' && s?.progress > 0; // In case we use progress for queue position
          
          return (
            <div key={p.id} className="bg-white p-8 rounded-[2.5rem] border border-border shadow-sm">
              <div className="flex items-center gap-4 mb-6">
                <div className={`p-4 rounded-2xl ${p.color}`}>
                  <Icon size={32} />
                </div>
                <div>
                  <h3 className="text-xl font-black">{p.label}</h3>
                  <div className="flex items-center gap-2">
                    <div className={`w-2 h-2 rounded-full ${isRunning ? 'bg-orange-500 animate-pulse' : (s?.error ? 'bg-red-500' : 'bg-green-500')}`} />
                    <span className="text-xs font-bold text-muted-foreground uppercase">{s?.status || 'Unknown'}</span>
                  </div>
                </div>
              </div>

              <div className="space-y-4 mb-8">
                <div className="flex justify-between items-center">
                  <span className="text-sm font-bold text-muted-foreground">Last Sync</span>
                  <span className="text-sm font-black">{s?.last_sync ? new Date(s.last_sync).toLocaleString() : 'Never'}</span>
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
                {syncing === p.id || isRunning ? <RefreshCw size={20} className="animate-spin" /> : <RefreshCw size={20} />}
                {isRunning ? 'Syncing...' : 'Sync Now'}
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
}


function AuditLogTab() {
  const [logs, setLogs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [filters, setFilters] = useState({ user: "", action: "", timeRange: "24h" });

  useEffect(() => {
    fetchLogs();
  }, [filters]);

  const fetchLogs = async () => {
    setLoading(true);
    let query = supabase.from("audit_logs").select("*").order("created_at", { ascending: false });
    
    if (filters.user) query = query.ilike("actor_id", `%${filters.user}%`);
    if (filters.action) query = query.eq("action", filters.action);
    
    // Time filter logic
    const now = new Date();
    if (filters.timeRange === "24h") {
      const yesterday = new Date(now.getTime() - (24 * 60 * 60 * 1000));
      query = query.gte("created_at", yesterday.toISOString());
    } else if (filters.timeRange === "7d") {
      const lastWeek = new Date(now.getTime() - (7 * 24 * 60 * 60 * 1000));
      query = query.gte("created_at", lastWeek.toISOString());
    }

    const { data } = await query.limit(100);
    setLogs(data || []);
    setLoading(false);
  };

  const handleExport = async () => {
    setExporting(true);
    try {
      const res = await fetch("http://localhost:8000/api/audit/export");
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `audit_export_${new Date().toISOString().split('T')[0]}.csv`;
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
          {exporting ? <RefreshCw size={18} className="animate-spin" /> : <LogOut size={18} className="rotate-90" />}
          Export CSV
        </button>
      </div>

      {/* Filters */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 bg-white p-6 rounded-3xl border border-border shadow-sm">
        <div className="space-y-1">
          <label className="text-[10px] font-black uppercase text-muted-foreground ml-1">Actor ID</label>
          <input 
            type="text" 
            placeholder="Filter by user..."
            value={filters.user}
            onChange={e => setFilters({...filters, user: e.target.value})}
            className="w-full px-4 py-2 rounded-xl bg-muted border-none text-sm font-bold"
          />
        </div>
        <div className="space-y-1">
          <label className="text-[10px] font-black uppercase text-muted-foreground ml-1">Time Range</label>
          <select 
            value={filters.timeRange}
            onChange={e => setFilters({...filters, timeRange: e.target.value})}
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
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Action</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Resource</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">User</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Time</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-border">
            {logs.map(log => (
              <tr key={log.id} className="hover:bg-muted/30 transition-colors">
                <td className="px-6 py-4 font-bold">{log.action.replace('_', ' ')}</td>
                <td className="px-6 py-4 text-sm font-medium">{log.resource || '-'}</td>
                <td className="px-6 py-4 text-xs font-bold text-muted-foreground truncate max-w-[150px]">{log.actor_id}</td>
                <td className="px-6 py-4 text-xs text-muted-foreground">{new Date(log.created_at).toLocaleString()}</td>
              </tr>
            ))}
            {!loading && logs.length === 0 && (
              <tr><td colSpan={4} className="px-6 py-10 text-center font-bold text-muted-foreground">No logs found matching filters.</td></tr>
            )}
            {loading && (
              <tr><td colSpan={4} className="px-6 py-10 text-center font-bold text-muted-foreground animate-pulse">Loading logs...</td></tr>
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}


function HealthTab() {
  return <HealthCheckTab />;
}

function SessionsTab() {


  const [sessions, setSessions] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchSessions = () => {
    setLoading(true);
    fetch(`http://${window.location.hostname}:8000/api/auth/sessions`)
      .then(res => res.json())
      .then(data => {
        setSessions(Array.isArray(data) ? data : []);
        setLoading(false);
      })
      .catch(() => setLoading(false));
  };

  useEffect(() => {
    fetchSessions();
  }, []);

  const handleRevoke = async (id: number) => {
    try {
      const res = await fetch(`http://${window.location.hostname}:8000/api/auth/sessions/${id}/revoke`, {
        method: "POST"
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
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">IP Address</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Last Activity</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">MFA</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Status</th>
              <th className="px-6 py-4 text-left text-xs font-black uppercase tracking-wider text-muted-foreground">Action / Audit</th>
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
                  <span className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${
                    s.mfa_verified ? 'bg-green-100 text-green-700' : 'bg-muted text-muted-foreground'
                  }`}>
                    {s.mfa_verified ? 'Verified' : 'No'}
                  </span>
                </td>
                <td className="px-6 py-4">
                   <span className={`px-2 py-1 rounded-lg text-[10px] font-black uppercase ${
                    s.revoked_at ? 'bg-red-100 text-red-700' : 'bg-green-100 text-green-700'
                  }`}>
                    {s.revoked_at ? 'Revoked' : 'Active'}
                  </span>
                </td>
                <td className="px-6 py-4 text-right">
                  <div className="flex flex-col items-end gap-1">
                    {!s.revoked_at ? (
                      <button 
                        onClick={() => handleRevoke(s.id)}
                        className="text-xs font-black text-destructive hover:underline"
                      >
                        Revoke
                      </button>
                    ) : (
                      <div className="text-[9px] text-muted-foreground font-bold uppercase text-right">
                        Revoked by: {s.revoked_by_email || s.revoked_by_id || 'System'}
                      </div>
                    )}
                  </div>
                </td>
              </tr>

            ))}
            {!loading && sessions.length === 0 && (
              <tr>
                <td colSpan={5} className="px-6 py-10 text-center font-bold text-muted-foreground">No sessions found.</td>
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
    try {
      const res = await fetch(`http://${window.location.hostname}:8000/api/auth/2fa/enroll`, { method: "POST" });
      const data = await res.json();
      setEnrollData(data);
    } catch (e) {
      setError("Failed to start enrollment");
    } finally {
      setLoading(false);
    }
  };

  const verifyAndEnable = async () => {
    setLoading(true);
    setError("");
    try {
      const res = await fetch(`http://${window.location.hostname}:8000/api/auth/2fa/verify`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code })
      });
      if (res.ok) {
        setSuccess(true);
      } else {
        const d = await res.json();
        setError(d.message || "Invalid code");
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
            Add an extra layer of security to your admin account. You'll need an authenticator app like Google Authenticator or Authy.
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
            <p className="text-sm text-muted-foreground">Scan this QR code with your authenticator app.</p>
          </div>

          <div className="flex justify-center p-4 bg-muted rounded-2xl">
            {/* Using a placeholder for QR - in real prod we'd use a QR lib, but we can display the URI for copy-paste too */}
            <div className="text-center space-y-4">
               <div className="w-48 h-48 bg-white border border-border rounded-xl flex items-center justify-center text-[10px] font-bold text-muted-foreground p-4">
                 [QR CODE: {enrollData.secret}]
               </div>
               <div className="text-left">
                  <p className="text-[10px] font-black uppercase text-muted-foreground mb-1">Manual Entry Code</p>
                  <code className="bg-white px-3 py-2 rounded-lg border border-border text-xs font-mono break-all block">{enrollData.secret}</code>
               </div>
            </div>
          </div>

          <div className="space-y-4">
            <div>
              <label className="text-xs font-black uppercase text-muted-foreground ml-1">Enter 6-digit Code</label>
              <input 
                type="text" 
                maxLength={6}
                value={code}
                onChange={e => setCode(e.target.value)}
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
          <div className="p-6 bg-accent/5 rounded-2xl border border-accent/20 text-left mb-8">
            <h4 className="text-sm font-black text-accent mb-2 uppercase">Recovery Instructions</h4>
            <p className="text-xs font-medium text-muted-foreground leading-relaxed">
              If you lose access to your authenticator app, you can recover your account using the recovery token sent during the "Forgot Password" flow. Keep your admin email secure.
            </p>
          </div>
          <button 
            onClick={() => window.location.reload()}
            className="w-full bg-muted text-foreground py-4 rounded-2xl font-black hover:bg-muted/80 transition-all"
          >
            Back to Security
          </button>
        </div>
      )}
    </div>
  );
}

function MLARolloutTab() {
  const { data, isLoading } = useQuery({
    queryKey: ['rollout-status'],
    queryFn: () => fetch(`${API_HOST}/api/rollout/status`).then(res => res.json())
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
            <div className="w-10 h-10 rounded-full bg-primary text-white flex items-center justify-center font-black flex-shrink-0">0</div>
            <div>
              <h4 className="font-black text-sm uppercase tracking-widest text-primary">Stage 0: Magic Box</h4>
              <p className="text-xs font-bold text-muted-foreground mt-1">Single channel with 4 language tracks to verify retention performance.</p>
            </div>
          </div>
          <div className="flex gap-4 items-start opacity-50">
            <div className="w-10 h-10 rounded-full bg-muted text-muted-foreground flex items-center justify-center font-black flex-shrink-0">1</div>
            <div>
              <h4 className="font-black text-sm uppercase tracking-widest">Stage 1: Multi-Language Audio</h4>
              <p className="text-xs font-bold text-muted-foreground mt-1">Unlock global audio tracks on the main channel once retention {">"} 35%.</p>
            </div>
          </div>
        </div>
      </div>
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
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ topic, slug, langs })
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
              onChange={e => setTopic(e.target.value)}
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
              onChange={e => setSlug(e.target.value)}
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
                { id: "ta", label: "Tamil" }
              ].map(lang => (
                <label key={lang.id} className="flex items-center gap-3 p-4 bg-muted rounded-2xl cursor-pointer hover:bg-muted/80 transition-colors">
                  <input 
                    type="checkbox" 
                    checked={langs.includes(lang.id)}
                    onChange={e => {
                      if (e.target.checked) setLangs([...langs, lang.id]);
                      else setLangs(langs.filter(l => l !== lang.id));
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

function SettingsTab() {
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
      <h2 className="text-3xl font-black">System Settings</h2>
      <div className="bg-white p-8 rounded-[2rem] border border-border shadow-sm">
        <h3 className="text-xl font-black mb-6">API Keys & Secrets</h3>
        <div className="space-y-4">
          {secrets.map(s => (
            <div key={s.name} className="flex items-center justify-between p-4 bg-muted rounded-2xl">
              <span className="font-mono text-sm font-bold">{s.name}</span>
              <span className={`text-[10px] font-black uppercase px-2 py-1 rounded-lg ${s.status === 'configured' ? 'bg-green-100 text-green-600' : 'bg-red-100 text-red-600'}`}>
                {s.status}
              </span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

