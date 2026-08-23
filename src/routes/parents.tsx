import { createFileRoute, Link } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";
import { ShieldCheck, Brain, Heart, Check } from "lucide-react";

export const Route = createFileRoute("/parents")({
  head: () => ({
    meta: [
      { title: "Parent Resources — Safety & Learning with Toto & Mimi" },
      {
        name: "description",
        content:
          "Explore our commitment to child safety, AI disclosure, and educational standards. Resources for parents and educators.",
      },
      { property: "og:title", content: "Parent Resources — Safety & Learning with Toto & Mimi" },
      {
        property: "og:description",
        content: "Information for parents about Toto & Mimi content.",
      },
      { property: "og:type", content: "website" },
      { property: "og:url", content: "https://totomimi.com/parents" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
    links: [{ rel: "canonical", href: "https://totomimi.com/parents" }],
  }),
  component: Parents,
});

function Parents() {
  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-5xl font-black mb-8 text-center">Safety & Educational Resources for Parents</h1>
          
          <div className="bg-white p-12 rounded-[3rem] shadow-xl border border-border mb-12">
            <h2 className="text-3xl font-bold mb-6 flex items-center gap-3">
              <ShieldCheck className="text-green-500" size={32} aria-hidden="true" />
              Our Commitment to Safety
            </h2>
            <p className="text-lg text-muted-foreground mb-8 leading-relaxed">
              At Toto & Mimi, we believe in creating a safe, wholesome environment for children 
              to learn and grow. Our content is carefully curated to be age-appropriate 
              and educational.
            </p>
            
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-8">
              <div className="p-6 bg-muted rounded-2xl">
                <Brain className="text-primary mb-4" size={32} aria-hidden="true" />
                <h3 className="font-bold text-xl mb-2">AI Disclosure</h3>
                <p className="text-muted-foreground">
                  We use AI-assisted tools to help create our animations and music, 
                  always under strict human creative direction and review.
                </p>
              </div>
              <div className="p-6 bg-muted rounded-2xl">
                <Heart className="text-accent mb-4" size={32} aria-hidden="true" />
                <h3 className="font-bold text-xl mb-2">No Ads for Kids</h3>
                <p className="text-muted-foreground">
                  Our official channel is marked as "Made for Kids," meaning we follow 
                  COPPA guidelines and prioritize child privacy.
                </p>
              </div>
            </div>
          </div>

          <div className="bg-gradient-to-br from-primary/10 to-accent/10 p-12 rounded-[3rem] shadow-xl border border-primary/20 mb-12 relative overflow-hidden">
            <div className="relative z-10">
              <h2 className="text-4xl font-black mb-6">Parent Premium</h2>
              <p className="text-xl text-muted-foreground mb-8 leading-relaxed font-medium">
                Get early access to our upcoming "Parent Premium" layer. 
                Experience Toto & Mimi without ads, download videos for offline play, 
                and get exclusive high-resolution printable activity kits.
              </p>
              
              <ul className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-10">
                {[
                  "Ad-free Video Stream",
                  "High-Res Offline Downloads",
                  "Monthly Activity Pack",
                  "Early Access to New Songs",
                ].map(feature => (
                  <li key={feature} className="flex items-center gap-3 font-bold">
                    <div className="w-6 h-6 bg-primary rounded-full flex items-center justify-center text-white">
                      <Check size={14} />
                    </div>
                    {feature}
                  </li>
                ))}
              </ul>

              <Link 
                to="/" 
                className="inline-flex bg-primary text-white text-xl font-black px-10 py-5 rounded-2xl shadow-lg hover:scale-105 transition-all"
              >
                Join the Waitlist
              </Link>
            </div>
            
            <div className="absolute top-0 right-0 w-64 h-64 bg-accent/20 rounded-full blur-3xl -mr-20 -mt-20" />
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
