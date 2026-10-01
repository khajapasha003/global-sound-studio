import React, { useState, useEffect } from "react";
import {
  CheckCircle2,
  Circle,
  Settings,
  Music,
  PlusCircle,
  ArrowRight,
  ShieldCheck,
  Video,
} from "lucide-react";
import { supabase } from "@/integrations/supabase/client";

export function OnboardingWizard() {
  const [isOpen, setIsOpen] = useState(false);
  const [step, setStep] = useState(0);
  const [status, setStatus] = useState({
    youtube: false,
    apiKeys: false,
    firstSong: false,
  });

  useEffect(() => {
    const hasCompleted = localStorage.getItem("onboarding_completed");
    if (!hasCompleted) {
      setIsOpen(true);
      checkStatus();
    }
  }, []);

  const checkStatus = async () => {
    // Check API Keys (from our backend health check)
    try {
      const resp = await fetch(`http://${window.location.hostname}:8000/api/health`, {
        headers: { Accept: "application/json" },
      });
      if (resp.ok) {
        const data = await resp.json();
        const apiOk =
          data.services.claude.ok && data.services.leonardo.ok && data.services.kling.ok;
        const ytOk = data.services.youtube.ok;

        // Check first song from Supabase
        const { count } = await supabase.from("songs").select("*", { count: "exact", head: true });

        setStatus({
          youtube: ytOk,
          apiKeys: apiOk,
          firstSong: (count || 0) > 0,
        });
      }
    } catch (err) {
      console.error("Health check failed:", err);
    }
  };

  const steps = [
    {
      title: "Welcome to Control Center",
      description: "Let's get your production pipeline ready. This will only take a minute.",
      icon: ShieldCheck,
      action: () => setStep(1),
      button: "Start Setup",
    },
    {
      title: "Connect YouTube",
      description:
        "Place your `client_secret.json` in the `toto/` folder and run the authorization flow in the Settings tab.",
      icon: Settings,
      status: status.youtube,
      action: () => setStep(2),
      button: "Next Step",
    },
    {
      title: "API Credentials",
      description:
        "Ensure your Anthropic, Leonardo, and Kling keys are set in the environment or Settings tab.",
      icon: ShieldCheck,
      status: status.apiKeys,
      action: () => setStep(3),
      button: "Next Step",
    },
    {
      title: "Start Your First Song",
      description:
        "You're all set! Head over to the 'New Song' tab to start your first Toto & Mimi adventure.",
      icon: Music,
      status: status.firstSong,
      action: () => {
        localStorage.setItem("onboarding_completed", "true");
        setIsOpen(false);
      },
      button: "Let's Go!",
    },
  ];

  const currentStep = steps[step];

  if (!isOpen || !currentStep) return null;

  const Icon = currentStep.icon;

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-[100] p-4 backdrop-blur-sm">
      <div className="bg-white rounded-[2.5rem] w-full max-w-lg p-10 shadow-2xl relative overflow-hidden animate-in zoom-in-95 duration-200">
        <div className="absolute top-0 left-0 w-full h-2 bg-muted">
          <div
            className="h-full bg-primary transition-all duration-500"
            style={{ width: `${((step + 1) / steps.length) * 100}%` }}
          />
        </div>

        <div className="flex flex-col items-center text-center">
          <div className="w-20 h-20 bg-primary/10 rounded-3xl flex items-center justify-center text-primary mb-8 shadow-inner">
            <Icon size={40} strokeWidth={2.5} />
          </div>

          <h3 className="text-3xl font-black mb-4">{currentStep.title}</h3>
          <p className="text-muted-foreground font-medium text-lg leading-relaxed mb-10">
            {currentStep.description}
          </p>

          <div className="w-full space-y-4 mb-10">
            {steps.slice(1).map((s, i) => (
              <div
                key={i}
                className={`flex items-center gap-4 p-4 rounded-2xl border transition-colors ${s.status ? "bg-green-50 border-green-200" : "bg-muted/50 border-transparent"}`}
              >
                {s.status ? (
                  <CheckCircle2 className="text-green-500" size={20} />
                ) : (
                  <Circle className="text-muted-foreground/30" size={20} />
                )}
                <span
                  className={`font-bold text-sm ${s.status ? "text-green-700" : "text-muted-foreground"}`}
                >
                  {s.title}
                </span>
              </div>
            ))}
          </div>

          <button
            onClick={currentStep.action}
            className="w-full bg-primary text-white py-5 rounded-[1.25rem] font-black text-xl shadow-xl shadow-primary/20 hover:scale-[1.02] active:scale-[0.98] transition-all flex items-center justify-center gap-2 group"
          >
            {currentStep.button}
            <ArrowRight size={24} className="group-hover:translate-x-1 transition-transform" />
          </button>

          {step > 0 && (
            <button
              onClick={() => setStep(step - 1)}
              className="mt-6 text-sm font-bold text-muted-foreground hover:text-foreground transition-colors"
            >
              Back
            </button>
          )}
        </div>
      </div>
    </div>
  );
}
