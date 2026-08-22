import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";
import { supabase } from "@/integrations/supabase/client";

export const subscribeToNewsletter = createServerFn({ method: "POST" })
  .inputValidator((data) => 
    z.object({
      email: z.string().email(),
      whatsapp: z.string().optional(),
    }).parse(data)
  )
  .handler(async ({ data }) => {
    // We use dynamic import to avoid potential type issues with generated supabase client during build
    const { supabase } = await import("@/integrations/supabase/client");
    
    const { error } = await supabase
      .from("newsletter_subscriptions" as any)
      .insert([
        { 
          email: data.email, 
          whatsapp: data.whatsapp,
          source: 'marketing_site'
        }
      ]);

    if (error) {
      console.error("Newsletter subscription error:", error);
      throw new Error("Failed to subscribe");
    }

    return { success: true };
  });
