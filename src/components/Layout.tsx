import { Link } from "@tanstack/react-router";
import { Youtube, Mail, Heart, Play, ExternalLink } from "lucide-react";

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
              <Link to="/" className="hover:text-primary transition-colors [&.active]:text-primary">Home</Link>
              <Link to="/about" className="hover:text-primary transition-colors [&.active]:text-primary">Meet Them</Link>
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
              <li><a href="https://www.youtube.com/@TotoMimiTV" target="_blank" rel="noopener noreferrer" className="text-muted-foreground hover:text-primary transition-colors">YouTube</a></li>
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
