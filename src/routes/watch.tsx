import { createFileRoute } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";
import { Play, FileText, Smartphone, Tv } from "lucide-react";
import { useState } from "react";

export const Route = createFileRoute("/watch")({
  head: () => ({
    meta: [
      { title: "Watch Toto & Mimi — Learning Songs & Adventures" },
      {
        name: "description",
        content:
          "Watch the latest animated adventures and educational songs from Toto & Mimi. Perfect for preschoolers on all devices!",
      },
      { property: "og:title", content: "Watch Toto & Mimi — Learning Songs & Adventures" },
      {
        property: "og:description",
        content: "Sing along with Toto & Mimi's favorite learning songs and shorts.",
      },
      { property: "og:type", content: "website" },
      { property: "og:url", content: "https://totomimi.com/watch" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
    links: [{ rel: "canonical", href: "https://totomimi.com/watch" }],
  }),
  component: Watch,
});

const fullVideos = [
  {
    title: "JAI HIND SONG",
    description:
      "A patriotic song for kids to learn and celebrate the spirit of India with Toto and Mimi.",
    youtubeId: "J2bNnI9K9S8",
  },
  {
    title: "COLORS SONG",
    description:
      "Learn all the beautiful colors of the rainbow in this fun and educational animated song.",
    youtubeId: "vL7g5zJjYwI",
  },
  {
    title: "IDLI DOSA BREAKFAST SONG",
    description:
      "Sing along and learn about healthy breakfast choices with this catchy Telugu-English rhyme.",
    youtubeId: "5jXnS_n9J0c",
  },
  {
    title: "Brush, Wash, Sleep Tight",
    description: "A gentle bedtime routine song about brushing teeth and winding down.",
    youtubeId: "Pz4w0_p1I1U",
  },
];

const shortsVideos = [
  {
    title: "Idli Dosa Yummy Hook 🥞",
    description: "Dance along to the catchy Idli Dosa breakfast chorus!",
    youtubeId: "5jXnS_n9J0c",
  },
  {
    title: "Rainbow Colors Quick Rhyme 🌈",
    description: "Learn Red, Blue, and Yellow with Toto in 30 seconds!",
    youtubeId: "vL7g5zJjYwI",
  },
  {
    title: "Bedtime Routine Fun 🌙",
    description: "Brush teeth and count stars before sweet dreams.",
    youtubeId: "Pz4w0_p1I1U",
  },
];

function Watch() {
  const [viewMode, setViewMode] = useState<"full" | "shorts">("full");

  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-12 md:py-16 px-4 sm:px-6">
        <div className="max-w-7xl mx-auto">
          <div className="text-center max-w-3xl mx-auto mb-10">
            <h1 className="text-4xl sm:text-5xl font-black mb-4">
              Watch Educational Songs & Kids Adventures
            </h1>
            <p className="text-muted-foreground font-medium text-base sm:text-lg">
              Optimized for phones, tablets, smart TVs, and laptops with zero screen cut-off.
            </p>

            {/* Mode Switcher */}
            <div className="inline-flex items-center gap-2 bg-muted p-1.5 rounded-2xl mt-6 shadow-inner">
              <button
                type="button"
                onClick={() => setViewMode("full")}
                className={`px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 transition-all ${
                  viewMode === "full"
                    ? "bg-white text-primary shadow-sm scale-102"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <Tv size={16} /> Full Episodes (16:9)
              </button>
              <button
                type="button"
                onClick={() => setViewMode("shorts")}
                className={`px-5 py-2.5 rounded-xl font-bold text-sm flex items-center gap-2 transition-all ${
                  viewMode === "shorts"
                    ? "bg-primary text-white shadow-sm scale-102"
                    : "text-muted-foreground hover:text-foreground"
                }`}
              >
                <Smartphone size={16} /> Mobile Shorts (9:16)
              </button>
            </div>
          </div>

          {viewMode === "full" ? (
            <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
              {fullVideos.map((video) => (
                <article
                  key={video.title}
                  className="bg-white p-4 sm:p-5 rounded-[2rem] shadow-lg border border-border flex flex-col overflow-hidden transition-all hover:shadow-xl"
                >
                  <div className="w-full aspect-video rounded-2xl overflow-hidden mb-4 bg-muted relative">
                    <iframe
                      className="w-full h-full object-cover"
                      src={`https://www.youtube.com/embed/${video.youtubeId}?rel=0&modestbranding=1&playsinline=1`}
                      title={video.title}
                      loading="lazy"
                      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                      allowFullScreen
                    ></iframe>
                  </div>
                  <h2 className="text-xl sm:text-2xl font-bold px-2">{video.title}</h2>
                  <p className="px-2 pt-1 text-sm sm:text-base text-muted-foreground flex-grow">
                    {video.description}
                  </p>
                  <div className="mt-6 px-2 pb-2 flex items-center justify-between">
                    <a
                      href="https://www.youtube.com/@TotoMimiTV"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-2 text-primary font-bold hover:underline text-sm sm:text-base"
                    >
                      <Play size={16} fill="currentColor" />
                      Watch on YouTube
                    </a>
                    <a
                      href="/learning-corner"
                      className="inline-flex items-center gap-2 text-accent font-bold hover:underline text-xs sm:text-sm"
                    >
                      <FileText size={16} />
                      Free Printables
                    </a>
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-8 max-w-5xl mx-auto">
              {shortsVideos.map((short) => (
                <article
                  key={short.title}
                  className="bg-white p-4 rounded-[2.5rem] shadow-lg border border-border flex flex-col items-center overflow-hidden transition-all hover:scale-102"
                >
                  <div className="w-full max-w-[280px] aspect-[9/16] rounded-2xl overflow-hidden mb-4 bg-black shadow-inner relative border-2 border-slate-100">
                    <iframe
                      className="w-full h-full object-cover"
                      src={`https://www.youtube.com/embed/${short.youtubeId}?rel=0&modestbranding=1&playsinline=1`}
                      title={short.title}
                      loading="lazy"
                      allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                      allowFullScreen
                    ></iframe>
                  </div>
                  <h2 className="text-lg font-bold text-center px-2">{short.title}</h2>
                  <p className="px-2 pt-1 text-xs text-muted-foreground text-center flex-grow">
                    {short.description}
                  </p>
                  <div className="mt-4 pb-2">
                    <a
                      href="https://www.youtube.com/@TotoMimiTV"
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1.5 text-primary font-bold hover:underline text-xs"
                    >
                      <Play size={14} fill="currentColor" /> Watch Short on YouTube
                    </a>
                  </div>
                </article>
              ))}
            </div>
          )}
        </div>
      </main>
      <Footer />
    </div>
  );
}
