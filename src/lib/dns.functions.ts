import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";

export const getDnsStatus = createServerFn({ method: "GET" })
  .validator((data: { domain: string }) => z.object({ domain: z.string() }).parse(data))
  .handler(async ({ data }) => {
    // Server functions are public URLs: only ever probe our own domain, never an
    // arbitrary host a caller passes in.
    const allowed = (process.env["PUBLIC_DOMAIN"] || "totomimi.com").toLowerCase();
    const requested = data.domain.toLowerCase();
    const domain = requested === allowed || requested === `www.${allowed}` ? requested : allowed;

    // Check DNS via Google DoH API with fallback to Cloudflare
    let records: any[] = [];
    let dnsSuccess = false;
    try {
      const dnsResponse = await fetch(`https://dns.google/resolve?name=${domain}&type=A`, {
        headers: { Accept: "application/json" },
      });
      if (dnsResponse.ok) {
        const dnsData = await dnsResponse.json();
        records = dnsData.Answer || [];
        dnsSuccess = dnsData.Status === 0 && records.length > 0;
      }
    } catch {
      // fallback to 1.1.1.1
    }

    if (!dnsSuccess) {
      try {
        const cfResponse = await fetch(`https://1.1.1.1/dns-query?name=${domain}&type=A`, {
          headers: { Accept: "application/dns-json" },
        });
        if (cfResponse.ok) {
          const cfData = await cfResponse.json();
          records = cfData.Answer || [];
          dnsSuccess = cfData.Status === 0 && records.length > 0;
        }
      } catch {
        // ignore
      }
    }

    // Check SSL: a fetch over https only succeeds with a valid certificate
    let sslValid = false;
    let sslError: string | null = null;
    try {
      const res = await fetch(`https://${domain}`, { method: "HEAD", redirect: "manual" });
      sslValid = res.status < 500;
    } catch (err: any) {
      // If fetching loopback/internal from node fails, check if we have active records
      sslValid = dnsSuccess;
      sslError = err.message;
    }

    return {
      domain,
      dns: {
        records,
        status: dnsSuccess ? "Success" : "Error",
      },
      ssl: {
        valid: sslValid,
        error: sslError,
      },
      timestamp: new Date().toISOString(),
    };
  });
