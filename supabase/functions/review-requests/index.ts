// Sends the "how did we do?" Google review text a day after a job is completed.
// Runs every hour from the database scheduler. Texts go out automatically only when
// a texting service (Twilio) is connected AND the customer agreed to texts;
// everything else waits in the office dashboard for a one-tap send.
import { createClient } from "npm:@supabase/supabase-js@2";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });

function safeEqual(a: string, b: string) {
  if (!a || !b || a.length !== b.length) return false;
  let x = 0;
  for (let i = 0; i < a.length; i++) x |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return x === 0;
}

const e164 = (p: string) => {
  const d = (p || "").replace(/\D/g, "");
  if (d.length === 10) return "+1" + d;
  if (d.length === 11 && d.startsWith("1")) return "+" + d;
  return null;
};

function reviewText(name: string | null, business: string, url: string) {
  const first = String(name || "").trim().split(" ")[0];
  return `Hi${first ? " " + first : ""}, thanks for choosing ${business}! If you were happy with the work, a quick Google review helps a small local business a lot: ${url} Reply STOP to opt out.`;
}

Deno.serve(async (req) => {
  // the scheduler's key lives in a locked table only the server can read
  const { data: k } = await db.from("app_secrets").select("value").eq("name", "cron_key").maybeSingle();
  if (!safeEqual(req.headers.get("x-cron-key") || "", k?.value || "")) return new Response("forbidden", { status: 403 });

  const { data: s } = await db.from("settings").select("business_name, google_review_url, review_requests_on").eq("id", 1).single();
  if (!s?.review_requests_on || !s.google_review_url) return Response.json({ ok: true, skipped: "off" });

  const sid = Deno.env.get("TWILIO_ACCOUNT_SID"), tok = Deno.env.get("TWILIO_AUTH_TOKEN"), from = Deno.env.get("TWILIO_FROM");
  if (!sid || !tok || !from) return Response.json({ ok: true, skipped: "no texting service connected" });

  const { data: due } = await db.from("review_requests").select("*").eq("status", "pending").eq("ok_to_text", true)
    .lte("due_at", new Date().toISOString()).limit(25);
  let sent = 0, failed = 0;
  for (const r of due ?? []) {
    const to = e164(r.phone);
    if (!to) { await db.from("review_requests").update({ status: "failed", error: "bad phone number" }).eq("id", r.id); failed++; continue; }
    const body = new URLSearchParams({ To: to, From: from, Body: reviewText(r.name, s.business_name, s.google_review_url) });
    const res = await fetch(`https://api.twilio.com/2010-04-01/Accounts/${sid}/Messages.json`, {
      method: "POST", headers: { Authorization: "Basic " + btoa(`${sid}:${tok}`), "Content-Type": "application/x-www-form-urlencoded" }, body,
    });
    if (res.ok) {
      await db.from("review_requests").update({ status: "sent", sent_at: new Date().toISOString(), method: "auto text" }).eq("id", r.id);
      await db.from("activity").insert({ request_id: r.request_id, actor: "system", event: "Review request texted", detail: r.name });
      sent++;
    } else {
      const err = await res.json().catch(() => ({}));
      await db.from("review_requests").update({ status: "failed", error: String(err?.message || res.status).slice(0, 300) }).eq("id", r.id);
      failed++;
    }
  }
  return Response.json({ ok: true, sent, failed });
});
