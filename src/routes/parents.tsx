import { createFileRoute, Link } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";
import { ShieldCheck, Brain, Heart, Check, Loader2, Sparkles, Users } from "lucide-react";
import { useState, useEffect } from "react";
import { useServerFn } from "@tanstack/react-start";
import { createCheckoutSession, type PlanName } from "@/lib/payments.functions";
import { supabase } from "@/integrations/supabase/client";

type AnalyticsEvent = {
  event_type: string;
  page: string;
  element_id: string | null;
  metadata: any;
  ts: string;
};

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

const PARENT_HEADLINES = [
  "Safety & Educational Resources for Parents",
  "Empowering Parents with Safe, Fun Learning",
  "Your Child's Safety is Our #1 Priority",
  "The Ultimate Bilingual Learning Hub for Kids",
];

function Parents() {
  const [loadingPlan, setLoadingPlan] = useState<string | null>(null);
  // Server and first client render must match (hydration), so start with the
  // first headline and pick the A/B variant only after mounting.
  const [headline, setHeadline] = useState(PARENT_HEADLINES[0]);
  useEffect(() => {
    setHeadline(PARENT_HEADLINES[Math.floor(Math.random() * PARENT_HEADLINES.length)]);
  }, []);
  const checkout = useServerFn(createCheckoutSession);

  const handleBuy = async (plan: { name: string; price: number }) => {
    setLoadingPlan(plan.name);
    try {
      const { url } = await checkout({ data: { planName: plan.name as PlanName } });
      if (url) {
        const event: AnalyticsEvent = {
          event_type: "conversion_start",
          page: "/parents",
          element_id: `buy_${plan.name}`,
          metadata: plan,
          ts: new Date().toISOString(),
        };
        await (supabase.from("analytics_events" as any) as any).insert(event);
        window.location.href = url;
      }
    } catch (err) {
      console.error("Checkout failed", err);
      alert("Failed to initiate checkout. Please try again.");
    } finally {
      setLoadingPlan(null);
    }
  };

  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <div className="max-w-4xl mx-auto">
          <h1 className="text-5xl font-black mb-8 text-center">{headline}</h1>

          <div className="bg-white p-12 rounded-[3rem] shadow-xl border border-border mb-12">
            <h2 className="text-3xl font-bold mb-6 flex items-center gap-3">
              <ShieldCheck className="text-green-500" size={32} aria-hidden="true" />
              Our Commitment to Safety
            </h2>
            <p className="text-lg text-muted-foreground mb-8 leading-relaxed">
              At Toto & Mimi, we believe in creating a safe, wholesome environment for children to
              learn and grow. Our content is carefully curated to be age-appropriate and
              educational.
            </p>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-8">
              <div className="p-6 bg-muted rounded-2xl">
                <Brain className="text-primary mb-4" size={32} aria-hidden="true" />
                <h3 className="font-bold text-xl mb-2">AI Disclosure</h3>
                <p className="text-muted-foreground">
                  We use AI-assisted tools to help create our animations and music, always under
                  strict human creative direction and review.
                </p>
              </div>
              <div className="p-6 bg-muted rounded-2xl">
                <Heart className="text-accent mb-4" size={32} aria-hidden="true" />
                <h3 className="font-bold text-xl mb-2">No Ads for Kids</h3>
                <p className="text-muted-foreground">
                  Our official channel is marked as "Made for Kids," meaning we follow COPPA
                  guidelines and prioritize child privacy.
                </p>
              </div>
            </div>
          </div>

          <div className="bg-gradient-to-br from-primary/10 to-accent/10 p-12 rounded-[3rem] shadow-xl border border-primary/20 mb-12 relative overflow-hidden">
            <div className="relative z-10">
              <h2 className="text-4xl font-black mb-6">Parent Premium</h2>
              <p className="text-xl text-muted-foreground mb-8 leading-relaxed font-medium">
                Get instant access to ad-free downloads, exclusive printable activity kits, and
                early access to all new songs.
              </p>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-8 mb-12">
                {[
                  {
                    name: "Digital Pack",
                    price: 9,
                    desc: "Single high-res activity kit + 5 songs.",
                    features: ["HD Printables", "Bilingual Lyrics", "MP3 Downloads"],
                  },
                  {
                    name: "Parent Pro",
                    price: 29,
                    desc: "Full access to all current songs and kits.",
                    features: ["All Songs Ad-Free", "Full Printable Library", "Offline Play App"],
                  },
                  {
                    name: "Annual Plus",
                    price: 99,
                    desc: "One year of unlimited content and updates.",
                    features: ["Everything in Pro", "Personalized Shoutout", "New Kits Monthly"],
                  },
                ].map((plan) => (
                  <div
                    key={plan.name}
                    className="bg-white/80 backdrop-blur-sm p-8 rounded-[2rem] border-2 border-primary/20 hover:border-primary transition-colors flex flex-col"
                  >
                    <h3 className="text-2xl font-bold mb-2">{plan.name}</h3>
                    <div className="text-3xl font-black text-primary mb-4">${plan.price}</div>
                    <p className="text-sm text-muted-foreground mb-6 flex-grow">{plan.desc}</p>
                    <ul className="space-y-3 mb-8">
                      {plan.features.map((f) => (
                        <li key={f} className="flex items-center gap-2 text-sm font-bold">
                          <Check size={16} className="text-green-500" />
                          {f}
                        </li>
                      ))}
                    </ul>
                    <button
                      onClick={() => handleBuy(plan)}
                      disabled={loadingPlan !== null}
                      className="w-full bg-primary text-white font-bold py-4 rounded-xl shadow-md hover:scale-105 transition-all disabled:opacity-50 flex items-center justify-center gap-2"
                    >
                      {loadingPlan === plan.name ? (
                        <>
                          <Loader2 className="animate-spin" size={20} />
                          Processing...
                        </>
                      ) : (
                        "Buy Now"
                      )}
                    </button>
                  </div>
                ))}
              </div>

              <div className="text-center">
                <p className="text-muted-foreground mb-4">Want to try before you buy?</p>
                <Link
                  to="/learning-corner"
                  className="text-primary font-black text-lg hover:underline inline-flex items-center gap-2"
                >
                  Download Free Samples <Check size={20} />
                </Link>
              </div>
            </div>

            <div className="mt-12 bg-white/50 backdrop-blur-sm p-8 rounded-[2rem] border-2 border-accent/20">
              <h3 className="text-2xl font-black mb-4 flex items-center gap-2">
                <Users className="text-accent" size={24} />
                Invite a Friend, Get a Free Pack!
              </h3>
              <p className="text-muted-foreground mb-6 font-medium">
                Help other parents find safe bilingual content. If 3 friends join the waitlist or
                buy a pack, you'll receive a **Premium Digital Pack** for free!
              </p>
              <div className="flex flex-col sm:flex-row gap-4">
                <input
                  type="text"
                  readOnly
                  value="https://totomimi.com/parents?ref=your-unique-id"
                  className="flex-grow bg-white border border-border px-6 py-4 rounded-xl text-sm font-bold text-muted-foreground focus:outline-none"
                />
                <button
                  onClick={async () => {
                    const event = {
                      event_type: "referral_link_copy",
                      page: "/parents",
                      element_id: "referral_share",
                      metadata: { user_id: "demo" },
                      ts: new Date().toISOString(),
                    };
                    await (supabase.from("analytics_events" as any) as any).insert(event);
                    navigator.clipboard.writeText(
                      "https://totomimi.com/parents?ref=your-unique-id",
                    );
                    alert("Referral link copied to clipboard!");
                  }}
                  className="bg-accent text-white font-black px-8 py-4 rounded-xl shadow-md hover:scale-105 transition-all"
                >
                  Copy Link
                </button>
              </div>
            </div>

            <div className="absolute top-0 right-0 w-64 h-64 bg-accent/20 rounded-full blur-3xl -mr-20 -mt-20" />
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
