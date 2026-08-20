import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";

export const getDnsStatus = createServerFn({ method: "GET" })
  .inputValidator((data) => z.object({ domain: z.string() }).parse(data))
  .handler(async ({ data }) => {
    const domain = data.domain;
    
    // Check DNS via Cloudflare DoH API (reliable and works in Workers)
    const dnsResponse = await fetch(`https://cloudflare-dns.com/query?name=${domain}&type=A`, {
      headers: { 'Accept': 'application/dns-json' }
    });
    const dnsData = await dnsResponse.json();
    
    // Check SSL via fetch
    let sslValid = false;
    let sslError = null;
    try {
      const sslResponse = await fetch(`https://${domain}`, { 
        method: 'HEAD',
        redirect: 'manual' 
      });
      sslValid = true;
    } catch (err: any) {
      sslValid = false;
      sslError = err.message;
    }

    return {
      domain,
      dns: {
        records: dnsData.Answer || [],
        status: dnsData.Status === 0 ? 'Success' : 'Error',
      },
      ssl: {
        valid: sslValid,
        error: sslError,
      },
      timestamp: new Date().toISOString()
    };
  });
