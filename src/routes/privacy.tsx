import { createFileRoute } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";

const UPDATED = "2 October 2026";
const EMAIL = "totomimi.official@gmail.com";

export const Route = createFileRoute("/privacy")({
  head: () => ({
    meta: [
      { title: "Privacy Policy — Toto & Mimi" },
      {
        name: "description",
        content: "What Toto & Mimi collects on totomimi.com, why, and how to ask us to delete it.",
      },
      { property: "og:title", content: "Privacy Policy — Toto & Mimi" },
      { property: "og:url", content: "https://totomimi.com/privacy" },
    ],
    links: [{ rel: "canonical", href: "https://totomimi.com/privacy" }],
  }),
  component: Privacy,
});

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <section className="space-y-3">
      <h2 className="text-2xl font-black">{title}</h2>
      <div className="space-y-3 text-lg text-muted-foreground leading-relaxed">{children}</div>
    </section>
  );
}

function Privacy() {
  return (
    <div className="flex flex-col min-h-screen bg-background">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <article className="max-w-3xl mx-auto space-y-10">
          <header className="space-y-2">
            <h1 className="text-4xl md:text-5xl font-black">Privacy Policy</h1>
            <p className="text-muted-foreground">Last updated: {UPDATED}</p>
          </header>

          <Section title="Who we are">
            <p>
              Toto &amp; Mimi makes bilingual learning songs for young children and publishes them
              on YouTube and on totomimi.com. This policy explains what this website collects and
              how it is used. Questions:{" "}
              <a className="text-primary font-bold" href={`mailto:${EMAIL}`}>
                {EMAIL}
              </a>
              .
            </p>
          </Section>

          <Section title="This site is for parents">
            <p>
              Our videos are made for children, but the forms and purchases on this website are for
              parents and guardians. We do not knowingly collect personal information from children
              under 13. If you believe a child has sent us personal information, email us and we
              will delete it.
            </p>
          </Section>

          <Section title="What we collect">
            <ul className="list-disc pl-6 space-y-2">
              <li>
                <strong>Newsletter:</strong> the email address, and the WhatsApp number if you add
                one, that you enter to hear about new songs.
              </li>
              <li>
                <strong>Purchases:</strong> payments are handled by Stripe. We receive the plan you
                bought and the email you gave Stripe; we never see or store your card number.
              </li>
              <li>
                <strong>Site usage:</strong> simple events such as which page or button was used, to
                learn which songs and pages help families. These are not used to build profiles or
                for advertising.
              </li>
              <li>
                <strong>Emails you send us:</strong> kept only to answer you.
              </li>
            </ul>
          </Section>

          <Section title="How we use it">
            <p>
              To send the updates you asked for, deliver what you bought, answer messages and
              improve our songs and website. We do not sell or rent personal information, and we do
              not show third-party ads on this website.
            </p>
          </Section>

          <Section title="Services we rely on">
            <ul className="list-disc pl-6 space-y-2">
              <li>Supabase (database for newsletter sign-ups and site usage events)</li>
              <li>Stripe (payments)</li>
              <li>
                YouTube (videos embedded on this site are played by YouTube under the{" "}
                <a
                  className="text-primary font-bold"
                  href="https://policies.google.com/privacy"
                  target="_blank"
                  rel="noopener noreferrer"
                >
                  Google Privacy Policy
                </a>
                )
              </li>
            </ul>
          </Section>

          <Section title="Our YouTube and Google connection (YouTube API Services)">
            <p>
              Our publishing tool, Toto &amp; Mimi Studio, uses the YouTube API Services. It is
              used only by the owner of the Toto &amp; Mimi channel, to upload our own videos to
              that channel and to read that channel&apos;s own statistics. We do not ask visitors to
              sign in with Google and we do not access any visitor&apos;s Google or YouTube account.
            </p>
            <p className="mt-3">
              By using our videos and this site you are also bound by the{" "}
              <a
                className="text-primary font-bold"
                href="https://www.youtube.com/t/terms"
                target="_blank"
                rel="noopener noreferrer"
              >
                YouTube Terms of Service
              </a>
              , and Google&apos;s handling of data is described in the{" "}
              <a
                className="text-primary font-bold"
                href="https://policies.google.com/privacy"
                target="_blank"
                rel="noopener noreferrer"
              >
                Google Privacy Policy
              </a>
              .
            </p>
            <p className="mt-3">
              The only YouTube data our tool stores is about our own channel: video IDs, titles,
              publish times and view statistics. Statistics are refreshed regularly and are not
              kept for longer than 30 days without being refreshed. Access given to our tool can be
              revoked at any time on the{" "}
              <a
                className="text-primary font-bold"
                href="https://security.google.com/settings/security/permissions"
                target="_blank"
                rel="noopener noreferrer"
              >
                Google security settings page
              </a>
              ; to have any stored data deleted, email{" "}
              <a className="text-primary font-bold" href={`mailto:${EMAIL}`}>
                {EMAIL}
              </a>{" "}
              and we delete it within 7 days.
            </p>
          </Section>

          <Section title="Keeping and deleting your data">
            <p>
              We keep newsletter details until you unsubscribe or ask us to delete them, and
              purchase records as long as the law requires. To see, correct or delete your
              information, email{" "}
              <a className="text-primary font-bold" href={`mailto:${EMAIL}`}>
                {EMAIL}
              </a>
              .
            </p>
          </Section>

          <Section title="Changes">
            <p>
              If this policy changes, the new version will be posted on this page with a new date.
            </p>
          </Section>
        </article>
      </main>
      <Footer />
    </div>
  );
}
