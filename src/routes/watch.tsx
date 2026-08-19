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

function Watch() {
  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <div className="max-w-7xl mx-auto">
          <h1 className="text-5xl font-black mb-8 text-center">Watch Toto & Mimi</h1>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="bg-white p-4 rounded-[2rem] shadow-lg border border-border">
                <div className="aspect-video bg-muted rounded-2xl flex items-center justify-center mb-4">
                   <Play size={48} className="text-primary opacity-20" aria-hidden="true" />
                </div>
                <h3 className="text-2xl font-bold px-2">Fun Learning Song #{i}</h3>
              </div>
            ))}
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
