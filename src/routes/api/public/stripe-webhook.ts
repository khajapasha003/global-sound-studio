import { createFileRoute } from "@tanstack/react-router";
import Stripe from "stripe";
import { supabaseAdmin } from "@/integrations/supabase/client.server";

export const Route = createFileRoute("/api/public/stripe-webhook")({
  server: {
    handlers: {
      POST: async ({ request }) => {
        const stripeKey = process.env["STRIPE_SECRET_KEY"];
        const webhookSecret = process.env["STRIPE_WEBHOOK_SECRET"];
        if (!stripeKey || !webhookSecret) {
          console.error(
            "Stripe webhook called but STRIPE_SECRET_KEY / STRIPE_WEBHOOK_SECRET is not set",
          );
          return new Response("Webhook not configured", { status: 503 });
        }

        const signature = request.headers.get("stripe-signature");
        if (!signature) {
          return new Response("Missing Stripe signature", { status: 400 });
        }

        // Signature verification needs the raw body, not re-serialized JSON.
        const rawBody = await request.text();
        const stripe = new Stripe(stripeKey);
        let event: Stripe.Event;
        try {
          event = await stripe.webhooks.constructEventAsync(
            rawBody,
            signature,
            webhookSecret,
            undefined,
            Stripe.createSubtleCryptoProvider(),
          );
        } catch (err) {
          console.error("Stripe webhook signature verification failed:", err);
          return new Response("Invalid signature", { status: 400 });
        }

        if (event.type === "checkout.session.completed") {
          const session = event.data.object;
          const amount = (session.amount_total ?? 0) / 100;
          const { error } = await supabaseAdmin.from("events").insert({
            ts: new Date().toISOString(),
            level: "info",
            stage: "revenue",
            message: `Stripe Payment Received: $${amount}`,
          });
          if (error) {
            console.error("Failed to record Stripe payment:", error);
            // Non-2xx makes Stripe retry the delivery later.
            return new Response("Failed to record payment", { status: 500 });
          }
        }

        return new Response("ok", { status: 200 });
      },
    },
  },
});
