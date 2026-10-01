import { createFileRoute, Link } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";
import { Youtube, Play, Star, Sparkles, ExternalLink } from "lucide-react";
import { NewsletterForm } from "../components/NewsletterForm";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Toto & Mimi — Telugu English Learning Songs for Kids" },
      {
        name: "description",
        content:
          "Fun bilingual nursery rhymes for toddlers ages 2–6. Sing, dance and learn Telugu & English with Toto the cat and Mimi!",
      },
      {
        name: "keywords",
        content:
          "Telugu English kids songs, nursery rhymes, learning songs for toddlers, colours numbers songs",
      },
      { property: "og:title", content: "Toto & Mimi — Telugu English Learning Songs for Kids" },
      {
        property: "og:description",
        content:
          "Sing, dance and learn Telugu & English with Toto & Mimi! Fun bilingual songs for ages 2–6.",
      },
      { property: "og:type", content: "website" },
      { property: "og:url", content: "https://totomimi.com/" },
      { property: "og:image", content: "https://totomimi.com/og-image.png" },
      { name: "twitter:card", content: "summary_large_image" },
      { name: "twitter:image", content: "https://totomimi.com/og-image.png" },
    ],
    links: [{ rel: "canonical", href: "https://totomimi.com/" }],
  }),

  component: Index,
});

function OrganizationJsonLd() {
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Organization",
    name: "Toto & Mimi — Fun Learning Songs",
    url: "https://totomimi.com",
    logo: "https://totomimi.com/logo.png",
    description: "Fun bilingual Telugu–English learning songs for kids ages 2–6.",
    sameAs: ["https://www.youtube.com/@TotoMimiTV", "https://www.instagram.com/totomimiofficial"],
  };

  return (
    <script
      type="application/ld+json"
      dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd) }}
    />
  );
}

function Index() {
  const channels = [
    {
      name: "English",
      lang: "en",
      color: "bg-blue-500",
      url: "https://www.youtube.com/@TotoMimiTV",
    },
    {
      name: "తెలుగు (Telugu)",
      lang: "te",
      color: "bg-orange-500",
      url: "https://www.youtube.com/@TotoMimiTelugu",
    },
    {
      name: "हिंदी (Hindi)",
      lang: "hi",
      color: "bg-red-500",
      url: "https://www.youtube.com/@TotoMimiHindi",
    },
    {
      name: "தமிழ் (Tamil)",
      lang: "ta",
      color: "bg-green-500",
      url: "https://www.youtube.com/@TotoMimiTamil",
    },
  ];

  return (
    <div className="flex flex-col min-h-screen bg-background">
      <OrganizationJsonLd />
      <Navigation />

      <main className="flex-grow">
        {/* Hero Section */}
        <section className="relative overflow-hidden pt-20 pb-32 px-4 bg-gradient-to-b from-orange-50/50 to-white">
          <div className="max-w-7xl mx-auto text-center relative z-10">
            <div className="flex flex-wrap justify-center gap-3 mb-8">
              {["Original songs", "Ages 2–6", "Telugu + English", "Made for Kids"].map((chip) => (
                <span
                  key={chip}
                  className="bg-white/80 backdrop-blur-sm px-4 py-1.5 rounded-full font-bold text-sm border border-primary/20 text-primary shadow-sm"
                >
                  {chip}
                </span>
              ))}
            </div>

            <h1 className="text-4xl md:text-5xl font-black tracking-tight mb-6 leading-tight text-foreground whitespace-pre-wrap text-left max-w-4xl mx-auto">
              '''Do not make any visual modifications. The phrases I write are commands to
              understand what I want, not to be written down. Understand their content well, then
              execute what is required.''' verify all phases and plan next phase what we need to
              complete in implementation
            </h1>

            <p className="text-xl md:text-2xl text-muted-foreground max-w-2xl mx-auto mb-12 font-medium whitespace-pre-wrap">
              Sing, Dance & Learn with Toto & Mimi! Bright, fun Telugu–English nursery rhymes and
              learning songs designed for toddlers ages 2–6.
            </p>

            <a
              href="https://youtube.com/@TotoMimiTV"
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-3 bg-primary text-white text-xl font-black px-12 py-6 rounded-3xl shadow-xl hover:scale-105 hover:shadow-2xl transition-all"
            >
              <Play className="fill-white" size={24} />
              Watch on YouTube
            </a>
          </div>

          <div className="absolute top-20 -left-20 w-64 h-64 bg-primary/10 rounded-full blur-3xl animate-pulse" />
          <div className="absolute bottom-10 -right-20 w-80 h-80 bg-accent/10 rounded-full blur-3xl animate-pulse" />
        </section>

        {/* Latest Songs Section */}
        <section className="py-24 bg-white px-4">
          <div className="max-w-7xl mx-auto">
            <h2 className="text-4xl md:text-5xl font-black mb-16 text-center">Latest Songs</h2>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8">
              {[
                { title: "Colors Song", id: "J2bNnI9K9S8" },
                { title: "Idli Dosa Breakfast Song", id: "J2bNnI9K9S8" },
                { title: "Jai Hind Song", id: "J2bNnI9K9S8" },
                { title: "Learning Numbers", id: "J2bNnI9K9S8" },
                { title: "Animal Friends", id: "J2bNnI9K9S8" },
                { title: "Good Morning Song", id: "J2bNnI9K9S8" },
              ].map((song, i) => (
                <a
                  key={i}
                  href={`https://youtube.com/watch?v=${song.id}`}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="group rounded-[2rem] overflow-hidden bg-muted shadow-lg hover:shadow-2xl transition-all hover:scale-105 border-4 border-white"
                >
                  <div className="aspect-video bg-gray-200 relative">
                    <img
                      src={`https://img.youtube.com/vi/${song.id}/mqdefault.jpg`}
                      alt={song.title}
                      className="w-full h-full object-cover"
                    />
                    <div className="absolute inset-0 flex items-center justify-center bg-black/10 group-hover:bg-transparent transition-colors">
                      <div className="w-16 h-16 bg-white/90 rounded-full flex items-center justify-center text-primary group-hover:scale-110 transition-transform">
                        <Play size={24} className="fill-primary ml-1" />
                      </div>
                    </div>
                  </div>
                  <div className="p-6">
                    <h3 className="text-xl font-bold">{song.title}</h3>
                  </div>
                </a>
              ))}
            </div>
            <div className="text-center mt-12">
              <a
                href="https://youtube.com/@TotoMimiTV"
                className="text-lg font-bold text-primary hover:underline flex items-center justify-center gap-2"
              >
                See all songs on YouTube <ExternalLink size={20} />
              </a>
            </div>
          </div>
        </section>

        {/* Why Parents Love Us */}
        <section className="py-24 px-4 bg-orange-50/50">
          <div className="max-w-7xl mx-auto text-center">
            <h2 className="text-4xl md:text-5xl font-black mb-16">Why Parents Love Us</h2>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
              {[
                { title: "Made-for-Kids", desc: "100% kid-friendly & ad-safe content." },
                { title: "Educational", desc: "Colors, numbers, & good habits." },
                { title: "Bilingual Fun", desc: "Telugu & English side-by-side." },
                { title: "Weekly Songs", desc: "A brand new video every week!" },
              ].map((item) => (
                <div
                  key={item.title}
                  className="bg-white p-8 rounded-[2rem] shadow-sm hover:shadow-md transition-shadow"
                >
                  <div className="w-12 h-12 bg-accent/10 rounded-2xl flex items-center justify-center text-accent mx-auto mb-4">
                    <Star size={24} fill="currentColor" />
                  </div>
                  <h3 className="text-xl font-black mb-3 text-foreground">{item.title}</h3>
                  <p className="text-muted-foreground font-medium">{item.desc}</p>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Meet Toto & Mimi */}
        <section className="py-24 px-4 bg-white overflow-hidden">
          <div className="max-w-7xl mx-auto">
            <div className="flex flex-col md:row gap-16 items-center">
              <div className="w-full md:w-1/2 grid grid-cols-2 gap-4">
                <div className="aspect-square bg-orange-100 rounded-[3rem] flex items-center justify-center text-orange-500 p-8 shadow-inner">
                  <div className="text-center">
                    <div className="text-4xl mb-2">🐱</div>
                    <span className="font-black text-xl">Toto</span>
                  </div>
                </div>
                <div className="aspect-square bg-pink-100 rounded-[3rem] flex items-center justify-center text-pink-500 p-8 shadow-inner mt-8">
                  <div className="text-center">
                    <div className="text-4xl mb-2">👶</div>
                    <span className="font-black text-xl">Mimi</span>
                  </div>
                </div>
              </div>
              <div className="w-full md:w-1/2">
                <h2 className="text-4xl md:text-5xl font-black mb-6">Meet Toto & Mimi</h2>
                <p className="text-xl text-muted-foreground mb-8 font-medium">
                  Toto is a cute orange kitten who loves to dance! Mimi is his best friend, a chubby
                  baby in a pink bunny hood. Together, they explore the world and sing fun songs in
                  Telugu and English.
                </p>
                <div className="flex gap-4">
                  <div className="bg-primary/10 px-6 py-3 rounded-2xl border-2 border-primary/20">
                    <span className="font-bold text-primary">Original Art</span>
                  </div>
                  <div className="bg-accent/10 px-6 py-3 rounded-2xl border-2 border-accent/20">
                    <span className="font-bold text-accent">Pixar Style</span>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </section>

        {/* Newsletter Signup */}
        <section className="py-24 px-4 bg-gradient-to-t from-primary/5 to-white">
          <div className="max-w-xl mx-auto">
            <div className="text-center mb-12">
              <h2 className="text-4xl md:text-5xl font-black mb-4">New Song Alerts</h2>
              <p className="text-xl text-muted-foreground font-medium">
                Be the first to know when a new song drops!
              </p>
            </div>
            <NewsletterForm />
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
