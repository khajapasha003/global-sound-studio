import { createFileRoute, Link } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";

const UPDATED = "2 October 2026";
const EMAIL = "totomimi.official@gmail.com";

export const Route = createFileRoute("/terms")({
  head: () => ({
    meta: [
      { title: "Terms of Service — Toto & Mimi" },
      { name: "description", content: "The terms for using totomimi.com and Toto & Mimi content." },
      { property: "og:title", content: "Terms of Service — Toto & Mimi" },
      { property: "og:url", content: "https://totomimi.com/terms" },
    ],
    links: [{ rel: "canonical", href: "https://totomimi.com/terms" }],
  }),
  component: Terms,
});

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-3">
      <h2 className="text-2xl font-black">{title}</h2>
      <div className="space-y-3 text-lg text-muted-foreground leading-relaxed">{children}</div>
    </section>
  );
}

function Terms() {
  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <article className="max-w-3xl mx-auto space-y-10">
          <header className="space-y-2">
            <h1 className="text-4xl md:text-5xl font-black">Terms of Service</h1>
            <p className="text-muted-foreground">Last updated: {UPDATED}</p>
          </header>

          <Section title="Using this website">
            <p>
              By using totomimi.com you agree to these terms. The website is meant for parents and
              guardians; children should use it with an adult.
            </p>
          </Section>

          <Section title="Our songs and characters">
            <p>
              The Toto &amp; Mimi songs, videos, characters, artwork and printables belong to Toto
              &amp; Mimi. You may watch, sing along and use purchased printables at home or in a
              classroom. Please do not re-upload, resell or redistribute them without our written
              permission.
            </p>
          </Section>

          <Section title="Purchases">
            <p>
              Prices are shown before you pay, and payments are processed by Stripe. If something
              you bought does not work or you have a question about a charge, email{" "}
              <a className="text-primary font-bold" href={`mailto:${EMAIL}`}>
                {EMAIL}
              </a>{" "}
              and we will help.
            </p>
          </Section>

          <Section title="YouTube">
            <p>
              Our videos are published on YouTube, and our publishing tool uses the YouTube API
              Services. By watching our videos or using this site you agree to be bound by the{" "}
              <a
                className="text-primary font-bold"
                href="https://www.youtube.com/t/terms"
                target="_blank"
                rel="noopener noreferrer"
              >
                YouTube Terms of Service
              </a>
              .
            </p>
          </Section>

          <Section title="Privacy">
            <p>
              How we handle personal information is explained in our{" "}
              <Link to="/privacy" className="text-primary font-bold">
                Privacy Policy
              </Link>
              .
            </p>
          </Section>

          <Section title="No warranty">
            <p>
              We work hard to keep the site and content accurate and available, but they are
              provided as they are, without guarantees that they will always be error-free or
              uninterrupted.
            </p>
          </Section>

          <Section title="Changes and contact">
            <p>
              We may update these terms; the new version will be posted here with a new date.
              Questions:{" "}
              <a className="text-primary font-bold" href={`mailto:${EMAIL}`}>
                {EMAIL}
              </a>
              .
            </p>
          </Section>
        </article>
      </main>
      <Footer />
    </div>
  );
}
