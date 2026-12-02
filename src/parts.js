// "Right part, first trip": match a job's description against what we know about the home
// (appliance model numbers, filter size, paint colors, water heater) so the right parts
// go on the truck before the first visit.

const APPLIANCE_WORDS = {
  dishwasher: ['dishwasher'],
  refrigerator: ['fridge', 'refrigerator', 'ice maker', 'icemaker', 'freezer', 'water filter'],
  disposal: ['disposal', 'garbage disposal', 'insinkerator'],
  microwave: ['microwave'],
  range: ['range', 'stove', 'oven', 'cooktop', 'burner'],
  hood: ['hood', 'vent fan', 'range hood'],
  washer: ['washer', 'washing machine'],
  dryer: ['dryer', 'dryer vent'],
  'water heater': ['water heater', 'hot water', 'anode', 'pilot'],
  hvac: ['hvac', 'furnace', 'air handler', 'heat pump', 'ac ', 'a/c', 'air condition', 'thermostat', 'filter'],
  'garage door': ['garage door', 'opener'],
  toilet: ['toilet', 'flapper', 'fill valve', 'running'],
  faucet: ['faucet', 'cartridge', 'drip', 'spout'],
  'ceiling fan': ['ceiling fan', 'fan '],
};
const PAINT_WORDS = ['paint', 'touch up', 'touch-up', 'drywall', 'patch', 'wall', 'ceiling', 'trim', 'stain'];

const norm = (s) => ` ${String(s || '').toLowerCase()} `;

function applianceKey(itemName) {
  const n = norm(itemName);
  for (const [key, words] of Object.entries(APPLIANCE_WORDS)) {
    if (n.includes(key) || words.some((w) => n.includes(w.trim()))) return key;
  }
  return null;
}

export const partsSearchUrl = (brand, model, what) =>
  `https://www.google.com/search?q=${encodeURIComponent([brand, model, what || 'replacement part'].filter(Boolean).join(' '))}`;

// Returns suggestions: [{ kind, label, detail, brand, model, search }]
export function suggestParts(property, request) {
  if (!property) return [];
  const text = norm(`${request?.description || ''} ${(request?.work_types || []).join(' ')}`);
  const out = [];
  const apps = Array.isArray(property.appliances) ? property.appliances : [];
  for (const a of apps) {
    const key = applianceKey(a.item);
    const words = key ? [key, ...(APPLIANCE_WORDS[key] || [])] : [String(a.item || '').toLowerCase()];
    if (words.some((w) => w && text.includes(w.trim()))) {
      out.push({
        kind: 'appliance', label: a.item || 'Appliance', brand: a.brand || '', model: a.model || '',
        detail: [a.brand, a.model && `model ${a.model}`, a.year && `installed ${a.year}`].filter(Boolean).join(' · ') || 'No model number on file',
        search: a.model ? partsSearchUrl(a.brand, a.model, `${a.item} parts`) : null,
      });
    }
  }
  if (property.filter_size && /filter|hvac|furnace|air handler|heat pump|a\/c|ac |thermostat/.test(text)) {
    out.push({ kind: 'filter', label: 'HVAC filter', detail: property.filter_size, search: partsSearchUrl('', property.filter_size, 'air filter') });
  }
  if (property.water_heater && /water heater|hot water|pilot|anode|relief valve/.test(text)) {
    out.push({ kind: 'water heater', label: 'Water heater', detail: property.water_heater, search: partsSearchUrl('', property.water_heater, 'water heater parts') });
  }
  const paints = Array.isArray(property.paint_colors) ? property.paint_colors : [];
  if (paints.length && PAINT_WORDS.some((w) => text.includes(w))) {
    for (const c of paints) {
      out.push({ kind: 'paint', label: `Paint: ${c.room || 'room'}`, detail: [c.brand, c.color, c.sheen].filter(Boolean).join(' · ') });
    }
  }
  return out;
}

// Everything on file, for the work order's "about this home" table.
export function homeEquipment(property) {
  if (!property) return [];
  const rows = [];
  (Array.isArray(property.appliances) ? property.appliances : []).forEach((a) => rows.push([a.item || 'Appliance', [a.brand, a.model && `model ${a.model}`, a.year && `(${a.year})`].filter(Boolean).join(' ')]));
  (Array.isArray(property.paint_colors) ? property.paint_colors : []).forEach((c) => rows.push([`Paint: ${c.room || ''}`, [c.brand, c.color, c.sheen].filter(Boolean).join(' · ')]));
  return rows;
}
