import { createFileRoute } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";
import { Play, Globe, Search, Music, Sparkles } from "lucide-react";
import { useState } from "react";

export const Route = createFileRoute("/video-hub")({
  head: () => ({
    meta: [
      { title: "Video Hub — Toto & Mimi Multi-Language Learning" },
      {
        name: "description",
        content:
          "Explore Toto & Mimi songs in English, Telugu, Hindi, and Tamil. Fun bilingual learning for kids.",
      },
    ],
  }),
  component: VideoHub,
});

const LANGUAGES = [
  { code: "en", name: "English", flag: "🇺🇸" },
  { code: "te", name: "Telugu", flag: "🇮🇳" },
  { code: "hi", name: "Hindi", flag: "🇮🇳" },
  { code: "ta", name: "Tamil", flag: "🇮🇳" },
];

const VIDEOS = [
  {
    id: "J2bNnI9K9S8",
    title: "Colors Song",
    desc: "Learn all the colors of the rainbow with Toto!",
    languages: ["en", "te", "hi", "ta"],
  },
  {
    id: "J2bNnI9K9S8",
    title: "Idli Dosa Song",
    desc: "A fun breakfast song about healthy idlis and dosas.",
    languages: ["en", "te"],
  },
  {
    id: "J2bNnI9K9S8",
    title: "Learning Numbers",
    desc: "Count from 1 to 10 with Mimi and her friends.",
    languages: ["en", "te", "hi"],
  },
];

function VideoHub() {
  const [search, setSearch] = useState("");
  const [selectedLang, setSelectedLang] = useState("all");

  const filteredVideos = VIDEOS.filter((v) => {
    const matchesSearch = v.title.toLowerCase().includes(search.toLowerCase());
    const matchesLang = selectedLang === "all" || v.languages.includes(selectedLang);
    return matchesSearch && matchesLang;
  });

  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />

      <main className="flex-grow py-20 px-4">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h1 className="text-5xl font-black mb-6">Global Video Explorer</h1>
            <p className="text-xl text-muted-foreground max-w-2xl mx-auto font-medium">
              Sing along in your favorite language! Toto & Mimi songs are now available with
              Multi-Language Audio.
            </p>
          </div>

          {/* Controls */}
          <div className="bg-white p-8 rounded-[2.5rem] shadow-xl border-4 border-primary/5 mb-16 flex flex-col md:flex-row gap-6 items-center">
            <div className="relative flex-grow w-full">
              <Search
                className="absolute left-4 top-1/2 -translate-y-1/2 text-muted-foreground"
                size={20}
              />
              <input
                type="text"
                placeholder="Search songs..."
                className="w-full pl-12 pr-6 py-4 rounded-2xl bg-muted border-none focus:ring-2 focus:ring-primary font-bold text-lg"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>

            <div className="flex flex-wrap justify-center gap-3">
              <button
                onClick={() => setSelectedLang("all")}
                className={`px-6 py-3 rounded-2xl font-black transition-all ${selectedLang === "all" ? "bg-primary text-white scale-105" : "bg-muted text-muted-foreground hover:bg-primary/10"}`}
              >
                All Languages
              </button>
              {LANGUAGES.map((lang) => (
                <button
                  key={lang.code}
                  onClick={() => setSelectedLang(lang.code)}
                  className={`px-6 py-3 rounded-2xl font-black flex items-center gap-2 transition-all ${selectedLang === lang.code ? "bg-primary text-white scale-105" : "bg-muted text-muted-foreground hover:bg-primary/10"}`}
                >
                  <span>{lang.flag}</span>
                  {lang.name}
                </button>
              ))}
            </div>
          </div>

          {/* Results */}
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
            {filteredVideos.map((video, i) => (
              <div
                key={i}
                className="group bg-white rounded-[2rem] overflow-hidden shadow-lg border-4 border-white hover:shadow-2xl hover:scale-105 transition-all"
              >
                <div className="aspect-video relative">
                  <img
                    src={`https://img.youtube.com/vi/${video.id}/mqdefault.jpg`}
                    alt={video.title}
                    className="w-full h-full object-cover"
                  />
                  <div className="absolute inset-0 bg-black/20 group-hover:bg-transparent transition-colors flex items-center justify-center">
                    <div className="w-16 h-16 bg-white/90 rounded-full flex items-center justify-center text-primary">
                      <Play fill="currentColor" size={24} className="ml-1" />
                    </div>
                  </div>
                  <div className="absolute top-4 right-4 flex gap-1">
                    {video.languages.map((l) => (
                      <div
                        key={l}
                        className="w-8 h-8 bg-white/90 backdrop-blur-sm rounded-lg flex items-center justify-center text-xs shadow-sm"
                      >
                        {LANGUAGES.find((lang) => lang.code === l)?.flag}
                      </div>
                    ))}
                  </div>
                </div>
                <div className="p-8">
                  <h3 className="text-2xl font-black mb-3">{video.title}</h3>
                  <p className="text-muted-foreground font-medium mb-6">{video.desc}</p>
                  <div className="flex justify-between items-center">
                    <div className="flex items-center gap-2 text-primary font-bold">
                      <Globe size={18} />
                      <span>{video.languages.length} Languages</span>
                    </div>
                    <a
                      href={`https://youtube.com/watch?v=${video.id}`}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="text-accent hover:underline font-black flex items-center gap-2"
                    >
                      Watch <Music size={18} />
                    </a>
                  </div>
                </div>
              </div>
            ))}
          </div>

          {filteredVideos.length === 0 && (
            <div className="text-center py-20">
              <Sparkles className="mx-auto text-primary mb-6" size={64} />
              <h2 className="text-3xl font-black mb-4">No songs found</h2>
              <p className="text-xl text-muted-foreground font-medium">
                Try a different search or language filter!
              </p>
            </div>
          )}
        </div>
      </main>

      <Footer />
    </div>
  );
}
