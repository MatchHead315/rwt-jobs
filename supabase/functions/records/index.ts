// County property records for Running With Tools Jobs.
//  - action "search" (public): address suggestions while someone types, from county parcel
//    records (York County SC, and Gaston County NC when turned on in Settings), then a general
//    address search for anything else in the area. Suggestions show the address and town only.
//  - action "fill" (database trigger, x-cron-key): look up a saved property and fill in year
//    built, size, stories, baths, jurisdiction, flood zone. Never overwrites what someone typed.
import { createClient } from "npm:@supabase/supabase-js@2";

const db = createClient(Deno.env.get("SUPABASE_URL")!, Deno.env.get("SUPABASE_SERVICE_ROLE_KEY")!, { auth: { persistSession: false } });
const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Headers": "authorization, x-client-info, apikey, content-type, x-cron-key",
  "Access-Control-Allow-Methods": "POST, OPTIONS",
};
const json = (b: unknown, status = 200) => new Response(JSON.stringify(b), { status, headers: { ...CORS, "Content-Type": "application/json" } });
const UA = "RWT-Jobs/1.0 (rwthandy@gmail.com)";

// York County SC parcels joined to buildings (published by York County GIS / City of Rock Hill GIS)
const YORK = "https://crh-vmw-gisvdr1.cityofrockhillsc.gov/arcgis/rest/services/DynamicStaticServices/DynamicService/MapServer/12/query";
const YORK_FIELDS = "ParcelID,PropertyAddress,Jurisdiction,YearBuilt,FinishedSQFT,Baths,HalfBaths,StoryHeight,BuildingTypeDescription,ExteriorWallDescription,FloodZone100Year,GISAcreage,LandUse,Homestead";
// Gaston County NC parcels (City of Gastonia GIS mirror of the county tax data)
const GASTON = "https://cogserver.gastonianc.gov/serverweb/rest/services/Parcels/GastonCountyParcels/MapServer/0/query";
const GASTON_FIELDS = "PID,PHYSSTRADD,YEARBLT,SQFT,STRUCTTYPE,DIST_TWN,CALCAC,DESC1_DESC";

const TOWN_CENTERS: [string, number, number][] = [["Lake Wylie", 35.105, -81.06], ["Clover", 35.111, -81.226], ["York", 34.994, -81.242]];
const title = (s: string) => String(s || "").toLowerCase().replace(/\b([a-z])/g, (m) => m.toUpperCase()).replace(/\b(Ne|Nw|Se|Sw|N|S|E|W)\b/g, (m) => m.toUpperCase());
const num = (v: unknown) => { const n = Number(v); return Number.isFinite(n) && n > 0 ? n : null; };
function miles(a: [number, number], b: [number, number]) {
  const R = 3958.8, r = Math.PI / 180, dLa = (b[0] - a[0]) * r, dLo = (b[1] - a[1]) * r;
  const h = Math.sin(dLa / 2) ** 2 + Math.cos(a[0] * r) * Math.cos(b[0] * r) * Math.sin(dLo / 2) ** 2;
  return 2 * R * Math.asin(Math.sqrt(h));
}
// "436 harvest ter" -> { n: "436", st: "HARVEST" } ; only digits/letters/spaces reach the county query
function parseAddr(q: string) {
  const s = q.toUpperCase().replace(/[^A-Z0-9 ]/g, " ").replace(/\s+/g, " ").trim();
  const m = s.match(/^(\d{1,6})\s+([A-Z0-9]{2,})(?:\s+([A-Z0-9]+))?/);
  return m ? { n: m[1], st: m[2], st2: m[3] || "" } : null;
}
// deno-lint-ignore no-explicit-any
function center(geom: any): [number, number] | null {
  const pts: number[][] = (geom?.rings || []).flat();
  if (!pts.length) return null;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => p[1]);
  return [(Math.min(...ys) + Math.max(...ys)) / 2, (Math.min(...xs) + Math.max(...xs)) / 2];
}
async function arcgis(url: string, params: Record<string, string>) {
  const u = `${url}?${new URLSearchParams({ f: "json", returnGeometry: "true", outSR: "4326", geometryPrecision: "5", ...params })}`;
  try {
    const r = await fetch(u, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(7000) });
    const j = await r.json();
    return Array.isArray(j?.features) ? j.features : [];
  } catch { return []; }
}

type Rec = {
  county: string; state: string; parcel_id: string; address: string; town: string; jurisdiction: string;
  year_built: number | null; sqft: number | null; stories: string | null; baths: number | null; half_baths: number | null;
  building: string | null; exterior: string | null; acres: number | null; flood_zone: string | null; land_use: string | null;
  owner_occupied: boolean | null; lat: number | null; lng: number | null;
};
// deno-lint-ignore no-explicit-any
function fromYork(f: any): Rec {
  const a = f.attributes || {}, c = center(f.geometry);
  const jur = String(a.Jurisdiction || "").trim();
  let town = jur && jur !== "COUNTY" ? title(jur) : "";
  if (!town && c) {
    const near = TOWN_CENTERS.map(([t, la, lo]) => [t, miles(c, [la, lo])] as [string, number]).sort((x, y) => x[1] - y[1])[0];
    town = near && near[1] < 9 ? near[0] : "";
  }
  return {
    county: "York County", state: "SC", parcel_id: String(a.ParcelID || ""), address: title(a.PropertyAddress), town,
    jurisdiction: jur === "COUNTY" ? "Unincorporated York County" : jur ? `${title(jur)} (town limits)` : "",
    year_built: num(a.YearBuilt), sqft: num(a.FinishedSQFT), stories: a.StoryHeight ? String(Number(a.StoryHeight) || a.StoryHeight) : null,
    baths: num(a.Baths), half_baths: num(a.HalfBaths), building: a.BuildingTypeDescription || null, exterior: a.ExteriorWallDescription || null,
    acres: num(a.GISAcreage) ? Math.round(Number(a.GISAcreage) * 100) / 100 : null, flood_zone: a.FloodZone100Year || null,
    land_use: a.LandUse ? title(a.LandUse) : null, owner_occupied: a.Homestead === "Y" ? true : null,
    lat: c?.[0] ?? null, lng: c?.[1] ?? null,
  };
}
// deno-lint-ignore no-explicit-any
function fromGaston(f: any): Rec {
  const a = f.attributes || {}, c = center(f.geometry);
  const dist = String(a.DIST_TWN || "").trim();
  const inTown = dist && !/UNINC|COUNTY/i.test(dist);
  return {
    county: "Gaston County", state: "NC", parcel_id: String(a.PID || ""), address: title(a.PHYSSTRADD), town: inTown ? title(dist.replace(/\s+(CITY|TOWN)$/i, "")) : "",
    jurisdiction: inTown ? `${title(dist.replace(/\s+(CITY|TOWN)$/i, ""))} (city limits)` : "Unincorporated Gaston County",
    year_built: num(a.YEARBLT), sqft: num(a.SQFT), stories: null, baths: null, half_baths: null,
    building: a.STRUCTTYPE ? title(a.STRUCTTYPE) : null, exterior: null, acres: num(a.CALCAC), flood_zone: null,
    land_use: a.DESC1_DESC || null, owner_occupied: null, lat: c?.[0] ?? null, lng: c?.[1] ?? null,
  };
}

async function ncOn() {
  const { data } = await db.from("settings").select("records_nc").eq("id", 1).single();
  return !!data?.records_nc;
}
async function countySearch(q: string, limit = 6): Promise<Rec[]> {
  const p = parseAddr(q);
  if (!p) return [];
  const like = `${p.n} ${p.st}%`;
  const nc = await ncOn();
  const [y, g] = await Promise.all([
    arcgis(YORK, { where: `PropertyAddress LIKE '${like}'`, outFields: YORK_FIELDS, resultRecordCount: "12", maxAllowableOffset: "0.0002" }),
    nc ? arcgis(GASTON, { where: `PHYSSTRADD LIKE '${like}'`, outFields: GASTON_FIELDS, resultRecordCount: "12", maxAllowableOffset: "0.0002" }) : Promise.resolve([]),
  ]);
  const out = [...y.map(fromYork), ...g.map(fromGaston)]
    .filter((r) => r.address.toUpperCase().startsWith(`${p.n} `))
    // same second street word first ("FOREST MIST" before "FOREST HILLS")
    .sort((x, z) => Number(!!p.st2 && !x.address.toUpperCase().includes(` ${p.st} ${p.st2}`)) - Number(!!p.st2 && !z.address.toUpperCase().includes(` ${p.st} ${p.st2}`)));
  const seen = new Set<string>();
  return out.filter((r) => { const k = r.county + r.address; if (seen.has(k)) return false; seen.add(k); return true; }).slice(0, limit);
}
// General address search for anything the county records don't cover (Charlotte, NC when off, typos).
async function photon(q: string) {
  try {
    const u = `https://photon.komoot.io/api/?${new URLSearchParams({ q, limit: "5", lang: "en", lat: "35.15", lon: "-81.1", bbox: "-81.9,34.6,-80.3,35.6" })}`;
    const r = await fetch(u, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(5000) });
    const j = await r.json();
    // deno-lint-ignore no-explicit-any
    return (j?.features || []).map((f: any) => {
      const pr = f.properties || {};
      const street = pr.housenumber && pr.street ? `${pr.housenumber} ${pr.street}` : "";
      return street ? { address: street, town: pr.city || pr.town || pr.village || pr.district || "", state: pr.state === "South Carolina" ? "SC" : pr.state === "North Carolina" ? "NC" : pr.state || "", zip: pr.postcode || "", lat: f.geometry?.coordinates?.[1] ?? null, lng: f.geometry?.coordinates?.[0] ?? null, source: "map" } : null;
    }).filter(Boolean);
  } catch { return []; }
}

async function search(q: string) {
  q = String(q || "").slice(0, 80);
  if (!/^\s*\d+\s+[A-Za-z0-9]{2,}/.test(q)) return json({ results: [] });
  const [c, m] = await Promise.all([countySearch(q), photon(q)]);
  const results = c.map((r) => ({ address: r.address, town: r.town, state: r.state, county: r.county, zip: "", lat: r.lat, lng: r.lng, source: "county" }));
  for (const x of m) if (!results.some((r) => r.address.toUpperCase() === String(x.address).toUpperCase())) results.push(x);
  return json({ results: results.slice(0, 6) });
}

// Fill a saved property from county records (only empty fields; never overwrites the customer's info)
async function fill(pid: string) {
  const { data: p } = await db.from("properties").select("id, address, town, zip, year_built, stories, home_type, sqft, records_at, lat, lng").eq("id", pid).maybeSingle();
  if (!p?.address) return json({ ok: false, reason: "no property" });
  const hits = await countySearch(p.address, 12);
  const want = String(p.address).toUpperCase().replace(/[^A-Z0-9 ]/g, " ").replace(/\s+/g, " ").trim();
  // exact address first; otherwise the only same-number match on that street
  const words = want.split(" ").slice(0, 3).join(" "); // number + first two street words
  const close = hits.filter((h) => h.address.toUpperCase().startsWith(words));
  let r = hits.find((h) => h.address.toUpperCase() === want) || (close.length === 1 ? close[0] : hits.length === 1 ? hits[0] : undefined);
  if (!r && close.length > 1 && p.town) { const t = close.filter((h) => h.town && h.town.toLowerCase() === String(p.town).toLowerCase()); if (t.length === 1) r = t[0]; }
  const now = new Date().toISOString();
  if (!r) {
    await db.from("properties").update({ records_at: now, records: { status: hits.length ? "several matches" : "not found", checked: now } }).eq("id", pid);
    return json({ ok: true, found: false, matches: hits.length });
  }
  const patch: Record<string, unknown> = {
    records_at: now, records: { ...r, status: "found", checked: now }, county: `${r.county}, ${r.state}`, jurisdiction: r.jurisdiction || null,
    parcel_id: r.parcel_id || null, flood_zone: r.flood_zone, acres: r.acres, baths: r.baths, half_baths: r.half_baths, owner_occupied: r.owner_occupied,
  };
  if (!p.year_built && r.year_built) patch.year_built = String(r.year_built);
  if (!p.stories && r.stories) patch.stories = r.stories;
  if (!p.home_type && (r.building || r.land_use)) patch.home_type = [r.building, r.exterior].filter(Boolean).join(", ") || r.land_use;
  if (!p.sqft && r.sqft) patch.sqft = Math.round(r.sqft);
  if (!p.town && r.town) patch.town = r.town;
  if (p.lat == null && r.lat != null) Object.assign(patch, { lat: r.lat, lng: r.lng });
  await db.from("properties").update(patch).eq("id", pid);
  return json({ ok: true, found: true });
}

Deno.serve(async (req) => {
  if (req.method === "OPTIONS") return new Response("ok", { headers: CORS });
  if (req.method !== "POST") return json({ error: "Method not allowed" }, 405);
  let b: Record<string, unknown>;
  try { b = await req.json(); } catch { return json({ error: "Bad request" }, 400); }
  try {
    if (b.action === "search") return await search(String(b.q || ""));
    if (b.action === "fill") {
      const { data: k } = await db.from("app_secrets").select("value").eq("name", "cron_key").single();
      if (!k?.value || req.headers.get("x-cron-key") !== k.value) return json({ error: "Not allowed" }, 403);
      return await fill(String(b.property_id || ""));
    }
    return json({ error: "Unknown action" }, 400);
  } catch (e) {
    console.error(e);
    return json({ error: "Something went wrong." }, 500);
  }
});
