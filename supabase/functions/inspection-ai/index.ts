// Reads a home inspection report (PDF) and photos with Claude and builds a draft
// work order: items by trade, severity, labor hours, materials and a price range.
// Called by a signed-in realtor/customer/owner. Results are saved for the owner to review.
import { createClient } from "npm:@supabase/supabase-js@2";

const URL_ = Deno.env.get("SUPABASE_URL")!;
const ANON = Deno.env.get("SUPABASE_ANON_KEY")!;
const admin = createClient(URL_, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const MODEL = Deno.env.get("ANTHROPIC_MODEL") || "claude-sonnet-5-5";

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (b: unknown, s = 200) => new Response(JSON.stringify(b), { status: s, headers: { ...CORS, "Content-Type": "application/json" } });

const TOOL = {
  name: "work_order",
  description: "Return the repair work order drawn from the inspection.",
  input_schema: {
    type: "object",
    properties: {
      summary: { type: "string", description: "2-4 sentence plain-language summary of the home's condition and the most important repairs." },
      items: {
        type: "array",
        items: {
          type: "object",
          properties: {
            title: { type: "string", description: "Short repair name, e.g. 'Replace missing GFCI outlet at kitchen sink'" },
            trade: { type: "string", enum: ["Carpentry", "Painting", "Drywall", "Plumbing", "Electrical", "Doors and windows", "Roofing", "HVAC", "Exterior and grading", "Deck and porch", "Appliances", "Safety", "General"] },
            location: { type: "string" },
            description: { type: "string", description: "What the inspector found and what the fix is." },
            severity: { type: "string", enum: ["must_fix", "recommended", "cosmetic"], description: "must_fix = safety hazard, active leak, code/lender issue or failing system" },
            labor_hours: { type: "number", description: "Realistic on-site labor hours for one experienced handyman." },
            materials: {
              type: "array",
              items: {
                type: "object",
                properties: {
                  item: { type: "string" }, qty: { type: "number" }, unit: { type: "string" },
                  unit_cost: { type: "number", description: "Typical US big-box retail price per unit in USD" },
                },
                required: ["item", "qty", "unit_cost"],
              },
            },
            licensed_trade_required: { type: "boolean", description: "True if this normally needs a licensed electrician, plumber, HVAC or roofing contractor rather than a handyman." },
            notes: { type: "string", description: "Assumptions, unknowns, or what to verify on site." },
            source_page: { type: "string", description: "Report page or section reference if available." },
          },
          required: ["title", "trade", "description", "severity", "labor_hours", "materials", "licensed_trade_required"],
        },
      },
      not_covered: { type: "array", items: { type: "string" }, description: "Findings that are out of scope (e.g. foundation engineering, pest treatment) to refer out." },
    },
    required: ["summary", "items"],
  },
};

function encodeBase64(buf: Uint8Array) {
  let bin = "";
  for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode(...buf.subarray(i, i + 0x8000));
  return btoa(bin);
}

function round5(n: number) { return Math.round(n / 5) * 5; }

function priceItems(items: any[], s: any) {
  const rate = Number(s.hourly_rate) || 75;
  const markup = 1 + (Number(s.material_markup_pct) || 0) / 100;
  return items.map((it) => {
    const mats = (it.materials || []).reduce((a: number, m: any) => a + (Number(m.qty) || 0) * (Number(m.unit_cost) || 0), 0);
    const matsMarked = mats * markup;
    const labor = (Number(it.labor_hours) || 0) * rate;
    return {
      ...it,
      materials_cost: Math.round(mats * 100) / 100,
      materials_price: Math.round(matsMarked * 100) / 100,
      labor_price: Math.round(labor * 100) / 100,
      price_low: round5(labor * 0.9 + matsMarked),
      price_high: round5(labor * 1.3 + matsMarked * 1.15),
    };
  });
}

async function process(inspectionId: string) {
  const { data: insp } = await admin.from("inspections").select("*").eq("id", inspectionId).single();
  if (!insp) return;
  await admin.from("inspections").update({ status: "processing", ai_error: null }).eq("id", inspectionId);
  try {
    const key = Deno.env.get("ANTHROPIC_API_KEY");
    if (!key) throw new Error("AI isn't set up yet (missing ANTHROPIC_API_KEY).");
    const { data: s } = await admin.from("settings").select("*").eq("id", 1).single();
    const { data: prop } = await admin.from("properties").select("address, town, year_built, home_type").eq("id", insp.property_id).single();
    const ids = [insp.report_document_id, ...(insp.photo_document_ids || [])].filter(Boolean);
    const { data: docs } = await admin.from("documents").select("*").in("id", ids);
    const content: any[] = [];
    let bytes = 0;
    for (const id of ids) {
      const d = (docs || []).find((x: any) => x.id === id);
      if (!d) continue;
      const { data: blob, error } = await admin.storage.from("docs").download(d.storage_path);
      if (error || !blob) continue;
      const buf = new Uint8Array(await blob.arrayBuffer());
      const isPdf = (d.mime || "").includes("pdf") || d.filename.toLowerCase().endsWith(".pdf");
      const isImg = /^image\/(jpeg|png|gif|webp)$/.test(d.mime || "");
      if (isPdf && buf.byteLength < 30_000_000 && bytes + buf.byteLength < 30_000_000) {
        content.push({ type: "document", source: { type: "base64", media_type: "application/pdf", data: encodeBase64(buf) }, title: d.filename });
        bytes += buf.byteLength;
      } else if (isImg && buf.byteLength < 5_000_000 && bytes + buf.byteLength < 30_000_000 && content.filter((c) => c.type === "image").length < 20) {
        content.push({ type: "image", source: { type: "base64", media_type: d.mime, data: encodeBase64(buf) } });
        bytes += buf.byteLength;
      }
    }
    if (!content.length) throw new Error("No readable report or photos (PDF, or JPG/PNG/WEBP photos under 5 MB).");
    content.push({
      type: "text",
      text: `You are an estimator for ${s.business_name}, a handyman company in ${s.service_area}.
Read this home inspection report and/or photos for ${prop?.address || "the property"}${prop?.town ? ", " + prop.town : ""}${prop?.year_built ? " (built " + prop.year_built + ")" : ""}.
Turn every actionable finding into a repair line item. Combine duplicates. Skip pure maintenance advice with no defect, and "monitor" notes unless there is visible damage.
Estimate realistic labor hours for one experienced handyman and list the materials with typical big-box retail prices (Lake Wylie / Charlotte area, current year).
Mark licensed_trade_required for work a handyman shouldn't do (panel work, new circuits, gas lines, HVAC refrigerant, roof replacement, structural).
${insp.notes ? "Notes from the person who uploaded this: " + insp.notes : ""}
${s.ai_pricing_notes ? "Company pricing notes: " + s.ai_pricing_notes : ""}
Use the work_order tool for your answer.`,
    });

    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: { "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json" },
      body: JSON.stringify({
        model: MODEL, max_tokens: 16000, tools: [TOOL], tool_choice: { type: "tool", name: "work_order" },
        messages: [{ role: "user", content }],
      }),
    });
    const out = await r.json();
    if (!r.ok) throw new Error(out?.error?.message || `AI request failed (${r.status})`);
    const use = (out.content || []).find((c: any) => c.type === "tool_use");
    if (!use) throw new Error("AI returned no work order.");
    const items = priceItems(use.input.items || [], s);
    await admin.from("inspections").update({
      status: "ready", ai_summary: use.input.summary || null,
      ai_items: { items, not_covered: use.input.not_covered || [], model: MODEL, priced_with: { hourly_rate: s.hourly_rate, material_markup_pct: s.material_markup_pct, trip_charge: s.trip_charge, min_charge: s.min_charge } },
    }).eq("id", inspectionId);
    await admin.from("activity").insert({ request_id: null, actor: "system", event: "AI work order ready", detail: `${items.length} items · ${prop?.address || ""}` });
  } catch (e) {
    await admin.from("inspections").update({ status: "error", ai_error: String((e as Error).message || e).slice(0, 500) }).eq("id", inspectionId);
  }
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  const auth = req.headers.get("Authorization") || "";
  const userClient = createClient(URL_, ANON, { global: { headers: { Authorization: auth } }, auth: { persistSession: false } });
  const { data: u } = await userClient.auth.getUser();
  if (!u?.user) return json({ error: "Please sign in." }, 401);
  let body: any = {};
  try { body = await req.json(); } catch { /* empty */ }
  const id = String(body.inspection_id || "");
  const { data: insp } = await admin.from("inspections").select("id, property_id, status").eq("id", id).maybeSingle();
  if (!insp) return json({ error: "Not found" }, 404);
  const { data: allowed } = await userClient.rpc("can_access_property", { pid: insp.property_id });
  if (!allowed) return json({ error: "Not allowed" }, 403);
  if (insp.status === "processing") return json({ ok: true, status: "processing" });
  // @ts-ignore EdgeRuntime is provided by Supabase
  EdgeRuntime.waitUntil(process(id));
  return json({ ok: true, status: "processing" }, 202);
});
