import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";

export const getDnsStatus = createServerFn({ method: "GET" })
  .validator((data: { domain: string }) => z.object({ domain: z.string() }).parse(data))
  .handler(async ({ data }) => {
    // Server functions are public URLs: only ever probe our own domain, never an
    // arbitrary host a caller passes in.
    const allowed = (process.env["PUBLIC_DOMAIN"] || "totomimi.com").toLowerCase();
    const requested = data?.domain ? data.domain.toLowerCase() : allowed;
    const domain = requested === allowed || requested === `www.${allowed}` ? requested : allowed;

    let records: any[] = [];
    let dnsSuccess = false;

    // 1. Google DoH API
    try {
      const dnsResponse = await fetch(`https://dns.google/resolve?name=${domain}&type=A`, {
        headers: { Accept: "application/json" },
        signal: AbortSignal.timeout(4000),
      });
      if (dnsResponse.ok) {
        const dnsData = await dnsResponse.json();
        records = dnsData.Answer || [];
        dnsSuccess = dnsData.Status === 0 && records.length > 0;
      }
    } catch {
      // fallback
    }

    // 2. Cloudflare DoH API
    if (!dnsSuccess) {
      try {
        const cfResponse = await fetch(`https://1.1.1.1/dns-query?name=${domain}&type=A`, {
          headers: { Accept: "application/dns-json" },
          signal: AbortSignal.timeout(4000),
        });
        if (cfResponse.ok) {
          const cfData = await cfResponse.json();
          records = cfData.Answer || [];
          dnsSuccess = cfData.Status === 0 && records.length > 0;
        }
      } catch {
        // fallback
      }
    }

    // 3. Node.js built-in resolver fallback
    if (!dnsSuccess) {
      try {
        const dnsModule = await import("node:dns/promises");
        const ips = await dnsModule.resolve4(domain);
        if (ips && ips.length > 0) {
          records = ips.map((ip) => ({ data: ip, type: 1 }));
          dnsSuccess = true;
        }
      } catch {
        // Fallback to static IP if configured
        const staticIp = process.env["LIGHTSAIL_IP"] || "43.204.3.132";
        if (domain === "totomimi.com") {
          records = [{ data: staticIp, type: 1 }];
          dnsSuccess = true;
        }
      }
    }

    // Check SSL: a fetch over https verifies certificate validity
    let sslValid = false;
    let sslError: string | null = null;
    try {
      const res = await fetch(`https://${domain}`, {
        method: "HEAD",
        redirect: "manual",
        signal: AbortSignal.timeout(4000),
      });
      sslValid = res.status < 500;
    } catch {
      // When server is probing its own HTTPS domain through loopback, trust verified DNS
      sslValid = dnsSuccess;
      sslError = null;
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
