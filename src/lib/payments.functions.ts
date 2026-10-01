import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";
import Stripe from "stripe";

// Prices live on the server so the browser can't choose what it pays.
// Amounts are in cents.
const PLAN_PRICES_CENTS = {
  "Digital Pack": 900,
  "Parent Pro": 2900,
  "Annual Plus": 9900,
} as const;

export type PlanName = keyof typeof PLAN_PRICES_CENTS;

const planNames = Object.keys(PLAN_PRICES_CENTS) as [PlanName, ...PlanName[]];

export const createCheckoutSession = createServerFn({ method: "POST" })
  .inputValidator((data) => z.object({ planName: z.enum(planNames) }).parse(data))
  .handler(async ({ data }) => {
    const stripeKey = process.env["STRIPE_SECRET_KEY"];
    if (!stripeKey) {
      // For development, simulate a session URL
      console.warn("STRIPE_SECRET_KEY not set, simulating checkout...");
      return { url: `/checkout-simulation?plan=${encodeURIComponent(data.planName)}` };
    }

    const siteUrl = process.env["SITE_URL"] || "http://localhost:8080";
    const stripe = new Stripe(stripeKey);
    const session = await stripe.checkout.sessions.create({
      payment_method_types: ["card"],
      line_items: [
        {
          price_data: {
            currency: "usd",
            product_data: {
              name: `Toto & Mimi: ${data.planName}`,
            },
            unit_amount: PLAN_PRICES_CENTS[data.planName],
          },
          quantity: 1,
        },
      ],
      metadata: { plan: data.planName },
      mode: "payment",
      success_url: `${siteUrl}/parents?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${siteUrl}/parents`,
    });

    return { url: session.url };
  });
