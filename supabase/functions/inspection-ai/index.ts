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
      scope_summary: { type: "string", description: "One paragraph scope of work for the whole job, written for the client and realtor: what will be repaired, in priority order, and what is referred out." },
      legal_notes: {
        type: "array",
        description: "Short notes on permits, contractor licensing, disclosure or landlord rules that affect this job. Only from the reference list provided.",
        items: { type: "object", properties: { note: { type: "string" }, authority: { type: "string" } }, required: ["note", "authority"] },
      },
      items: {
        type: "array",
        items: {
          type: "object",
          properties: {
            title: { type: "string", description: "Short repair name, e.g. 'Replace missing GFCI outlet at kitchen sink'" },
            trade: { type: "string", enum: ["Carpentry", "Painting", "Drywall", "Plumbing", "Electrical", "Doors and windows", "Roofing", "HVAC", "Exterior and grading", "Deck and porch", "Appliances", "Safety", "General"] },
            location: { type: "string" },
            description: { type: "string", description: "What the inspector found and what the fix is." },
            priority: { type: "integer", enum: [1, 2, 3, 4, 5], description: "1 = Safety hazard (fix before occupancy/closing: shock, fire, fall, CO/gas, missing smoke/CO alarms). 2 = Active damage (water intrusion, active leak, rot spreading, failing system). 3 = Code/lender/insurance item (missing required safety feature, improper install likely flagged by lender, insurer or building official). 4 = Preventive (will get worse or cost more if left). 5 = Cosmetic." },
            priority_reason: { type: "string", description: "One sentence: why this priority." },
            scope_of_work: { type: "string", description: "Step-by-step work to perform, written as a work order for the crew (prep, repair, test, clean up)." },
            code_refs: {
              type: "array",
              description: "Code or statute behind this item. Use ONLY authorities from the reference list. Leave empty for purely cosmetic items.",
              items: {
                type: "object",
                properties: {
                  authority: { type: "string", description: "e.g. '2021 SC Residential Code (2021 IRC) R314' or '2020 NEC 210.8(A)'" },
                  requirement: { type: "string", description: "Plain-English summary of what it requires, one sentence." },
                  confidence: { type: "string", enum: ["cited", "verify"], description: "cited = section number is standard and you are sure of it for this edition; verify = section number or local amendment should be confirmed." },
                },
                required: ["authority", "requirement", "confidence"],
              },
            },
            permit_likely: { type: "boolean", description: "True if this work normally needs a building, electrical, plumbing or mechanical permit in this jurisdiction." },
            severity: { type: "string", enum: ["must_fix", "recommended", "cosmetic"], description: "must_fix for priority 1-3, recommended for 4, cosmetic for 5." },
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
          required: ["title", "trade", "description", "priority", "priority_reason", "scope_of_work", "code_refs", "severity", "labor_hours", "materials", "licensed_trade_required"],
        },
      },
      not_covered: { type: "array", items: { type: "string" }, description: "Findings that are out of scope (e.g. foundation engineering, pest treatment) to refer out." },
    },
    required: ["summary", "scope_summary", "items"],
  },
};

function encodeBase64(buf: Uint8Array) {
  let bin = "";
  for (let i = 0; i < buf.length; i += 0x8000) bin += String.fromCharCode(...buf.subarray(i, i + 0x8000));
  return btoa(bin);
}

function round5(n: number) { return Math.round(n / 5) * 5; }

// Which state's rules apply. Service area straddles the SC/NC line.
const NC_TOWNS = ["belmont", "cramerton", "gastonia", "mount holly", "mt holly", "charlotte", "mcadenville", "lowell", "ranlo", "dallas", "stanley", "bessemer city", "kings mountain", "huntersville", "matthews", "pineville"];
const SC_TOWNS = ["lake wylie", "clover", "york", "rock hill", "fort mill", "tega cay", "indian land", "sharon", "hickory grove", "mcconnells", "smyrna", "lancaster", "chester", "gaffney"];
function stateFor(prop: any): "SC" | "NC" | null {
  const zip = String(prop?.zip || "").trim();
  if (/^29\d{3}/.test(zip)) return "SC";
  if (/^2[78]\d{3}/.test(zip)) return "NC";
  const t = String(prop?.town || "").toLowerCase().trim();
  if (NC_TOWNS.includes(t)) return "NC";
  if (SC_TOWNS.includes(t)) return "SC";
  const a = String(prop?.address || "").toUpperCase();
  if (/\b(SC|SOUTH CAROLINA)\b/.test(a)) return "SC";
  if (/\b(NC|NORTH CAROLINA)\b/.test(a)) return "NC";
  return null;
}

// Verified reference list (checked Dec 2026). The AI may only cite from this list
// or from standard IRC/NEC section numbers for the editions named here.
const REF_COMMON = `Model code sections that are stable across the 2015/2018/2021 IRC (cite as "<state code name> R###"): R102.7 existing structures (existing work may stay as approved when built; repairs and new work must meet current code); R302.5.1 garage-to-dwelling door; R303 light/ventilation; R310 emergency escape openings; R311.7 stairways, R311.7.8 handrails; R312 guards; R314 smoke alarms; R315 carbon monoxide alarms; R507 decks (verify for 2015-based NC code); M1502 clothes dryer exhaust; P2804 water heater relief valves; P2801.6 water heater pans (verify).
Electrical (both states use the NEC, not IRC Chapter 34-43 text): 2020 NEC 210.8 GFCI protection; 210.12 AFCI protection; 406.12 tamper-resistant receptacles; 110.12 workmanship/open boxes; 314.25 box covers; 110.26 panel working space; 240.4 overcurrent protection of conductors (double-tapped/oversized breakers, verify).
Never invent statute or regulation numbers. If you are not sure of a section number, name the code and chapter and set confidence to "verify".
Inspection findings are not automatically code violations in an existing home: say "current code standard" when an item is an upgrade recommendation rather than a defect, and cite R102.7.`;
const REF: Record<string, string> = {
  SC: `JURISDICTION: South Carolina (York County area: Lake Wylie, Clover, York; building official is the county or town building department).
- Building code in force: 2021 South Carolina Residential Code = 2021 IRC with SC modifications, adopted by the SC Building Codes Council, effective Jan 1, 2023 (S.C. Code Ann. 6-9-50). The 2024 SC Residential Code (2024 IRC) becomes mandatory Jan 1, 2027 — mention it only if the work will be permitted in 2027 or later.
- Electrical: 2020 NEC as adopted in SC (verify; 2023 NEC from Jan 1, 2027).
- Contractor rules (S.C. Code Ann. Title 40, Ch. 59, SC Residential Builders Commission / LLR): residential specialty contractor registration is required when a job exceeds $500 (40-59-20(7)); a residential builder license when a job exceeds $5,000 (40-59-20(6)); electrical, plumbing and HVAC work must be done by licensed residential specialty contractors in those trades regardless of job size (40-59-20(7)).
- Sale disclosure: SC Residential Property Condition Disclosure Act, S.C. Code Ann. 27-50-10 et seq. Repairs made may need to be disclosed accurately.
- Rentals: SC Residential Landlord and Tenant Act, S.C. Code Ann. 27-40-440 (landlord must comply with building and housing codes materially affecting health and safety, keep premises fit and habitable).`,
  NC: `JURISDICTION: North Carolina (Gaston County area: Belmont, Cramerton; building official is Gaston County or the city inspections department).
- Building code in force: 2018 North Carolina Residential Code (based on the 2015 IRC with NC amendments), effective Jan 1, 2019. The 2024 NC State Building Code has been delayed by S.L. 2025-2 until 12 months after State Fire Marshal certification — do not cite 2024 NC code as in force.
- Existing buildings: 2018 NC Existing Building Code governs repairs/alterations to existing homes.
- Electrical: North Carolina Electrical Code = 2020 NEC with NC amendments (effective Nov 1, 2021).
- Contractor rules: a general contractor license (NC Licensing Board for General Contractors) is required for projects costing $40,000 or more (N.C. Gen. Stat. 87-1); electrical work requires an NC licensed electrical contractor (N.C. Gen. Stat. Chapter 87, Article 4); plumbing, heating and fire sprinkler work requires an NC licensed contractor (N.C. Gen. Stat. Chapter 87, Article 2). Splitting a project to stay under $40,000 is not allowed.
- Sale disclosure: NC Residential Property and Owners' Association Disclosure Act, N.C. Gen. Stat. Chapter 47E.
- Rentals: N.C. Gen. Stat. 42-42 (landlord must keep premises fit and habitable, comply with building and housing codes, provide and maintain operable smoke alarms and carbon monoxide alarms where required).`,
};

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
    const { data: prop } = await admin.from("properties").select("address, town, zip, year_built, home_type, own_rent").eq("id", insp.property_id).single();
    const state = stateFor(prop);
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
Mark licensed_trade_required for work a handyman shouldn't do (panel work, new circuits, gas lines, HVAC refrigerant, roof replacement, structural), and for any electrical, plumbing or HVAC work that the state rules below reserve for licensed trades.

PRIORITY: Rank every item 1-5 (1 = safety hazard ... 5 = cosmetic) and return the items sorted from highest priority (1) to lowest (5); within a priority, most urgent first. Write a crew-ready scope_of_work for each item.

CODE AND LAW: For each non-cosmetic item, cite the code or statute that makes it a requirement, using ONLY the reference below for the correct state. Put permit, licensing, disclosure and landlord notes that matter for this job in legal_notes. This is scoping guidance for the contractor, not legal advice.
${state ? REF[state] : "JURISDICTION UNKNOWN: the town/ZIP doesn't say which state. Cite the IRC/NEC model sections only, set confidence to \"verify\", and add a legal_note asking the office to confirm the state.\n" + REF.SC + "\n" + REF.NC}
${REF_COMMON}
${prop?.own_rent && /rent|landlord|property manager/i.test(prop.own_rent) ? "This property is a rental: include the landlord-duty statute where it applies." : ""}
${insp.notes ? "Notes from the person who uploaded this: " + insp.notes : ""}
${s.ai_pricing_notes ? "Company pricing notes: " + s.ai_pricing_notes : ""}
Use the work_order tool for your answer.`,
    });

    const r = await fetch("https://api.anthropic.com/v1/messages", {
      method: "POST",
      headers: { "x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json" },
      body: JSON.stringify({
        model: MODEL, max_tokens: 32000, tools: [TOOL], tool_choice: { type: "tool", name: "work_order" },
        messages: [{ role: "user", content }],
      }),
    });
    const out = await r.json();
    if (!r.ok) throw new Error(out?.error?.message || `AI request failed (${r.status})`);
    const use = (out.content || []).find((c: any) => c.type === "tool_use");
    if (!use) throw new Error("AI returned no work order.");
    const sev = (p: number) => (p <= 3 ? "must_fix" : p === 4 ? "recommended" : "cosmetic");
    const items = priceItems((use.input.items || []).map((i: any) => ({ ...i, priority: Number(i.priority) || 4, severity: sev(Number(i.priority) || 4), code_refs: Array.isArray(i.code_refs) ? i.code_refs : [] }))
      .sort((a: any, b: any) => a.priority - b.priority), s);
    await admin.from("inspections").update({
      status: "ready", ai_summary: use.input.summary || null,
      ai_items: { items, not_covered: use.input.not_covered || [], scope_summary: use.input.scope_summary || null, legal_notes: use.input.legal_notes || [], state, model: MODEL, priced_with: { hourly_rate: s.hourly_rate, material_markup_pct: s.material_markup_pct, trip_charge: s.trip_charge, min_charge: s.min_charge } },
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
