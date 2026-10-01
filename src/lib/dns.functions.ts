import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";

export const getDnsStatus = createServerFn({ method: "GET" })
  .inputValidator((data) => z.object({ domain: z.string() }).parse(data))
  .handler(async ({ data }) => {
    // Server functions are public URLs: only ever probe our own domain, never an
    // arbitrary host a caller passes in.
    const allowed = (process.env["PUBLIC_DOMAIN"] || "totomimi.com").toLowerCase();
    const requested = data.domain.toLowerCase();
    const domain = requested === allowed || requested === `www.${allowed}` ? requested : allowed;

    // Check DNS via Cloudflare DoH API
    const dnsResponse = await fetch(`https://cloudflare-dns.com/query?name=${domain}&type=A`, {
      headers: { Accept: "application/dns-json" },
    });
    const dnsData = await dnsResponse.json();

    // Check SSL: a fetch over https only succeeds with a valid certificate
    let sslValid = false;
    let sslError: string | null = null;
    try {
      await fetch(`https://${domain}`, { method: "HEAD", redirect: "manual" });
      sslValid = true;
    } catch (err: any) {
      sslValid = false;
      sslError = err.message;
    }

    return {
      domain,
      dns: {
        records: dnsData.Answer || [],
        status: dnsData.Status === 0 ? "Success" : "Error",
      },
      ssl: {
        valid: sslValid,
        error: sslError,
      },
      timestamp: new Date().toISOString(),
    };
  });
