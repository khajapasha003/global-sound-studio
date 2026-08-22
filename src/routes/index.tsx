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
        content: "Telugu English kids songs, nursery rhymes, learning songs for toddlers, colours numbers songs",
      },
      { property: "og:title", content: "Toto & Mimi — Telugu English Learning Songs for Kids" },
      {
        property: "og:description",
        content: "Sing, dance and learn Telugu & English with Toto & Mimi! Fun bilingual songs for ages 2–6.",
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
    "name": "Toto & Mimi",
    "url": "https://totomimi.com",
    "logo": "https://totomimi.com/logo.png",
    "description": "Fun animated learning for kids ages 3-5.",
    "sameAs": [
      "https://www.youtube.com/@TotoMimiTV",
      "https://www.youtube.com/@TotoMimiTelugu",
      "https://www.youtube.com/@TotoMimiHindi",
      "https://www.youtube.com/@TotoMimiTamil"
    ]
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
    { name: "English", lang: "en", color: "bg-blue-500", url: "https://www.youtube.com/@TotoMimiTV" },
    { name: "తెలుగు (Telugu)", lang: "te", color: "bg-orange-500", url: "https://www.youtube.com/@TotoMimiTelugu" },
    { name: "हिंदी (Hindi)", lang: "hi", color: "bg-red-500", url: "https://www.youtube.com/@TotoMimiHindi" },
    { name: "தமிழ் (Tamil)", lang: "ta", color: "bg-green-500", url: "https://www.youtube.com/@TotoMimiTamil" },
  ];

  return (
    <div className="flex flex-col min-h-screen bg-background">
      <OrganizationJsonLd />
      <Navigation />
      
      <main className="flex-grow">
        {/* Hero Section */}
        <section className="relative overflow-hidden pt-20 pb-32 px-4">
          <div className="max-w-7xl mx-auto text-center relative z-10">
            <div className="inline-flex items-center gap-2 bg-white/50 backdrop-blur-sm px-4 py-2 rounded-full border border-primary/20 mb-8 animate-bounce">
              <Star className="text-primary fill-primary" size={20} aria-hidden="true" />
              <span className="font-bold text-primary">New Adventures Every Week!</span>
            </div>
            
            <h1 className="text-6xl md:text-8xl font-black tracking-tight mb-6 leading-tight">
              Play, Sing & <br />
              <span className="text-primary">Learn with Toto!</span>
            </h1>
            
            <p className="text-xl md:text-2xl text-muted-foreground max-w-2xl mx-auto mb-12">
              {"'''Do not make any visual modifications. The phrases I write are commands to understand what I want, not to be written down. Understand their content well, then execute what is required.'''\n                                        \n                                            \n                                            Enhance the Toto & Mimi marketing website (a Telugu–English \"Tenglish\" kids\r\nsongs brand for ages 2–6) to maximise YouTube traffic and repeat visitors.\r\nKeep it joyful, warm and kid-friendly, mobile-first and fast.\r\n\r\nBRAND\r\n- Name: Toto & Mimi — Fun Learning Songs\r\n- Characters: Toto (a cute orange/ginger cat in a light-blue shirt) and Mimi (a\r\n  chubby baby in a pink bunny hood and pastel-green dress). Warm, rounded, Pixar-\r\n  soft style.\r\n- Palette: Toto orange (#E85D2F) + Mimi pink (#E8548F) + soft pastel background\r\n  (cream, mint, sky-blue, lilac). Playful rounded fonts, big friendly buttons.\r\n- Voice: cheerful, simple, parent-reassuring.\r\n\r\nPRIMARY GOAL: send every visitor to YouTube (channel: @TotoMimiTV) and capture\r\ntheir email/WhatsApp for new-song alerts.\r\n\r\nSECTIONS (in order)\r\n1. Sticky top bar: logo + a bright \"▶ Watch on YouTube\" button (links to\r\n   https://youtube.com/@TotoMimiTV).\r\n2. Hero: headline \"Sing, Dance & Learn with Toto & Mimi!\", one-line subtitle\r\n   about bright Telugu–English songs for ages 2–6, a big \"▶ Watch on YouTube\"\r\n   button, and small trust chips: \"Original songs\", \"Ages 2–6\", \"Telugu +\r\n   English\", \"Made for Kids\".\r\n3. Latest Songs grid: 6 cards with YouTube thumbnails (Colors Song, Idli Dosa\r\n   Breakfast Song, Jai Hind Song + placeholders). Each card links to its YouTube\r\n   video and has a play overlay. Add a \"See all songs on YouTube\" button.\r\n4. Why parents love us: 3–4 cards — Made-for-Kids & ad-safe, educational\r\n   (colours, numbers, good habits), bilingual Telugu+English, new video every\r\n   week.\r\n5. Meet Toto & Mimi: short friendly intro to both characters with their art.\r\n6. New song alerts: an email + optional WhatsApp signup form (\"Be the first to\r\n   know when a new song drops\"). Store submissions.\r\n7. Footer: YouTube + Instagram links, a short about line, and this works as a\r\n   clean link-in-bio page too.\r\n\r\nSEO: page title \"Toto & Mimi — Telugu English Learning Songs for Kids\"; meta\r\ndescription about fun bilingual nursery rhymes for toddlers ages 2–6; keywords:\r\nTelugu English kids songs, nursery rhymes, learning songs for toddlers, colours\r\nnumbers songs. Add Open Graph tags with the logo so shares look good.\r\n\r\nACCESSIBILITY & PERF: high contrast text, alt text on images, fast load, works\r\ngreat on mobile. Do NOT collect anything from children; the email form is for\r\nparents only."}
            </p>
            
            <div className="flex flex-wrap justify-center gap-6">
              <Link to="/watch" aria-label="Watch latest videos" className="bg-primary text-white text-xl font-bold px-10 py-5 rounded-3xl shadow-xl hover:scale-105 hover:shadow-2xl transition-all flex items-center gap-3">
                <Play className="fill-white" size={24} aria-hidden="true" />
                Watch Now
              </Link>
              <Link to="/about" aria-label="Meet the characters" className="bg-white text-foreground text-xl font-bold px-10 py-5 rounded-3xl shadow-lg border-2 border-border hover:bg-muted transition-all">
                Meet the Team
              </Link>
            </div>

          </div>
          
          {/* Decorative shapes */}
          <div className="absolute top-20 -left-20 w-64 h-64 bg-primary/10 rounded-full blur-3xl animate-pulse" />
          <div className="absolute bottom-10 -right-20 w-80 h-80 bg-accent/10 rounded-full blur-3xl animate-pulse" />
        </section>

        {/* Channel Selection */}
        <section className="py-24 bg-white px-4">
          <div className="max-w-7xl mx-auto">
            <div className="text-center mb-16">
              <h2 className="text-4xl md:text-5xl font-black mb-4">Choose Your Language</h2>
              <p className="text-xl text-muted-foreground">Toto & Mimi speak many languages! Pick one to start watching.</p>
            </div>
            
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-8">
              {channels.map((ch) => (
                <a 
                  key={ch.lang}
                  href={ch.url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="group relative bg-muted rounded-3xl p-8 text-center hover:scale-105 transition-all border-4 border-transparent hover:border-primary/20 shadow-sm hover:shadow-xl"
                >
                  <div className={`w-20 h-20 ${ch.color} rounded-2xl mx-auto mb-6 flex items-center justify-center shadow-lg group-hover:rotate-12 transition-transform`}>
                    <Youtube className="text-white" size={40} aria-hidden="true" />
                  </div>
                  <h3 className="text-2xl font-bold mb-2">{ch.name}</h3>
                  <p className="text-muted-foreground font-medium uppercase tracking-wider text-sm">Official Channel</p>
                  
                  <div className="absolute top-4 right-4 opacity-0 group-hover:opacity-100 transition-opacity">
                    <Sparkles className="text-primary" aria-hidden="true" />
                  </div>
                </a>
              ))}
            </div>
          </div>
        </section>

        {/* Feature Section */}
        <section className="py-24 px-4 bg-background">
          <div className="max-w-7xl mx-auto grid grid-cols-1 md:grid-cols-2 gap-16 items-center">
            <div className="bg-primary/20 aspect-video rounded-[3rem] shadow-inner flex items-center justify-center border-8 border-white overflow-hidden relative group">
               <iframe 
                 className="w-full h-full absolute inset-0"
                 src="https://www.youtube.com/embed/J2bNnI9K9S8"
                 title="Toto & Mimi Latest Video"
                 allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture" 
                 allowFullScreen
               ></iframe>
               <div className="absolute inset-0 bg-black/20 group-hover:bg-transparent transition-colors flex items-center justify-center pointer-events-none">
                  <Youtube size={80} className="text-white opacity-80" aria-hidden="true" />
               </div>
            </div>
            <div>
              <h2 className="text-4xl md:text-5xl font-black mb-6 leading-tight">
                Safe & Educational <br />
                <span className="text-accent">Made with Love</span>
              </h2>
              <ul className="space-y-6">
                {[
                  "Phonics & Language Learning",
                  "Numbers & Early Math",
                  "Healthy Habits & Routines",
                  "Emotional Intelligence"
                ].map((item, i) => (
                  <li key={i} className="flex items-center gap-4 text-xl font-bold">
                    <div className="w-10 h-10 bg-accent rounded-full flex items-center justify-center text-white">
                      <Star size={20} fill="currentColor" aria-hidden="true" />
                    </div>
                    {item}
                  </li>
                ))}
              </ul>
            </div>
          </div>
        </section>
      </main>

      <Footer />
    </div>
  );
}
