import { createFileRoute } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";
import { Play, FileText } from "lucide-react";

export const Route = createFileRoute("/watch")({
  head: () => ({
    meta: [
      { title: "Watch Toto & Mimi — Learning Songs & Adventures" },
      {
        name: "description",
        content:
          "Watch the latest animated adventures and educational songs from Toto & Mimi. Perfect for preschoolers!",
      },
      { property: "og:title", content: "Watch Toto & Mimi — Learning Songs & Adventures" },
      {
        property: "og:description",
        content: "Sing along with Toto & Mimi's favorite learning songs.",
      },
      { property: "og:type", content: "website" },
      { property: "og:url", content: "https://totomimi.com/watch" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
    links: [{ rel: "canonical", href: "https://totomimi.com/watch" }],
  }),
  component: Watch,
});

const videos = [
  {
    title: "JAI HIND SONG",
    description:
      "A patriotic song for kids to learn and celebrate the spirit of India with Toto and Mimi.",
    youtubeId: "J2bNnI9K9S8", // Placeholder ID for the song from the screenshot
  },
  {
    title: "COLORS SONG",
    description:
      "Learn all the beautiful colors of the rainbow in this fun and educational animated song.",
    youtubeId: "vL7g5zJjYwI", // Placeholder ID for the song from the screenshot
  },
  {
    title: "IDLI DOSA BREAKFAST SONG",
    description:
      "Sing along and learn about healthy breakfast choices with this catchy Telugu-English rhyme.",
    youtubeId: "5jXnS_n9J0c", // Placeholder ID for the song from the screenshot
  },
  {
    title: "Brush, Wash, Sleep Tight",
    description: "A gentle bedtime routine song about brushing teeth and winding down.",
    youtubeId: "Pz4w0_p1I1U",
  },
];

function Watch() {
  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <div className="max-w-7xl mx-auto">
          <h1 className="text-5xl font-black mb-8 text-center">
            Watch Educational Songs & Kids Adventures
          </h1>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {videos.map((video) => (
              <article
                key={video.title}
                className="bg-white p-4 rounded-[2rem] shadow-lg border border-border flex flex-col overflow-hidden"
              >
                <div className="aspect-video rounded-2xl overflow-hidden mb-4 bg-muted">
                  <iframe
                    className="w-full h-full"
                    src={`https://www.youtube.com/embed/${video.youtubeId}`}
                    title={video.title}
                    allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                    allowFullScreen
                  ></iframe>
                </div>
                <h2 className="text-2xl font-bold px-2">{video.title}</h2>
                <p className="px-2 pt-1 text-muted-foreground flex-grow">{video.description}</p>
                <div className="mt-6 px-2 pb-2 flex items-center justify-between">
                  <a
                    href="https://www.youtube.com/@TotoMimiTV"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-2 text-primary font-bold hover:underline"
                  >
                    <Play size={16} fill="currentColor" />
                    Watch on YouTube
                  </a>
                  <a
                    href="/learning-corner"
                    className="inline-flex items-center gap-2 text-accent font-bold hover:underline text-sm"
                  >
                    <FileText size={16} />
                    Free Printables
                  </a>
                </div>
              </article>
            ))}
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
