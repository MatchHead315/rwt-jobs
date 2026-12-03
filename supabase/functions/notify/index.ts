// Emails the customer when something on their job changes.
// Called by database triggers (via notify_customer) with the shared cron key.
// One email per event: customer_notifications has a unique (request_id, kind, ref).
import { createClient } from "npm:@supabase/supabase-js@2";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const json = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { "Content-Type": "application/json" } });
const esc = (t: string) => String(t ?? "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
const money = (n: number) => "$" + Number(n || 0).toFixed(2).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
const TZ = "America/New_York";
const day = (d: string) => new Date(d.length === 10 ? d + "T12:00:00" : d).toLocaleDateString("en-US", { timeZone: TZ, weekday: "long", month: "long", day: "numeric" });
const dayTime = (d: string) => new Date(d).toLocaleString("en-US", { timeZone: TZ, weekday: "long", month: "long", day: "numeric", hour: "numeric", minute: "2-digit" });

function page(s: { business_name: string; business_phone: string }, first: string, lines: string[], button: { href: string; label: string }, extra = "") {
  const tel = String(s.business_phone || "").replace(/\D/g, "");
  return `<div style="max-width:560px;margin:0 auto;font:16px/1.5 Arial,sans-serif;color:#000">
<p style="font-weight:800;letter-spacing:.5px;text-transform:uppercase;margin:0 0 16px">${esc(s.business_name)}</p>
<p>Hi${first ? " " + esc(first) : ""},</p>
${lines.map((l) => `<p>${l}</p>`).join("\n")}
<a href="${button.href}" style="display:block;text-align:center;padding:16px 18px;margin:18px 0;font:700 18px Arial,sans-serif;text-decoration:none;border:2px solid #000;border-radius:8px;background:#000;color:#fff">${esc(button.label)}</a>
${extra}
<p>Questions? Call or text <a href="tel:+1${tel}" style="color:#000">${esc(s.business_phone)}</a>, or just reply to this email.</p>
<p style="font-size:13px;color:#666;border-top:1px solid #ddd;padding-top:10px">You're getting this because you asked ${esc(s.business_name)} to look at a job. Don't want these updates? Reply "stop" and we'll turn them off.</p>
</div>`;
}

// Work order email to the sub when a job is scheduled (or its date or sub changes).
// deno-lint-ignore no-explicit-any
async function subWorkOrder(rid: string, ref: string, mark: (s: string, d?: string) => any) {
  const [jid, subId] = ref.split(":");
  const { data: j } = await db.from("jobs").select("token, status, scheduled_start, scheduled_end, instructions, sub_id, subcontractors(name, email, active), requests(number, work_types, properties(address, town))").eq("id", jid).single();
  if (!j || j.status !== "scheduled" || !j.scheduled_start || j.sub_id !== subId) { await mark("skipped", "job no longer scheduled for this sub"); return json({ ok: true }); }
  // deno-lint-ignore no-explicit-any
  const sub = j.subcontractors as any, r = j.requests as any;
  if (!sub?.email) { await mark("skipped", "sub has no email"); return json({ ok: true }); }
  if (sub.active === false) { await mark("skipped", "sub inactive"); return json({ ok: true }); }
  const key = Deno.env.get("RESEND_API_KEY");
  if (!key) { await mark("skipped", "email not set up"); return json({ ok: true }); }
  const { data: s } = await db.from("settings").select("business_name, business_phone, business_email, app_url").eq("id", 1).single();
  const url = `${String(s!.app_url || "").replace(/\/$/, "")}/#/w/${j.token}`;
  const where = [r?.properties?.address, r?.properties?.town].filter(Boolean).join(", ");
  const first = String(sub.name || "").split(" ")[0];
  const subject = `Work order: job #${r?.number} · ${day(j.scheduled_start)}`;
  const lines = [
    `You're scheduled for <strong>${esc(dayTime(j.scheduled_start))}</strong> at <strong>${esc(where)}</strong>.`,
    `${(r?.work_types || []).length ? `Work: ${esc(r.work_types.join(", "))}<br>` : ""}${j.instructions ? `Notes: ${esc(j.instructions)}` : ""}`,
    `The work order has the full scope, the parts to bring, the map pin and directions. Add before and after photos there and mark it complete when you're done.`,
  ].filter((l) => l.trim());
  const tel = String(s!.business_phone || "").replace(/\D/g, "");
  const html = `<div style="max-width:560px;margin:0 auto;font:16px/1.5 Arial,sans-serif;color:#000">
<p style="font-weight:800;letter-spacing:.5px;text-transform:uppercase;margin:0 0 16px">${esc(s!.business_name)}</p>
<p>Hi${first ? " " + esc(first) : ""},</p>${lines.map((l) => `<p>${l}</p>`).join("")}
<a href="${url}" style="display:block;text-align:center;padding:16px 18px;margin:18px 0;font:700 18px Arial,sans-serif;text-decoration:none;border:2px solid #000;border-radius:8px;background:#000;color:#fff">Open work order</a>
<p>Questions or can't make it? Call or text <a href="tel:+1${tel}" style="color:#000">${esc(s!.business_phone)}</a>.</p></div>`;
  const text = `${subject}\n\n${lines.map((l) => l.replace(/<br>/g, "\n").replace(/<[^>]+>/g, "")).join("\n\n")}\n\nOpen work order: ${url}\n\nQuestions? Call or text ${s!.business_phone}.`;
  const res = await fetch("https://api.resend.com/emails", {
    method: "POST", headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
    body: JSON.stringify({ from: Deno.env.get("RESEND_FROM") || "RWT Jobs <onboarding@resend.dev>", to: [sub.email], reply_to: s!.business_email || undefined, subject, text, html }),
  });
  if (!res.ok) { await mark("failed", `${res.status} ${await res.text()}`); return json({ ok: false }, 502); }
  await mark("sent", `to ${sub.name}`);
  await db.from("activity").insert({ request_id: rid, actor: "system", event: "Work order emailed to sub", detail: `${sub.name} · ${subject}` });
  return json({ ok: true });
}

Deno.serve(async (req) => {
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  const { data: sec } = await db.from("app_secrets").select("value").eq("name", "cron_key").single();
  if (!sec?.value || req.headers.get("x-cron-key") !== sec.value) return json({ error: "Forbidden" }, 403);
  let b: { request_id?: string; kind?: string; ref?: string } = {};
  try { b = await req.json(); } catch { /* empty */ }
  const rid = String(b.request_id || ""), kind = String(b.kind || ""), ref = String(b.ref || "");
  const mark = (status: string, detail?: string) =>
    db.from("customer_notifications").update({ status, detail: detail?.slice(0, 500) ?? null }).eq("request_id", rid).eq("kind", kind).eq("ref", ref);

  try {
    if (kind === "sub_work_order") return await subWorkOrder(rid, ref, mark);
    const { data: r } = await db.from("requests").select("id, number, source, track_token, customers(name, email, email_updates), properties(address, town)").eq("id", rid).single();
    if (!r) { await mark("skipped", "request not found"); return json({ ok: true }); }
    // deno-lint-ignore no-explicit-any
    const c = r.customers as any;
    if (r.source === "tenant report") { await mark("skipped", "tenant job: landlord follows in their portal"); return json({ ok: true }); }
    if (!c?.email) { await mark("skipped", "no customer email"); return json({ ok: true }); }
    if (c.email_updates === false) { await mark("skipped", "customer turned off updates"); return json({ ok: true }); }
    const key = Deno.env.get("RESEND_API_KEY");
    if (!key) { await mark("skipped", "email not set up"); return json({ ok: true }); }
    const { data: s } = await db.from("settings").select("business_name, business_phone, business_email, app_url").eq("id", 1).single();
    const base = String(s!.app_url || "").replace(/\/$/, "");
    const link = (path: string) => `${base}/#${path}`;
    const track = link(`/track/${r.track_token}`);
    const first = String(c.name || "").split(" ")[0];
    const id = ref.split(":")[0];
    // deno-lint-ignore no-explicit-any
    const where = `${(r.properties as any)?.address || "your home"}`;
    let subject = "", lines: string[] = [], button = { href: track, label: "Open my job tracker" }, extra = "";

    if (kind === "question") {
      const { data: q } = await db.from("request_questions").select("question, answer").eq("id", id).single();
      if (!q || q.answer) { await mark("skipped", "already answered"); return json({ ok: true }); }
      const m = q.question.match(/^About "([^"]*)": ([\s\S]*)$/);
      subject = `Quick question about your job #${r.number}`;
      lines = [`Your technician has a question before pricing the work at ${esc(where)}:`,
        `${m ? `<span style="font-size:13px;color:#555">About: ${esc(m[1])}</span><br>` : ""}<strong>${esc(m ? m[2] : q.question)}</strong>`,
        `You can answer in a few seconds on your job tracker, and add a photo if that's easier.`];
      button.label = "Answer the question";
    } else if (kind === "visit_pick") {
      const { data: a } = await db.from("assignments").select("visit_status, visit_options").eq("id", id).single();
      if (a?.visit_status !== "customer_choosing") { await mark("skipped", "visit no longer open"); return json({ ok: true }); }
      subject = `Pick a time for your free estimate visit (job #${r.number})`;
      lines = [`We'd like to stop by ${esc(where)} for a quick look so we can price the job accurately. It usually takes 15–30 minutes.`,
        `Times that work for us:<br>${(a.visit_options || []).map((o: { date: string; window: string }) => `• ${esc(day(o.date))}, ${esc(o.window)}`).join("<br>")}`];
      button.label = "Pick a time";
    } else if (kind === "visit_set") {
      const { data: a } = await db.from("assignments").select("visit_date, visit_window").eq("id", id).single();
      if (!a?.visit_date) { await mark("skipped", "no visit date"); return json({ ok: true }); }
      subject = `Your estimate visit is set: ${day(a.visit_date)}`;
      lines = [`We'll stop by ${esc(where)} on <strong>${esc(day(a.visit_date))}${a.visit_window ? ", " + esc(a.visit_window) : ""}</strong> to look at the job.`,
        `Please make sure we can get to the area. If you haven't already, drop a pin on your tracker so we park in the right spot.`];
    } else if (kind === "estimate") {
      const { data: e } = await db.from("estimates").select("number, token, status, valid_until, estimate_totals(total)").eq("id", id).single();
      if (!e || !["sent", "viewed"].includes(e.status)) { await mark("skipped", "estimate not open"); return json({ ok: true }); }
      // deno-lint-ignore no-explicit-any
      const tot = (Array.isArray(e.estimate_totals) ? e.estimate_totals[0] : e.estimate_totals as any)?.total;
      subject = `Your estimate is ready (job #${r.number})`;
      lines = [`Your estimate for ${esc(where)} is ready${tot ? `: <strong>${money(tot)}</strong>` : ""}.`,
        `Review the work line by line, sign from your phone, and suggest days that work for you.${e.valid_until ? ` It's good through ${esc(day(e.valid_until))}.` : ""}`];
      button = { href: link(`/e/${e.token}`), label: "Review & sign" };
    } else if (kind === "scheduled") {
      const { data: j } = await db.from("jobs").select("status, scheduled_start, scheduled_end").eq("id", id).single();
      if (!j?.scheduled_start || j.status !== "scheduled") { await mark("skipped", "not scheduled"); return json({ ok: true }); }
      subject = `You're on the schedule: ${day(j.scheduled_start)}`;
      lines = [`Your job at ${esc(where)} is scheduled for <strong>${esc(dayTime(j.scheduled_start))}</strong>.`,
        `If anything changes on your end, just reply or call us.`];
    } else if (kind === "complete") {
      subject = `Your job is done (job #${r.number})`;
      lines = [`The work at ${esc(where)} is finished. Photos of the completed work are on your job tracker.`,
        `If anything doesn't look right, reply to this email and we'll make it right.`];
      button.label = "See the finished work";
    } else if (kind === "invoice") {
      const { data: v } = await db.from("invoices").select("number, token, status, invoice_totals(total, paid)").eq("id", id).single();
      if (!v || v.status === "paid") { await mark("skipped", "invoice not open"); return json({ ok: true }); }
      // deno-lint-ignore no-explicit-any
      const t = (Array.isArray(v.invoice_totals) ? v.invoice_totals[0] : v.invoice_totals as any) ?? {};
      const due = Math.max(Number(t.total || 0) - Number(t.paid || 0), 0);
      subject = `Invoice #${v.number}: ${money(due)} due`;
      lines = [`Thanks for choosing us for the work at ${esc(where)}. Your invoice is ready: <strong>${money(due)}</strong> due.`];
      button = { href: link(`/i/${v.token}`), label: "View & pay" };
    } else {
      await mark("skipped", "unknown kind"); return json({ ok: true });
    }

    const text = `${subject}\n\n${lines.map((l) => l.replace(/<br>/g, "\n").replace(/<[^>]+>/g, "")).join("\n\n")}\n\n${button.label}: ${button.href}\n\nQuestions? Call or text ${s!.business_phone}.`;
    const res = await fetch("https://api.resend.com/emails", {
      method: "POST",
      headers: { Authorization: `Bearer ${key}`, "Content-Type": "application/json" },
      body: JSON.stringify({
        from: Deno.env.get("RESEND_FROM") || "RWT Jobs <onboarding@resend.dev>",
        to: [c.email], reply_to: s!.business_email || undefined, subject, text,
        html: page(s!, first, lines, button, extra),
      }),
    });
    if (!res.ok) { await mark("failed", `${res.status} ${await res.text()}`); return json({ ok: false }, 502); }
    await mark("sent");
    await db.from("activity").insert({ request_id: rid, actor: "system", event: "Customer emailed", detail: subject });
    return json({ ok: true });
  } catch (e) {
    await mark("failed", String((e as Error).message || e));
    return json({ ok: false }, 500);
  }
});
