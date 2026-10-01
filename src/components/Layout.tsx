import { Link } from "@tanstack/react-router";
import { Youtube, Mail, Heart, Play, ExternalLink, Instagram, Facebook } from "lucide-react";

export function Navigation() {
  return (
    <nav className="sticky top-0 z-50 bg-white/95 backdrop-blur-md border-b border-primary/10 shadow-sm">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-20 items-center">
          <Link to="/" className="flex items-center gap-2 group">
            <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center shadow-lg group-hover:rotate-6 transition-transform text-white font-bold text-xl">
              T
            </div>
            <div className="w-10 h-10 bg-accent rounded-xl flex items-center justify-center shadow-lg group-hover:-rotate-6 transition-transform text-white font-bold text-xl -ml-2">
              M
            </div>
            <span className="text-2xl font-black tracking-tight text-foreground ml-2 hidden sm:block">
              Toto <span className="text-primary">&</span> Mimi
            </span>
          </Link>

          <div className="flex items-center gap-4">
            <div className="hidden md:flex items-center gap-8 text-lg font-bold mr-4">
              <Link to="/" className="hover:text-primary transition-colors [&.active]:text-primary">
                Home
              </Link>
              <Link
                to="/video-hub"
                className="hover:text-primary transition-colors [&.active]:text-primary"
              >
                Videos
              </Link>
              <Link
                to="/learning-corner"
                className="hover:text-primary transition-colors [&.active]:text-primary"
              >
                Learning Corner
              </Link>
              <Link
                to="/about"
                className="hover:text-primary transition-colors [&.active]:text-primary"
              >
                Meet Them
              </Link>
            </div>
            <a
              href="https://youtube.com/@TotoMimiTV"
              target="_blank"
              rel="noopener noreferrer"
              className="bg-primary text-white px-6 py-2.5 rounded-2xl font-black shadow-lg hover:scale-105 hover:shadow-primary/20 transition-all flex items-center gap-2"
            >
              <Play className="fill-white" size={18} />
              <span>Watch on YouTube</span>
            </a>
            <div className="flex items-center gap-3">
              <a
                href="https://instagram.com/totomimikids"
                target="_blank"
                rel="noopener noreferrer"
                className="w-10 h-10 bg-primary/10 rounded-xl flex items-center justify-center text-primary hover:bg-primary hover:text-white transition-all shadow-sm"
              >
                <Instagram size={20} />
              </a>
              <a
                href="https://facebook.com/totomimikids"
                target="_blank"
                rel="noopener noreferrer"
                className="w-10 h-10 bg-primary/10 rounded-xl flex items-center justify-center text-primary hover:bg-primary hover:text-white transition-all shadow-sm"
              >
                <Facebook size={20} />
              </a>
            </div>
          </div>
        </div>
      </div>
    </nav>
  );
}

export function Footer() {
  return (
    <footer className="bg-white border-t border-primary/10 pt-20 pb-12 relative group">
      <Link
        to="/dashboard"
        className="absolute bottom-4 right-4 opacity-0 group-hover:opacity-20 text-[10px] hover:opacity-100 transition-opacity"
      >
        Admin
      </Link>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-16 mb-16">
          <div className="col-span-1 md:col-span-2">
            <div className="flex items-center gap-2 mb-6">
              <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center text-white font-bold text-xl shadow-lg">
                T
              </div>
              <div className="w-10 h-10 bg-accent rounded-xl flex items-center justify-center text-white font-bold text-xl shadow-lg -ml-2">
                M
              </div>
              <span className="text-2xl font-black tracking-tight ml-2">Toto & Mimi</span>
            </div>
            <p className="text-muted-foreground text-xl max-w-sm font-medium leading-relaxed">
              Making learning fun for kids through colorful Telugu–English animation and catchy
              songs. Join the adventure!
            </p>
          </div>
          <div>
            <h3 className="font-black text-xl mb-6">Explore</h3>
            <ul className="space-y-4 font-bold text-lg">
              <li>
                <a
                  href="https://youtube.com/@TotoMimiTV"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-muted-foreground hover:text-primary transition-colors flex items-center gap-2"
                >
                  <Youtube size={20} /> Watch on YouTube
                </a>
              </li>
              <li>
                <Link
                  to="/about"
                  className="text-muted-foreground hover:text-primary transition-colors"
                >
                  Meet the Characters
                </Link>
              </li>
              <li>
                <Link
                  to="/learning-corner"
                  className="text-muted-foreground hover:text-primary transition-colors"
                >
                  Learning Corner
                </Link>
              </li>
              <li>
                <Link
                  to="/parents"
                  className="text-muted-foreground hover:text-primary transition-colors"
                >
                  Parent Resources
                </Link>
              </li>
              <li>
                <Link to="/" className="text-muted-foreground hover:text-primary transition-colors">
                  Home Page
                </Link>
              </li>
            </ul>
          </div>
          <div>
            <h3 className="font-black text-xl mb-6">Parent Alerts</h3>
            <ul className="space-y-4 font-bold text-lg">
              <li>
                <a
                  href="https://instagram.com/totomimikids"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-muted-foreground hover:text-primary transition-colors flex items-center gap-2"
                >
                  <Instagram size={20} /> Instagram Updates
                </a>
              </li>
              <li>
                <a
                  href="https://facebook.com/totomimikids"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="text-muted-foreground hover:text-primary transition-colors flex items-center gap-2"
                >
                  <Facebook size={20} /> Facebook Community
                </a>
              </li>
              <li>
                <a
                  href="mailto:totomimi.official@gmail.com"
                  className="text-muted-foreground hover:text-primary transition-colors flex items-center gap-2"
                >
                  <Mail size={20} /> Email Support
                </a>
              </li>
            </ul>
          </div>
        </div>
        <div className="border-t border-primary/10 pt-12 flex flex-col md:flex-row justify-between items-center gap-6 text-base text-muted-foreground font-medium">
          <p>© {new Date().getFullYear()} Toto & Mimi — Fun Learning Songs.</p>
          <div className="flex items-center gap-2">
            Made with <Heart size={20} className="text-accent fill-accent" /> for kids everywhere
          </div>
        </div>
      </div>
    </footer>
  );
}
