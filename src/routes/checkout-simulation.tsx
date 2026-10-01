import { createFileRoute } from "@tanstack/react-router";

export const Route = createFileRoute("/checkout-simulation")({
  // Read the plan through the router so this also renders on the server,
  // where `window` doesn't exist.
  validateSearch: (search: Record<string, unknown>) => ({
    plan: typeof search["plan"] === "string" ? search["plan"] : undefined,
  }),
  component: function CheckoutSimulation() {
    const { plan } = Route.useSearch();

    return (
      <div className="min-h-screen flex items-center justify-center bg-muted/30 p-4">
        <div className="max-w-md w-full bg-white rounded-[2rem] p-12 shadow-xl text-center border-2 border-primary/20">
          <div className="w-20 h-20 bg-primary/10 rounded-full flex items-center justify-center mx-auto mb-8 text-primary">
            <span className="text-4xl">💳</span>
          </div>
          <h1 className="text-3xl font-black mb-4">Checkout Simulation</h1>
          <p className="text-muted-foreground font-bold mb-8">
            You are subscribing to <span className="text-primary">{plan}</span>.
          </p>
          <div className="space-y-4">
            <button
              onClick={() => (window.location.href = "/parents?session_id=mock_success")}
              className="w-full bg-primary text-white font-black py-4 rounded-xl shadow-lg hover:scale-[1.02] transition-all"
            >
              Simulate Successful Payment
            </button>
            <button
              onClick={() => (window.location.href = "/parents")}
              className="w-full bg-muted text-muted-foreground font-bold py-4 rounded-xl hover:bg-muted/80 transition-all"
            >
              Cancel
            </button>
          </div>
          <p className="mt-8 text-[10px] font-bold text-muted-foreground uppercase tracking-widest">
            Production mode requires STRIPE_SECRET_KEY
          </p>
        </div>
      </div>
    );
  },
});
