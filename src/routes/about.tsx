import { createFileRoute } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";

export const Route = createFileRoute("/about")({
  head: () => ({
    meta: [
      { title: "Meet Toto & Mimi — Our Animated Friends" },
      {
        name: "description",
        content:
          "Meet Toto the curious kitten and Mimi the energetic bunny! Learn about our characters and the love that goes into every episode.",
      },
      { property: "og:title", content: "Meet Toto & Mimi — Our Animated Friends" },
      {
        property: "og:description",
        content: "Discover the stories behind Toto and Mimi.",
      },
      { property: "og:type", content: "website" },
      { property: "og:url", content: "https://totomimi.com/about" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
    links: [{ rel: "canonical", href: "https://totomimi.com/about" }],
  }),
  component: About,
});

function About() {
  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-5xl font-black mb-12 text-center">
            Meet the Characters of Toto & Mimi
          </h1>

          <div className="space-y-16">
            <div className="flex flex-col md:row gap-12 items-center">
              <div
                className="w-64 h-64 bg-primary rounded-full shrink-0 flex items-center justify-center text-white text-6xl font-black shadow-xl"
                role="img"
                aria-label="Illustration of Toto the Kitten"
              >
                Toto
              </div>
              <div>
                <h2 className="text-4xl font-bold mb-4 text-primary">Toto the Kitten</h2>
                <p className="text-xl text-muted-foreground leading-relaxed">
                  Toto is an orange kitten who loves wearing his favorite blue kurta! He's curious,
                  kind, and always ready to learn something new through a song.
                </p>
              </div>
            </div>

            <div className="flex flex-col md:row-reverse gap-12 items-center">
              <div
                className="w-64 h-64 bg-accent rounded-full shrink-0 flex items-center justify-center text-white text-6xl font-black shadow-xl"
                role="img"
                aria-label="Illustration of Mimi the Bunny"
              >
                Mimi
              </div>
              <div>
                <h2 className="text-4xl font-bold mb-4 text-accent">Mimi</h2>
                <p className="text-xl text-muted-foreground leading-relaxed">
                  Mimi is Toto's best friend! With her pink bunny hood, she brings energy and
                  laughter to every adventure. She loves dancing and solving puzzles.
                </p>
              </div>
            </div>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
