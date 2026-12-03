import { createClient } from '@supabase/supabase-js';

// Public, safe-to-share values. The anon key only allows what database rules permit
// (nothing, unless you are signed in as the owner).
export const SUPABASE_URL = 'https://egjkkbgirefvpqealihs.supabase.co';
export const SUPABASE_KEY = 'sb_publishable_s3D6IfxRNMev7gagnerrqg_AxVNYpZw';

export const sb = createClient(SUPABASE_URL, SUPABASE_KEY, {
  auth: { flowType: 'implicit', detectSessionInUrl: true, persistSession: true },
});

// Calls to the public portal (sub / customer / invoice / work order pages).
export async function portal(action, body = {}, fn = 'portal') {
  const r = await fetch(`${SUPABASE_URL}/functions/v1/${fn}`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json', apikey: SUPABASE_KEY, Authorization: `Bearer ${SUPABASE_KEY}` },
    body: JSON.stringify({ action, ...body }),
  });
  let data = {};
  try { data = await r.json(); } catch { /* ignore */ }
  if (!r.ok || data.error) throw new Error(data.error || 'Something went wrong. Please try again.');
  return data;
}

export const appBase = () => window.location.origin + window.location.pathname;
export const link = (path) => `${appBase()}#${path}`;

export const fmt$ = (n) => (Number(n) || 0).toLocaleString('en-US', { style: 'currency', currency: 'USD' });
export const round2 = (n) => Math.round((Number(n) || 0) * 100) / 100;
export const fmtDate = (d) => (d ? new Date(d.length === 10 ? d + 'T12:00:00' : d).toLocaleDateString('en-US', { weekday: 'short', month: 'short', day: 'numeric', year: 'numeric' }) : '');
export const fmtDateTime = (d) => (d ? new Date(d).toLocaleString('en-US', { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit' }) : '');
export const telHref = (p) => `tel:${String(p || '').replace(/[^\d+]/g, '')}`;
export const smsHref = (p, body) => `sms:${String(p || '').replace(/[^\d+]/g, '')}?&body=${encodeURIComponent(body)}`;
export const mailHref = (to, subject, body) => `mailto:${to || ''}?subject=${encodeURIComponent(subject)}&body=${encodeURIComponent(body)}`;
export const mapHref = (addr) => `https://maps.google.com/?q=${encodeURIComponent(addr || '')}`;

export function lineTotal(items, field = 'unit_price') {
  return round2(items.reduce((a, i) => a + (Number(i.qty) || 0) * (Number(i[field]) || 0), 0));
}
export function totalsFor(items, taxPct) {
  const subtotal = lineTotal(items);
  const taxable = round2(items.filter((i) => i.taxable).reduce((a, i) => a + (Number(i.qty) || 0) * (Number(i.unit_price) || 0), 0));
  const tax = round2((taxable * (Number(taxPct) || 0)) / 100);
  return { subtotal, tax, total: round2(subtotal + tax) };
}

export const STATUS_LABEL = {
  new: 'New', assigned: 'Sent to sub', priced: 'Price in', estimate_sent: 'Estimate sent', approved: 'Signed',
  scheduled: 'Scheduled', in_progress: 'In progress', completed: 'Completed', invoiced: 'Invoiced', paid: 'Paid',
  closed: 'Closed', cancelled: 'Cancelled',
};

// What customers see. Never mentions subs, costs or markup.
export const CUSTOMER_STAGE = {
  received: 'Received', preparing: 'Preparing your estimate', visit: 'Estimate visit', estimate_ready: 'Estimate ready',
  approved: 'Approved', scheduled: 'Scheduled', in_progress: 'In progress', complete: 'Complete', paid: 'Paid', cancelled: 'Cancelled',
};
export const fmtVisit = (date, win) => (date ? `${fmtDate(date)}${win ? ', ' + win : ''}` : '');
