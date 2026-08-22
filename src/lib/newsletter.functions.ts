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
    const { error } = await supabase
      .from("newsletter_subscriptions")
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
