// Stripe webhook: records card payments automatically.
// Stripe calls this after a customer pays. The signature check proves it really came from Stripe.
import { createClient } from "npm:@supabase/supabase-js@2";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });

async function hmacHex(secret: string, payload: string) {
  const key = await crypto.subtle.importKey("raw", new TextEncoder().encode(secret), { name: "HMAC", hash: "SHA-256" }, false, ["sign"]);
  const sig = await crypto.subtle.sign("HMAC", key, new TextEncoder().encode(payload));
  return [...new Uint8Array(sig)].map((b) => b.toString(16).padStart(2, "0")).join("");
}

function safeEqual(a: string, b: string) {
  if (a.length !== b.length) return false;
  let r = 0;
  for (let i = 0; i < a.length; i++) r |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return r === 0;
}

async function verify(raw: string, header: string | null, secret: string) {
  if (!header) return false;
  const parts = Object.fromEntries(header.split(",").map((kv) => kv.split("=") as [string, string]).filter((p) => p.length === 2 && p[0] === "t"));
  const t = parts.t;
  const v1s = header.split(",").filter((kv) => kv.startsWith("v1=")).map((kv) => kv.slice(3));
  if (!t || !v1s.length) return false;
  if (Math.abs(Date.now() / 1000 - Number(t)) > 600) return false; // reject old replays
  const expected = await hmacHex(secret, `${t}.${raw}`);
  return v1s.some((v) => safeEqual(v, expected));
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return new Response("Method not allowed", { status: 405 });
  const secret = Deno.env.get("STRIPE_WEBHOOK_SECRET");
  if (!secret) return new Response("Webhook secret not set", { status: 500 });
  const raw = await req.text();
  if (!(await verify(raw, req.headers.get("stripe-signature"), secret))) return new Response("Bad signature", { status: 400 });

  const event = JSON.parse(raw);
  if (event.type !== "checkout.session.completed" && event.type !== "checkout.session.async_payment_succeeded") {
    return new Response("ignored", { status: 200 });
  }
  const s = event.data.object;
  if (s.payment_status !== "paid") return new Response("not paid yet", { status: 200 });
  const invoiceId = s.metadata?.invoice_id || s.client_reference_id;
  if (!invoiceId) return new Response("no invoice", { status: 200 });

  const amount = Math.round(Number(s.amount_total)) / 100;
  // stripe_session_id is unique, so a repeated webhook can't record the payment twice
  const { error } = await db.from("payments").insert({ invoice_id: invoiceId, amount, method: "card", stripe_session_id: s.id, note: "Stripe card payment" });
  if (error && !String(error.message).includes("duplicate")) return new Response("db error", { status: 500 });
  if (error) return new Response("already recorded", { status: 200 });

  const { data: inv } = await db.from("invoices").select("id, kind, request_id, number").eq("id", invoiceId).single();
  const { data: tot } = await db.from("invoice_totals").select("total, paid").eq("invoice_id", invoiceId).single();
  if (inv && tot) {
    const full = Number(tot.paid) >= Number(tot.total) - 0.005;
    await db.from("invoices").update({ status: full ? "paid" : "partial", paid_at: full ? new Date().toISOString() : null }).eq("id", invoiceId);
    if (full && inv.kind === "final") await db.from("requests").update({ status: "paid" }).eq("id", inv.request_id);
    await db.from("activity").insert({ request_id: inv.request_id, actor: "customer", event: "Card payment received", detail: `$${amount.toFixed(2)} on invoice #${inv.number}` });
  }
  return new Response("ok", { status: 200 });
});
