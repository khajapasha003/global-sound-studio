import { createFileRoute } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";
import { Play } from "lucide-react";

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
    title: "The ABC Adventure Song",
    description: "Toto and Mimi hop through the alphabet, sounding out every letter along the way.",
  },
  {
    title: "Count to Ten with Mimi",
    description: "A bouncy counting song that turns ten carrots into a numbers game.",
  },
  {
    title: "Colours All Around Us",
    description: "Toto paints the meadow while naming red, blue, yellow and green.",
  },
  {
    title: "Brush, Wash, Sleep Tight",
    description: "A gentle bedtime routine song about brushing teeth and winding down.",
  },
];

function Watch() {
  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <div className="max-w-7xl mx-auto">
          <h1 className="text-5xl font-black mb-8 text-center">Watch Educational Songs & Kids Adventures</h1>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {videos.map((video) => (
              <article key={video.title} className="bg-white p-4 rounded-[2rem] shadow-lg border border-border flex flex-col">
                <div 
                  className="aspect-video bg-muted rounded-2xl flex items-center justify-center mb-4"
                  role="img"
                  aria-label={`Preview of ${video.title}`}
                >
                   <Play size={48} className="text-primary opacity-20" aria-hidden="true" />
                </div>
                <h2 className="text-2xl font-bold px-2">{video.title}</h2>
                <p className="px-2 pt-1 text-muted-foreground flex-grow">{video.description}</p>
                <div className="mt-6 px-2 pb-2">
                  <a 
                    href="https://www.youtube.com/@TotoAndMimiEnglish" 
                    target="_blank" 
                    rel="noopener noreferrer" 
                    className="inline-flex items-center gap-2 text-primary font-bold hover:underline"
                  >
                    <Play size={16} fill="currentColor" />
                    Watch on YouTube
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
