import { createFileRoute } from '@tanstack/react-router'
import { supabaseAdmin } from '@/integrations/supabase/client.server'

export const Route = createFileRoute('/api/public/stripe-webhook')({
  server: {
    handlers: {
      POST: async ({ request }) => {
        // Stripe webhook implementation for Phase 7
        // In production: verify signature, then update revenue_usd in monetization_metrics
        try {
          const body = await request.json();
          const event = body.type;

          if (event === 'checkout.session.completed') {
            const amount = body.data.object.amount_total / 100;
            // Update SQLite through internal fetch or direct DB if shared
            // For now, logging to Supabase events
            await supabaseAdmin.from('events').insert({
              ts: new Date().toISOString(),
              level: 'info',
              stage: 'revenue',
              message: `Stripe Payment Received: $${amount}`
            });
          }

          return new Response('ok', { status: 200 });
        } catch (err) {
          return new Response('Webhook Error', { status: 400 });
        }
      }
    }
  }
})
