import { createFileRoute, redirect, useRouter } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { supabase } from "@/integrations/supabase/client";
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
  Instagram
} from "lucide-react";

export const Route = createFileRoute("/dashboard")({
  beforeLoad: async ({ location }) => {
    const { data: { session } } = await supabase.auth.getSession();
    if (!session) {
      throw redirect({
        to: "/auth",
        search: {
          redirect: location.href,
        },
      });
    }
  },
  component: Dashboard,
});

function Dashboard() {
  const [activeTab, setActiveTab] = useState("overview");
  const [user, setUser] = useState<any>(null);

  useEffect(() => {
    supabase.auth.getUser().then(({ data: { user } }) => {
      setUser(user);
    });
    const { data: sub } = supabase.auth.onAuthStateChange((_event, session) => {
      if (!session) window.location.href = "/auth";
    });
    return () => sub.subscription.unsubscribe();
  }, []);

  const handleLogout = async () => {
    await supabase.auth.signOut();
    window.location.href = "/auth";
  };


  const tabs = [
    { id: "overview", label: "Overview", icon: LayoutDashboard },
    { id: "pipeline", label: "Pipeline", icon: Video },
    { id: "calendar", label: "Calendar", icon: CalendarIcon },
    { id: "new-song", label: "New Song", icon: PlusCircle },
    { id: "settings", label: "Settings", icon: Settings },
  ];

  return (
    <div className="flex min-h-screen bg-muted/30">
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
        {activeTab === "calendar" && <div className="text-center py-20">Calendar coming soon...</div>}
        {activeTab === "new-song" && <NewSongTab />}
        {activeTab === "settings" && <div className="text-center py-20">Settings coming soon...</div>}
      </main>
    </div>
  );
}

function OverviewTab() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchData() {
      const { data: songs } = await supabase.from("songs").select("id");
      const { data: videos } = await supabase.from("videos").select("id, stage");
      
      const counts: any = {};
      videos?.forEach(v => {
        counts[v.stage] = (counts[v.stage] || 0) + 1;
      });

      setData({
        songs: songs?.length || 0,
        videos: videos?.length || 0,
        published: videos?.filter(v => v.stage === "published").length || 0,
        needs_you: videos?.filter(v => ["failed", "awaiting_approval", "song_pending"].includes(v.stage)).length || 0,
        by_stage: counts
      });
      setLoading(false);
    }
    fetchData();
  }, []);

  const stats = [
    { label: "Total Songs", value: data?.songs || 0, icon: Music, color: "text-blue-500" },
    { label: "Published Videos", value: data?.published || 0, icon: CheckCircle2, color: "text-green-500" },
    { label: "In Pipeline", value: (data?.videos || 0) - (data?.published || 0), icon: Clock, color: "text-orange-500" },
    { label: "Needs Attention", value: data?.needs_you || 0, icon: AlertCircle, color: "text-destructive" },
  ];

  if (loading) return <div className="animate-pulse">Loading overview...</div>;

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

      <div className="bg-white p-8 rounded-[2rem] shadow-sm border border-border/50">
        <h3 className="text-xl font-black mb-6">Pipeline Funnel</h3>
        <div className="space-y-4">
          <div className="flex justify-between text-sm font-bold">
            <span>Planned</span>
            <span>12</span>
          </div>
          <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
            <div className="h-full bg-primary" style={{ width: "100%" }}></div>
          </div>
          
          <div className="flex justify-between text-sm font-bold">
            <span>Production</span>
            <span>8</span>
          </div>
          <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
            <div className="h-full bg-accent" style={{ width: "66%" }}></div>
          </div>

          <div className="flex justify-between text-sm font-bold">
            <span>Published</span>
            <span>48</span>
          </div>
          <div className="w-full h-4 bg-muted rounded-full overflow-hidden">
            <div className="h-full bg-green-500" style={{ width: "85%" }}></div>
          </div>
        </div>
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
  
  return (
    <div className="space-y-8">
      <div className="flex justify-between items-center">
        <h2 className="text-3xl font-black">Video Pipeline</h2>
      </div>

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
                <video src={selectedVideo.video_path} controls className="w-full h-full" poster={selectedVideo.thumb_path} />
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
