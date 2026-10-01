import { createFileRoute, Link } from "@tanstack/react-router";
import { Navigation, Footer } from "../components/Layout";
import { FileText, Download, Star, Search, Printer, Palette } from "lucide-react";

export const Route = createFileRoute("/learning-corner")({
  head: () => ({
    meta: [
      { title: "Learning Corner — Telugu English Activity Sheets | Toto & Mimi" },
      {
        name: "description",
        content:
          "Download free Telugu and English printable activity sheets, coloring pages, and learning materials for your kids.",
      },
      { property: "og:title", content: "Learning Corner — Free Kids Printables | Toto & Mimi" },
      {
        property: "og:description",
        content: "Bilingual learning materials and fun activity sheets for toddlers.",
      },
      { property: "og:type", content: "website" },
      { property: "og:url", content: "https://totomimi.com/learning-corner" },
    ],
    links: [{ rel: "canonical", href: "https://totomimi.com/learning-corner" }],
  }),
  component: LearningCorner,
});

function LearningCorner() {
  const activities = [
    {
      title: "Colors Coloring Sheet",
      description: "Match colors with Toto the cat in this fun coloring page.",
      type: "Coloring Page",
      icon: <Palette className="text-pink-500" />,
      tags: ["Colors", "Telugu", "English"],
      link: "#",
    },
    {
      title: "Number Tracing (1-10)",
      description: "Learn to write numbers with Mimi's help.",
      type: "Worksheet",
      icon: <FileText className="text-blue-500" />,
      tags: ["Numbers", "Math"],
      link: "#",
    },
    {
      title: "Telugu Alphabet Chart",
      description: "A beautiful printable chart for the Telugu Varnamala.",
      type: "Poster",
      icon: <Star className="text-orange-500" />,
      tags: ["Telugu", "Language"],
      link: "#",
    },
  ];

  return (
    <div className="flex flex-col min-h-screen bg-background text-foreground">
      <Navigation />
      <main className="flex-grow py-16 px-4">
        <div className="max-w-7xl mx-auto">
          <header className="text-center mb-16">
            <h1 className="text-5xl md:text-6xl font-black mb-6">Learning Corner</h1>
            <p className="text-xl text-muted-foreground max-w-2xl mx-auto font-medium">
              Free printable activity sheets and learning materials to complement our songs. Helping
              your child learn Telugu and English through play!
            </p>
          </header>

          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-8 mb-16">
            {activities.map((item, i) => (
              <div
                key={i}
                className="bg-white rounded-[2.5rem] p-8 shadow-xl border border-primary/5 hover:shadow-2xl transition-all group"
              >
                <div className="w-16 h-16 bg-muted rounded-2xl flex items-center justify-center mb-6 group-hover:scale-110 transition-transform">
                  {item.icon}
                </div>
                <div className="flex gap-2 mb-4">
                  {item.tags.map((tag) => (
                    <span
                      key={tag}
                      className="text-xs font-bold px-3 py-1 bg-primary/10 text-primary rounded-full"
                    >
                      {tag}
                    </span>
                  ))}
                </div>
                <h3 className="text-2xl font-black mb-2">{item.title}</h3>
                <p className="text-muted-foreground mb-8 font-medium">{item.description}</p>
                <button className="w-full bg-primary text-white font-black py-4 rounded-2xl flex items-center justify-center gap-2 hover:bg-primary/90 transition-colors shadow-lg shadow-primary/20">
                  <Download size={20} />
                  Download PDF
                </button>
              </div>
            ))}
          </div>

          {/* SEO Optimized Section */}
          <section className="bg-orange-50/50 rounded-[3rem] p-12 text-center border-2 border-dashed border-primary/20">
            <h2 className="text-3xl font-black mb-4">Looking for something specific?</h2>
            <p className="text-lg text-muted-foreground mb-8 font-medium">
              We are constantly adding new Telugu learning materials. Search by topic or language!
            </p>
            <div className="max-w-md mx-auto relative">
              <input
                type="text"
                placeholder="Search topics (e.g. Animals, Numbers...)"
                className="w-full bg-white border-2 border-primary/10 rounded-2xl py-4 px-6 pl-12 font-medium focus:outline-none focus:border-primary transition-colors"
              />
              <Search
                className="absolute left-4 top-1/2 -translate-y-1/2 text-muted-foreground"
                size={20}
              />
            </div>
          </section>
        </div>
      </main>
      <Footer />
    </div>
  );
}
