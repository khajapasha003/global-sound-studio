import { createFileRoute } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";
import { Mail, MessageCircle } from "lucide-react";

export const Route = createFileRoute("/contact")({
  head: () => ({
    meta: [
      { title: "Contact Toto & Mimi — Let's Learn Together" },
      {
        name: "description",
        content:
          "Have feedback or collaboration ideas? Reach out to the Toto & Mimi team. We'd love to hear from you!",
      },
      { property: "og:title", content: "Contact Toto & Mimi — Let's Learn Together" },
      {
        property: "og:description",
        content: "Get in touch with the team behind Toto & Mimi.",
      },
      { property: "og:type", content: "website" },
      { property: "og:url", content: "https://totomimi.com/contact" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
    links: [{ rel: "canonical", href: "https://totomimi.com/contact" }],
  }),
  component: Contact,
});

function Contact() {
  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <div className="max-w-2xl mx-auto text-center">
          <h1 className="text-5xl font-black mb-8">Contact the Toto & Mimi Team</h1>
          <p className="text-xl text-muted-foreground mb-12">
            We love hearing from our viewers and their families. Reach out to us for collaborations,
            feedback, or just to say hi!
          </p>

          <div className="space-y-6">
            <a
              href="mailto:totomimi.official@gmail.com"
              className="flex items-center gap-6 p-8 bg-white rounded-[2rem] shadow-lg border border-border hover:scale-105 transition-transform text-left group"
            >
              <div className="w-16 h-16 bg-primary rounded-2xl flex items-center justify-center text-white shadow-md">
                <Mail size={32} aria-hidden="true" />
              </div>
              <div>
                <h3 className="text-2xl font-bold group-hover:text-primary transition-colors">
                  Email Us
                </h3>
                <p className="text-lg text-muted-foreground">totomimi.official@gmail.com</p>
              </div>
            </a>

            <div className="flex items-center gap-6 p-8 bg-white rounded-[2rem] shadow-lg border border-border text-left">
              <div className="w-16 h-16 bg-accent rounded-2xl flex items-center justify-center text-white shadow-md">
                <MessageCircle size={32} aria-hidden="true" />
              </div>
              <div>
                <h3 className="text-2xl font-bold">Social Media</h3>
                <p className="text-lg text-muted-foreground">@TotoMimiTV</p>
              </div>
            </div>
          </div>
        </div>
      </main>
      <Footer />
    </div>
  );
}
