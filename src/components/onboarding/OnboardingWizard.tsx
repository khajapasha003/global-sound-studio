import { useQuery } from "@tanstack/react-query";
import { CheckCircle2, Circle } from "lucide-react";
import { api } from "@/lib/api";

// Setup checklist for a fresh server: every item is read live from the API, so
// a green tick means the server really has it, not that someone clicked "next".
export function OnboardingWizard() {
  const { data: health } = useQuery({
    queryKey: ["health-root"],
    queryFn: () => api<any>("/api/health"),
  });
  const { data: me } = useQuery({ queryKey: ["me"], queryFn: () => api<any>("/api/auth/me") });
  const { data: songs = [] } = useQuery({
    queryKey: ["songs"],
    queryFn: () => api<any[]>("/api/songs"),
  });
  const { data: videos = [] } = useQuery({
    queryKey: ["videos"],
    queryFn: () => api<any[]>("/api/videos"),
  });

  const s = health?.services || {};
  const items = [
    {
      label: "Two-step verification on your admin account",
      done: !!me?.user?.totp_enabled,
      how: "Security & 2FA tab",
    },
    ...(["llm", "image", "video", "song"] as const).map((step) => {
      const p = health?.providers?.[step];
      const names: Record<string, string> = {
        llm: "Lyrics + scene plan",
        image: "Scene images",
        video: "Animated clips",
        song: "Song",
      };
      const how: Record<string, string> = {
        gemini: "GEMINI_API_KEY in toto.env (aistudio.google.com)",
        claude: "ANTHROPIC_API_KEY in toto.env",
        leonardo: "LEONARDO_API_KEY in toto.env",
        kling: "KLING_ACCESS_KEY + KLING_SECRET_KEY in toto.env",
        kenburns: "ffmpeg (full_deploy.sh installs it)",
        lyria: "GEMINI_API_KEY in toto.env",
        manual: "",
      };
      return {
        label: `${names[step]}: ${p?.provider ?? "…"}${p?.provider === "manual" ? " (upload your Suno song)" : ""}`,
        done: !!p?.ready,
        how: how[p?.provider ?? ""] || "",
      };
    }),
    {
      label: "Telegram (alerts, reset codes, render previews)",
      done: !!s.telegram,
      how: "TELEGRAM_BOT_TOKEN + TELEGRAM_CHAT_ID",
    },
    { label: "ffmpeg installed", done: !!s.ffmpeg, how: "full_deploy.sh installs it" },
    {
      label: "Telugu YouTube channel authorised",
      done: !!health?.channels?.te,
      how: "YouTube & Sync tab → Upload token",
    },
    { label: "First production created", done: songs.length > 0, how: "New Song tab" },
    {
      label: "First video rendered",
      done: videos.some((v: any) => v.video_path),
      how: "Video Pipeline → Render on server",
    },
    {
      label: "Magic Box published",
      done: videos.some((v: any) => v.stage === "published"),
      how: "Approve → Schedule & upload",
    },
  ];
  const doneCount = items.filter((i) => i.done).length;

  return (
    <div className="max-w-3xl space-y-8">
      <div>
        <h2 className="text-3xl font-black">Setup Checklist</h2>
        <p className="text-sm font-bold text-muted-foreground mt-1">
          {doneCount} of {items.length} done
        </p>
      </div>
      <div className="w-full h-3 bg-muted rounded-full overflow-hidden">
        <div
          className="h-full bg-primary transition-all"
          style={{ width: `${(doneCount / items.length) * 100}%` }}
        />
      </div>
      <div className="space-y-3">
        {items.map((i) => (
          <div
            key={i.label}
            className={`flex items-center gap-4 p-4 rounded-2xl border ${i.done ? "bg-green-50 border-green-200" : "bg-white border-border"}`}
          >
            {i.done ? (
              <CheckCircle2 className="text-green-500 flex-shrink-0" size={20} />
            ) : (
              <Circle className="text-muted-foreground/30 flex-shrink-0" size={20} />
            )}
            <div className="flex-grow">
              <p className={`font-bold text-sm ${i.done ? "text-green-700" : ""}`}>{i.label}</p>
              {!i.done && <p className="text-xs font-bold text-muted-foreground">{i.how}</p>}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
