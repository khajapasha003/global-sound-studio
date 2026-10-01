import React, { useState } from "react";
import { useServerFn } from "@tanstack/react-start";
import { subscribeToNewsletter } from "@/lib/newsletter.functions";
import { toast } from "sonner";
import { Send, CheckCircle2 } from "lucide-react";

export function NewsletterForm() {
  const [email, setEmail] = useState("");
  const [whatsapp, setWhatsapp] = useState("");
  const [isSubmitting, setIsSubmitting] = useState(false);
  const [isSuccess, setIsSuccess] = useState(false);

  const subscribe = useServerFn(subscribeToNewsletter);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsSubmitting(true);

    try {
      await subscribe({ data: { email, whatsapp } });
      setIsSuccess(true);
      toast.success("Yay! You're on the list for new songs!");
      setEmail("");
      setWhatsapp("");
    } catch (err) {
      toast.error("Oops! Something went wrong. Please try again.");
    } finally {
      setIsSubmitting(false);
    }
  };

  if (isSuccess) {
    return (
      <div className="bg-white/90 backdrop-blur-sm p-8 rounded-[2.5rem] border-4 border-accent/20 text-center animate-in fade-in zoom-in duration-500">
        <div className="w-16 h-16 bg-accent rounded-full flex items-center justify-center mx-auto mb-4 text-white">
          <CheckCircle2 size={32} />
        </div>
        <h3 className="text-2xl font-black text-foreground mb-2">You're In!</h3>
        <p className="text-muted-foreground font-medium">
          We'll let you know the moment a new song drops. Get ready to dance!
        </p>
      </div>
    );
  }

  return (
    <form
      onSubmit={handleSubmit}
      className="bg-white/90 backdrop-blur-sm p-8 rounded-[2.5rem] border-4 border-primary/20 shadow-xl"
    >
      <div className="space-y-4">
        <div>
          <label htmlFor="email" className="block text-sm font-bold text-foreground mb-2 ml-2">
            Email Address (for parents)
          </label>
          <input
            id="email"
            type="email"
            required
            placeholder="parent@example.com"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            className="w-full px-6 py-4 rounded-2xl border-2 border-border focus:border-primary outline-none transition-colors font-medium"
          />
        </div>
        <div>
          <label htmlFor="whatsapp" className="block text-sm font-bold text-foreground mb-2 ml-2">
            WhatsApp Number (optional)
          </label>
          <input
            id="whatsapp"
            type="tel"
            placeholder="+91 ..."
            value={whatsapp}
            onChange={(e) => setWhatsapp(e.target.value)}
            className="w-full px-6 py-4 rounded-2xl border-2 border-border focus:border-primary outline-none transition-colors font-medium"
          />
        </div>
        <button
          type="submit"
          disabled={isSubmitting}
          className="w-full bg-accent hover:bg-accent/90 text-white font-black text-xl py-5 rounded-2xl shadow-lg hover:scale-[1.02] active:scale-[0.98] transition-all flex items-center justify-center gap-3 disabled:opacity-50"
        >
          {isSubmitting ? "Joining..." : "Get Song Alerts!"}
          <Send size={20} />
        </button>
      </div>
      <p className="mt-4 text-xs text-center text-muted-foreground font-medium">
        We respect your privacy. No spam, just songs!
      </p>
    </form>
  );
}
