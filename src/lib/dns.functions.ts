import { createServerFn } from "@tanstack/react-start";
import { z } from "zod";
import { supabaseAdmin } from "@/integrations/supabase/client.server";
import { requireSupabaseAuth } from "@/integrations/supabase/auth-middleware";

// These functions use the service-role client, which bypasses RLS, so every one
// of them must first confirm the caller is an admin.
async function assertAdmin(userId: string) {
  const { data, error } = await supabaseAdmin
    .from("user_roles")
    .select("role")
    .eq("user_id", userId)
    .eq("role", "admin")
    .maybeSingle();
  if (error || !data) {
    throw new Error("Forbidden: admin access required");
  }
}

// Only bare hostnames, so the server can't be pointed at arbitrary URLs.
const domainSchema = z
  .string()
  .trim()
  .toLowerCase()
  .regex(/^(?=.{1,253}$)([a-z0-9]([a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/, "Invalid domain");

export const getDnsStatus = createServerFn({ method: "GET" })
  .middleware([requireSupabaseAuth])
  .inputValidator((data) => z.object({ domain: domainSchema }).parse(data))
  .handler(async ({ data, context }) => {
    await assertAdmin(context.userId);
    const domain = data.domain;

    // Check DNS via Cloudflare DoH API
    const dnsResponse = await fetch(
      `https://cloudflare-dns.com/query?name=${encodeURIComponent(domain)}&type=A`,
      {
        headers: { Accept: "application/dns-json" },
      },
    );
    const dnsData = await dnsResponse.json();
    const currentIp = dnsData.Answer?.[0]?.data || null;

    // Check SSL via fetch
    let sslValid = false;
    let sslError = null;
    try {
      const sslResponse = await fetch(`https://${domain}`, {
        method: "HEAD",
        redirect: "manual",
      });
      sslValid = true;
    } catch (err: any) {
      sslValid = false;
      sslError = err.message;
    }

    // Background check for alerts (Only on server)
    try {
      const { data: config } = await supabaseAdmin
        .from("dns_alert_configs")
        .select("*")
        .eq("domain", domain)
        .single();

      if (config) {
        let needsAlert = false;
        let alertMessage = "";

        if (config.alert_on_dns_change && config.last_known_ip !== currentIp && currentIp) {
          needsAlert = true;
          alertMessage += `DNS IP changed from ${config.last_known_ip} to ${currentIp}. `;
        }

        if (config.alert_on_ssl_failure && config.last_known_ssl_valid !== sslValid && !sslValid) {
          needsAlert = true;
          alertMessage += `SSL verification failed: ${sslError || "Unknown error"}. `;
        }

        if (needsAlert) {
          // Trigger alerts
          await supabaseAdmin.from("audit_logs").insert({
            action: "DNS_ALERT",
            resource: domain,
            payload: { message: alertMessage, currentIp, sslValid, sslError },
          });
        }

        // Update last known state
        await supabaseAdmin
          .from("dns_alert_configs")
          .update({
            last_known_ip: currentIp,
            last_known_ssl_valid: sslValid,
            updated_at: new Date().toISOString(),
          })
          .eq("id", config.id);
      }
    } catch (e) {
      console.error("DNS Alert processing error:", e);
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

export const getDnsAlertConfig = createServerFn({ method: "GET" })
  .middleware([requireSupabaseAuth])
  .inputValidator((data) => z.object({ domain: domainSchema }).parse(data))
  .handler(async ({ data, context }) => {
    await assertAdmin(context.userId);
    const { data: config, error } = await supabaseAdmin
      .from("dns_alert_configs")
      .select("*")
      .eq("domain", data.domain)
      .single();

    if (error && error.code !== "PGRST116") throw error;
    return config || null;
  });

export const updateDnsAlertConfig = createServerFn({ method: "POST" })
  .middleware([requireSupabaseAuth])
  .inputValidator((data) =>
    z
      .object({
        id: z.string().optional(),
        domain: domainSchema,
        email_alerts_enabled: z.boolean(),
        email_recipients: z.array(z.string().email()),
        webhook_alerts_enabled: z.boolean(),
        webhook_urls: z.array(z.string().url().startsWith("https://")),
        alert_on_dns_change: z.boolean(),
        alert_on_ssl_failure: z.boolean(),
      })
      .parse(data),
  )
  .handler(async ({ data, context }) => {
    await assertAdmin(context.userId);
    const { id, ...updates } = data;
    if (id) {
      const { error } = await supabaseAdmin
        .from("dns_alert_configs")
        .update({ ...updates, updated_at: new Date().toISOString() })
        .eq("id", id);
      if (error) throw error;
    } else {
      const { error } = await supabaseAdmin.from("dns_alert_configs").insert([updates]);
      if (error) throw error;
    }
    return { success: true };
  });

export const getVpsHealth = createServerFn({ method: "GET" })
  .middleware([requireSupabaseAuth])
  .handler(async ({ context }) => {
    await assertAdmin(context.userId);
    // This connects to the FastAPI backend running on Lightsail (proxied through Nginx)
    const API_HOST = "http://localhost:8000"; // Internal in sandbox or relative in prod
    try {
      const response = await fetch(`${API_HOST}/api/health/status`);
      if (!response.ok) throw new Error("VPS Health check failed");
      return await response.json();
    } catch (err: any) {
      return { error: err.message, status: "offline" };
    }
  });
