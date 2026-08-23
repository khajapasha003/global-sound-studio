import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";
import Stripe from "stripe";

export const createCheckoutSession = createServerFn({ method: "POST" })
  .inputValidator((data) => z.object({ planName: z.string(), price: z.number() }).parse(data))
  .handler(async ({ data }) => {
    const stripeKey = process.env['STRIPE_SECRET_KEY'];
    if (!stripeKey) {
      // For development, simulate a session URL
      console.warn("STRIPE_SECRET_KEY not set, simulating checkout...");
      return { url: `/checkout-simulation?plan=${encodeURIComponent(data.planName)}` };
    }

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
            unit_amount: data.price * 100,
          },
          quantity: 1,
        },
      ],
      mode: "payment",
      success_url: `${process.env['SITE_URL'] || 'http://localhost:8080'}/parents?session_id={CHECKOUT_SESSION_ID}`,
      cancel_url: `${process.env['SITE_URL'] || 'http://localhost:8080'}/parents`,
    });

    return { url: session.url };
  });
