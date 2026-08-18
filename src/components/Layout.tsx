import { Link } from "@tanstack/react-router";
import { Youtube, Mail, Heart, Play } from "lucide-react";

export function Navigation() {
  return (
    <nav className="sticky top-0 z-50 bg-white/80 backdrop-blur-md border-b border-border">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between h-20 items-center">
          <Link to="/" className="flex items-center gap-2 group">
            <div className="w-10 h-10 bg-primary rounded-xl flex items-center justify-center shadow-lg group-hover:scale-110 transition-transform text-primary-foreground font-bold text-xl">
              TM
            </div>
            <span className="text-2xl font-bold tracking-tight text-foreground">
              Toto <span className="text-primary">&</span> Mimi
            </span>
          </Link>
          <div className="hidden md:flex items-center gap-8 text-lg font-medium">
            <Link to="/" className="hover:text-primary transition-colors [&.active]:text-primary">Home</Link>
            <Link to="/watch" className="hover:text-primary transition-colors [&.active]:text-primary">Watch</Link>
            <Link to="/about" className="hover:text-primary transition-colors [&.active]:text-primary">About</Link>
            <Link to="/parents" className="hover:text-primary transition-colors [&.active]:text-primary">For Parents</Link>
            <Link 
              to="/contact" 
              className="bg-accent text-accent-foreground px-6 py-2 rounded-full font-bold shadow-md hover:scale-105 transition-all flex items-center gap-2 [&.active]:ring-2 ring-accent ring-offset-2"
            >
              <Mail size={18} />
              Contact
            </Link>
          </div>
        </div>
      </div>
    </nav>
  );
}

export function Footer() {
  return (
    <footer className="bg-white border-t border-border pt-16 pb-8 relative group">
      <Link 
        to="/dashboard" 
        className="absolute bottom-4 right-4 opacity-0 group-hover:opacity-20 text-[10px] hover:opacity-100 transition-opacity"
      >
        Admin
      </Link>
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="grid grid-cols-1 md:grid-cols-4 gap-12 mb-12">
          <div className="col-span-1 md:col-span-2">
            <div className="flex items-center gap-2 mb-4">
              <div className="w-8 h-8 bg-primary rounded-lg flex items-center justify-center text-primary-foreground font-bold text-sm">
                TM
              </div>
              <span className="text-xl font-bold tracking-tight">Toto & Mimi</span>
            </div>
            <p className="text-muted-foreground text-lg max-w-sm">
              Making learning fun for kids through colorful animation and catchy songs. Join the adventure today!
            </p>
          </div>
          <div>
            <h3 className="font-bold text-lg mb-4">Explore</h3>
            <ul className="space-y-2">
              <li><Link to="/watch" className="text-muted-foreground hover:text-primary transition-colors">Watch Videos</Link></li>
              <li><Link to="/about" className="text-muted-foreground hover:text-primary transition-colors">Meet the Characters</Link></li>
              <li><Link to="/parents" className="text-muted-foreground hover:text-primary transition-colors">Parent Resources</Link></li>
            </ul>
          </div>
          <div>
            <h3 className="font-bold text-lg mb-4">Connect</h3>
            <ul className="space-y-2">
              <li><a href="mailto:totomimi.official@gmail.com" className="text-muted-foreground hover:text-primary transition-colors">Email Us</a></li>
              <li><a href="https://www.youtube.com/@TotoAndMimiEnglish" target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-primary transition-colors">YouTube</a></li>
              <li><a href="https://instagram.com/totomimiofficial" target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-primary transition-colors">Instagram</a></li>
            </ul>
          </div>
        </div>
        <div className="border-t border-border pt-8 flex flex-col md:row justify-between items-center gap-4 text-sm text-muted-foreground">
          <p>© {new Date().getFullYear()} Toto & Mimi. All rights reserved.</p>
          <div className="flex items-center gap-1">
            Made with <Heart size={14} className="text-accent fill-accent" /> for kids everywhere
          </div>
        </div>
      </div>
    </footer>
  );
}
