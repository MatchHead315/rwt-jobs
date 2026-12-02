// Office side of the portals: realtor approvals, the inspections inbox,
// and the AI work-order review that turns into an estimate.
import React, { useEffect, useMemo, useState } from 'react';
import { sb, fmt$, fmtDate, fmtDateTime, round2, telHref } from './lib.js';
import { Page, q } from './owner.jsx';

const openDoc = async (path) => {
  const { data, error } = await sb.storage.from('docs').createSignedUrl(path, 300);
  if (error) return alert(error.message);
  window.open(data.signedUrl, '_blank', 'noopener');
};

// ---------------- Realtor invites ----------------
const portalUrl = () => window.location.origin + window.location.pathname + '#/portal';
const inviteLink = (i) => `${portalUrl()}?invite=realtor&email=${encodeURIComponent(i.email)}${i.name ? '&name=' + encodeURIComponent(i.name) : ''}`;
const inviteText = (i) => `Hi ${String(i.name || '').split(' ')[0] || 'there'}, it's Running With Tools Handyman. Here's your realtor portal link — upload inspection reports and we'll turn them into a repair estimate fast. Sign in with ${i.email} (Google or a password) and you're in: ${inviteLink(i)}`;

function Invites({ onChange }) {
  const [list, setList] = useState([]);
  const [f, setF] = useState({ name: '', email: '', phone: '', brokerage: '' });
  const [made, setMade] = useState(null);
  const [copied, setCopied] = useState(false);
  const [err, setErr] = useState('');
  const load = () => q(sb.from('realtor_invites').select('*').order('created_at', { ascending: false })).then(setList).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const set = (k) => (e) => setF((x) => ({ ...x, [k]: e.target.value }));
  const create = async (e) => {
    e.preventDefault(); setErr('');
    const inv = { email: f.email.trim().toLowerCase(), name: f.name.trim() || null, brokerage: f.brokerage.trim() || null };
    try {
      await q(sb.from('realtor_invites').upsert({ ...inv, used_at: null, used_by: null }));
      // already signed up and waiting? approve them now
      const waiting = await q(sb.from('profiles').select('user_id').eq('email', inv.email).eq('role', 'realtor').eq('status', 'pending'));
      if (waiting.length) { await q(sb.from('profiles').update({ status: 'active' }).eq('user_id', waiting[0].user_id)); onChange(); }
      setMade({ ...inv, phone: f.phone, approvedNow: waiting.length > 0 });
      setF({ name: '', email: '', phone: '', brokerage: '' }); load();
    } catch (x) { setErr(x.message); }
  };
  const copy = async (t) => { try { await navigator.clipboard.writeText(t); setCopied(true); setTimeout(() => setCopied(false), 1500); } catch { /* ignore */ } };
  return (
    <div className="card">
      <h2>Invite a realtor</h2>
      <p className="small muted">They're approved automatically when they sign in with this exact email. The link alone doesn't give access — they still sign in with Google or a password — so a forwarded link is useless to anyone else.</p>
      <form onSubmit={create}>
        <div className="row"><div><label>Realtor name</label><input value={f.name} onChange={set('name')} /></div>
          <div><label>Email they'll sign in with</label><input type="email" required value={f.email} onChange={set('email')} /></div></div>
        <div className="row"><div><label>Mobile (to text the link)</label><input type="tel" value={f.phone} onChange={set('phone')} /></div>
          <div><label>Brokerage</label><input value={f.brokerage} onChange={set('brokerage')} /></div></div>
        {err && <div className="err">{err}</div>}
        <div className="btns"><button className="btn sm">Create invite link</button></div>
      </form>
      {made && (<div className="card soft" style={{ marginTop: 12 }}>
        {made.approvedNow && <div className="ok">{made.email} had already signed up — they're approved now.</div>}
        <div className="linkbox"><input readOnly value={inviteLink(made)} onFocus={(e) => e.target.select()} /><button className="btn sm" onClick={() => copy(inviteLink(made))}>{copied ? 'Copied' : 'Copy'}</button></div>
        <div className="btns">
          {made.phone && <a className="btn sm" href={`sms:${made.phone.replace(/[^\d+]/g, '')}?&body=${encodeURIComponent(inviteText(made))}`}>Text it</a>}
          <a className="btn sm alt" href={`mailto:${made.email}?subject=${encodeURIComponent('Your Running With Tools realtor portal')}&body=${encodeURIComponent(inviteText(made))}`}>Email it</a>
          <button className="btn sm alt" onClick={() => copy(inviteText(made))}>Copy message</button>
        </div>
      </div>)}
      {list.length > 0 && (<table style={{ marginTop: 12 }}><thead><tr><th>Invited</th><th className="hide-sm">Brokerage</th><th>Status</th><th /></tr></thead>
        <tbody>{list.map((i) => <tr key={i.email}><td>{i.name || ''}<div className="small">{i.email}</div></td><td className="hide-sm small">{i.brokerage}</td>
          <td><span className={'badge' + (i.used_at ? ' solid' : '')}>{i.used_at ? `Joined ${fmtDate(i.used_at)}` : 'Not yet'}</span></td>
          <td className="num">{!i.used_at && <><button className="btn sm alt" onClick={() => copy(inviteLink(i))}>Copy link</button> <button className="btn sm alt" onClick={async () => { await sb.from('realtor_invites').delete().eq('email', i.email); load(); }}>Cancel</button></>}</td></tr>)}</tbody></table>)}
    </div>
  );
}

// ---------------- Realtors & portal users ----------------
export function People() {
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState('');
  const load = () => q(sb.from('profiles').select('*').order('created_at', { ascending: false })).then(setRows).catch((e) => setErr(e.message));
  useEffect(() => { load(); }, []);
  const setStatus = async (p, status) => {
    try {
      await q(sb.from('profiles').update({ status }).eq('user_id', p.user_id));
      await sb.from('activity').insert({ request_id: null, actor: 'owner', event: `Realtor ${status === 'active' ? 'approved' : status}`, detail: p.full_name || p.email });
      load();
    } catch (e) { setErr(e.message); }
  };
  const realtors = (rows || []).filter((p) => p.role === 'realtor');
  const customers = (rows || []).filter((p) => p.role === 'customer');
  const landlords = (rows || []).filter((p) => p.role === 'landlord');
  const pending = realtors.filter((p) => p.status === 'pending');
  const welcome = (p) => `Hi ${String(p.full_name || '').split(' ')[0] || 'there'}, your Running With Tools realtor account is approved. Sign in here: ${window.location.origin + window.location.pathname}#/portal`;
  return (
    <Page>
      <h1>Realtors, landlords &amp; portal accounts</h1>
      {err && <div className="err">{err}</div>}
      <Invites onChange={load} />
      {!rows ? <p>Loading…</p> : (<>
        <h2>Waiting for approval ({pending.length})</h2>
        {!pending.length && <p className="muted">No one waiting.</p>}
        {pending.map((p) => (
          <div key={p.user_id} className="card" style={{ borderColor: '#000' }}>
            <strong>{p.full_name || '(no name)'}</strong> · {p.brokerage || 'no brokerage given'}{p.license_no ? ` · License ${p.license_no}` : ''}
            <div className="small">{p.email}{p.phone ? <> · <a href={telHref(p.phone)}>{p.phone}</a></> : null} · signed up {fmtDate(p.created_at)}</div>
            <p className="small muted">Check the license on the SC LLR or NC Real Estate Commission lookup before approving.</p>
            <div className="btns"><button className="btn sm" onClick={() => setStatus(p, 'active')}>Approve</button><button className="btn sm danger" onClick={() => setStatus(p, 'rejected')}>Reject</button></div>
          </div>))}
        <h2 style={{ marginTop: 24 }}>Realtors</h2>
        <table><thead><tr><th>Name</th><th>Brokerage</th><th className="hide-sm">Contact</th><th>Status</th><th /></tr></thead>
          <tbody>{realtors.filter((p) => p.status !== 'pending').map((p) => (
            <tr key={p.user_id}><td>{p.full_name}</td><td>{p.brokerage}</td><td className="hide-sm small">{p.email}<br />{p.phone}</td>
              <td><span className="badge">{p.status}</span></td>
              <td className="num">{p.status === 'active'
                ? <><a className="btn sm alt" href={`sms:${String(p.phone || '').replace(/[^\d+]/g, '')}?&body=${encodeURIComponent(welcome(p))}`}>Text welcome</a> <button className="btn sm alt" onClick={() => setStatus(p, 'rejected')}>Turn off</button></>
                : <button className="btn sm alt" onClick={() => setStatus(p, 'active')}>Turn on</button>}</td></tr>))}</tbody></table>
        <h2 style={{ marginTop: 24 }}>Landlords &amp; property managers ({landlords.length})</h2>
        {landlords.length ? <table><thead><tr><th>Name</th><th>Company</th><th className="hide-sm">Contact</th><th className="hide-sm">Joined</th></tr></thead>
          <tbody>{landlords.map((p) => <tr key={p.user_id}><td>{p.full_name}</td><td>{p.brokerage}</td><td className="hide-sm small">{p.email}<br />{p.phone}</td><td className="hide-sm small">{fmtDate(p.created_at)}</td></tr>)}</tbody></table>
          : <p className="small muted">None yet. Landlords sign up at the portal and choose "Landlord / property manager" (no approval needed).</p>}
        <h2 style={{ marginTop: 24 }}>Customer accounts ({customers.length})</h2>
        <table><thead><tr><th>Name</th><th>Email</th><th className="hide-sm">Phone</th><th className="hide-sm">Joined</th></tr></thead>
          <tbody>{customers.map((p) => <tr key={p.user_id}><td>{p.full_name}</td><td className="small">{p.email}</td><td className="hide-sm">{p.phone}</td><td className="hide-sm small">{fmtDate(p.created_at)}</td></tr>)}</tbody></table>
      </>)}
    </Page>
  );
}

// ---------------- Inspections inbox ----------------
const ST = { uploaded: 'Uploaded', processing: 'AI reading', ready: 'Ready to price', error: 'AI error', converted: 'Estimate made' };
export function Inspections() {
  const [rows, setRows] = useState(null);
  const [err, setErr] = useState('');
  useEffect(() => {
    q(sb.from('inspections').select('id, status, created_at, ai_summary, ai_items, requested_by, properties(address, town, closing_date, repair_deadline, customers(name))').order('created_at', { ascending: false }).limit(200))
      .then(setRows).catch((e) => setErr(e.message));
  }, []);
  return (
    <Page>
      <h1>Inspections</h1>
      <p className="muted small">Inspection reports uploaded by realtors and customers. The AI drafts a work order with labor and materials; you review it and turn it into an estimate.</p>
      {err && <div className="err">{err}</div>}
      {!rows ? <p>Loading…</p> : !rows.length ? <p className="muted">None yet.</p> : (
        <div className="list">{rows.map((r) => {
          const items = r.ai_items?.items || [];
          const lo = items.reduce((a, i) => a + (Number(i.price_low) || 0), 0);
          const hi = items.reduce((a, i) => a + (Number(i.price_high) || 0), 0);
          return (
            <a key={r.id} className="req" href={`#/inspection/${r.id}`}>
              <div className="spread"><strong>{r.properties?.address}{r.properties?.town ? ', ' + r.properties.town : ''}</strong>
                <span className={'badge' + (r.status === 'ready' ? ' solid' : r.status === 'error' ? ' urgent' : '')}>{ST[r.status] || r.status}</span></div>
              <div className="small">Client: {r.properties?.customers?.name}{r.properties?.repair_deadline ? ` · Repairs due ${fmtDate(r.properties.repair_deadline)}` : ''}</div>
              {items.length > 0 && <div className="small">{items.length} items · rough range {fmt$(lo)} – {fmt$(hi)}</div>}
              <div className="small muted">Uploaded {fmtDateTime(r.created_at)}</div>
            </a>);
        })}</div>)}
    </Page>
  );
}

// ---------------- Review one inspection ----------------
const SEV = { must_fix: 'Must fix', recommended: 'Recommended', cosmetic: 'Cosmetic' };
export function InspectionReview({ id }) {
  const [d, setD] = useState(null);
  const [items, setItems] = useState([]);
  const [err, setErr] = useState('');
  const [busy, setBusy] = useState('');
  const [open, setOpen] = useState(null);
  const load = async () => {
    try {
      const insp = await q(sb.from('inspections').select('*, properties(id, address, town, customer_id, realtor_user_id, closing_date, repair_deadline, customers(name, phone, email))').eq('id', id).single());
      const ids = [insp.report_document_id, ...(insp.photo_document_ids || [])].filter(Boolean);
      const docs = ids.length ? await q(sb.from('documents').select('id, filename, storage_path, kind').in('id', ids)) : [];
      const s = await q(sb.from('settings').select('*').eq('id', 1).single());
      const by = insp.requested_by ? (await q(sb.from('profiles').select('full_name, email, phone, brokerage, role').eq('user_id', insp.requested_by)))[0] : null;
      setD({ insp, docs, s, by });
      setItems((insp.ai_items?.items || []).map((i) => ({ ...i, include: i.severity !== 'cosmetic' && !i.licensed_trade_required })));
    } catch (e) { setErr(e.message); }
  };
  useEffect(() => { load(); }, [id]);
  useEffect(() => {
    if (!d || !['uploaded', 'processing'].includes(d.insp.status)) return undefined;
    const t = setInterval(load, 6000);
    return () => clearInterval(t);
  }, [d?.insp?.status]);

  const s = d?.s;
  const rate = Number(s?.hourly_rate) || 75;
  const mk = 1 + (Number(s?.material_markup_pct) || 0) / 100;
  const priceOf = (i) => {
    const mats = (i.materials || []).reduce((a, m) => a + (Number(m.qty) || 0) * (Number(m.unit_cost) || 0), 0);
    return { labor: round2((Number(i.labor_hours) || 0) * rate), matCost: round2(mats), matPrice: round2(mats * mk) };
  };
  const chosen = items.filter((i) => i.include);
  const totals = useMemo(() => chosen.reduce((a, i) => { const p = priceOf(i); return { labor: a.labor + p.labor, mat: a.mat + p.matPrice, cost: a.cost + p.matCost, hrs: a.hrs + (Number(i.labor_hours) || 0) }; }, { labor: 0, mat: 0, cost: 0, hrs: 0 }), [items, s]);
  const trip = Number(s?.trip_charge) || 0;
  const minC = Number(s?.min_charge) || 0;
  const est = Math.max(totals.labor + totals.mat + trip, chosen.length ? minC : 0);

  const edit = (k, field) => (e) => setItems(items.map((x, j) => (j === k ? { ...x, [field]: e.target.type === 'checkbox' ? e.target.checked : e.target.value } : x)));
  const editMat = (k, mi, field) => (e) => setItems(items.map((x, j) => (j === k ? { ...x, materials: x.materials.map((m, n) => (n === mi ? { ...m, [field]: e.target.value } : m)) } : x)));

  const rerun = async () => {
    setBusy('Re-running…'); setErr('');
    const { error } = await sb.functions.invoke('inspection-ai', { body: { inspection_id: id } });
    if (error) setErr(error.message);
    setBusy(''); load();
  };
  const saveEdits = async () => {
    await q(sb.from('inspections').update({ ai_items: { ...d.insp.ai_items, items: items.map(({ include, ...i }) => ({ ...i, include })) } }).eq('id', id));
  };
  const convert = async () => {
    if (!chosen.length) return setErr('Pick at least one item.');
    setBusy('Creating…'); setErr('');
    try {
      await saveEdits();
      const p = d.insp.properties;
      const trades = [...new Set(chosen.map((i) => i.trade))];
      const desc = `From home inspection (${fmtDate(d.insp.created_at)}):\n` + chosen.map((i) => `• ${i.title}${i.location ? ' — ' + i.location : ''}`).join('\n')
        + (p.repair_deadline ? `\n\nRepair deadline: ${fmtDate(p.repair_deadline)}` : '');
      const req = await q(sb.from('requests').insert({
        customer_id: p.customer_id, property_id: p.id, work_types: trades, description: desc, urgency: p.repair_deadline ? 'Within a week' : 'Within a month',
        source: 'inspection AI', realtor_user_id: p.realtor_user_id, returning_customer: false,
      }).select('id, number').single());
      const valid = new Date(); valid.setDate(valid.getDate() + Number(s.estimate_valid_days || 30));
      const e = await q(sb.from('estimates').insert({
        request_id: req.id, scope_text: `Repairs from the home inspection report:\n` + chosen.map((i) => `• ${i.title}${i.location ? ' (' + i.location + ')' : ''}: ${i.description}`).join('\n'),
        markup_pct: 0, tax_rate_pct: s.tax_rate_pct, deposit_pct: s.default_deposit_pct, agreement_text: s.agreement_text, valid_until: valid.toISOString().slice(0, 10),
      }).select('id').single());
      const rows = [];
      chosen.forEach((i) => {
        const pr = priceOf(i);
        if (Number(i.labor_hours) > 0) rows.push({ kind: 'labor', description: `${i.title}${i.location ? ' — ' + i.location : ''}`, qty: Number(i.labor_hours), unit: 'hr', unit_cost: 0, unit_price: rate, taxable: false });
        if (pr.matCost > 0) rows.push({ kind: 'material', description: `Materials: ${i.title}`, qty: 1, unit: 'lot', unit_cost: pr.matCost, unit_price: pr.matPrice, taxable: false });
      });
      if (trip) rows.push({ kind: 'other', description: 'Trip charge', qty: 1, unit: '', unit_cost: 0, unit_price: trip, taxable: false });
      await q(sb.from('estimate_items').insert(rows.map((r, k) => ({ ...r, estimate_id: e.id, sort: k }))));
      await q(sb.from('inspections').update({ status: 'converted', request_id: req.id, estimate_id: e.id }).eq('id', id));
      await sb.from('activity').insert({ request_id: req.id, actor: 'owner', event: 'Estimate drafted from inspection AI', detail: `${chosen.length} items` });
      window.location.hash = `/request/${req.id}`;
    } catch (x) { setErr(x.message); setBusy(''); }
  };

  if (err && !d) return <Page><div className="err">{err}</div></Page>;
  if (!d) return <Page>Loading…</Page>;
  const { insp, docs, by } = d;
  const p = insp.properties;
  return (
    <Page>
      <p className="small"><a href="#/inspections">← Inspections</a></p>
      <div className="spread"><h1>{p.address}{p.town ? ', ' + p.town : ''}</h1><span className="badge">{ST[insp.status]}</span></div>
      <div className="card soft small">
        Client: <strong>{p.customers?.name}</strong>{p.customers?.phone ? ` · ${p.customers.phone}` : ''}{p.customers?.email ? ` · ${p.customers.email}` : ''}<br />
        Uploaded by: {by ? `${by.full_name || by.email} (${by.role}${by.brokerage ? ', ' + by.brokerage : ''})${by.phone ? ' · ' + by.phone : ''}` : '—'}<br />
        {p.closing_date && <>Closing {fmtDate(p.closing_date)} · </>}{p.repair_deadline && <>Repair deadline <strong>{fmtDate(p.repair_deadline)}</strong></>}
        {insp.notes && <p style={{ margin: '6px 0 0' }}>Notes: {insp.notes}</p>}
        <div className="btns">{docs.map((x) => <button key={x.id} className="btn sm alt" onClick={() => openDoc(x.storage_path)}>{x.kind === 'inspection' ? '📄 ' : ''}{x.filename}</button>)}</div>
      </div>
      {['uploaded', 'processing'].includes(insp.status) && <div className="card">The AI is reading the report. This usually takes 1–3 minutes; this page refreshes itself.</div>}
      {insp.status === 'error' && <div className="err">AI couldn't finish: {insp.ai_error}</div>}
      {err && <div className="err">{err}</div>}
      {insp.ai_summary && <div className="card"><h2>Summary</h2><p>{insp.ai_summary}</p>
        <p className="small muted">Prices use your price book: {fmt$(rate)}/hr labor, materials +{s.material_markup_pct}%, trip {fmt$(trip)}, minimum {fmt$(minC)}. AI material prices are typical retail guesses — check big-ticket items.</p></div>}

      {items.length > 0 && (<>
        <h2>Work order ({chosen.length} of {items.length} included)</h2>
        <p className="small muted">Cosmetic and licensed-trade items start unchecked. Click a row to edit hours and materials.</p>
        <table className="items">
          <thead><tr><th /><th>Item</th><th className="hide-sm">Trade</th><th className="num">Hrs</th><th className="num hide-sm">Materials</th><th className="num">Price</th></tr></thead>
          <tbody>{items.map((i, k) => {
            const pr = priceOf(i);
            return (<React.Fragment key={k}>
              <tr style={{ opacity: i.include ? 1 : 0.55 }}>
                <td><input type="checkbox" checked={!!i.include} onChange={edit(k, 'include')} /></td>
                <td><button className="link" style={{ textAlign: 'left' }} onClick={() => setOpen(open === k ? null : k)}>{i.title}</button>
                  <div className="small muted">{i.location}{i.source_page ? ` · p.${i.source_page}` : ''}</div>
                  <div><span className={'badge' + (i.severity === 'must_fix' ? ' urgent' : '')}>{SEV[i.severity] || i.severity}</span>{i.licensed_trade_required && <> <span className="badge solid">Licensed trade</span></>}</div></td>
                <td className="hide-sm small">{i.trade}</td>
                <td className="num">{Number(i.labor_hours) || 0}</td>
                <td className="num hide-sm">{fmt$(pr.matPrice)}<div className="small muted">cost {fmt$(pr.matCost)}</div></td>
                <td className="num">{fmt$(pr.labor + pr.matPrice)}</td>
              </tr>
              {open === k && <tr><td /><td colSpan={5}>
                <p className="small">{i.description}</p>{i.notes && <p className="small muted">Note: {i.notes}</p>}
                <div className="row"><div><label>Title</label><input value={i.title} onChange={edit(k, 'title')} /></div><div style={{ flex: '0 1 120px' }}><label>Labor hours</label><input type="number" step="0.25" value={i.labor_hours} onChange={edit(k, 'labor_hours')} /></div></div>
                <label>Materials</label>
                {(i.materials || []).map((m, mi) => <div key={mi} className="row" style={{ marginBottom: 4 }}>
                  <input value={m.item} onChange={editMat(k, mi, 'item')} />
                  <input style={{ flex: '0 1 80px' }} type="number" value={m.qty} onChange={editMat(k, mi, 'qty')} />
                  <input style={{ flex: '0 1 100px' }} type="number" step="0.01" value={m.unit_cost} onChange={editMat(k, mi, 'unit_cost')} /></div>)}
                <button className="btn sm alt" onClick={() => setItems(items.map((x, j) => (j === k ? { ...x, materials: [...(x.materials || []), { item: '', qty: 1, unit_cost: 0 }] } : x)))}>+ Material</button>
              </td></tr>}
            </React.Fragment>);
          })}</tbody>
        </table>
        {(insp.ai_items?.not_covered || []).length > 0 && <div className="card soft" style={{ marginTop: 14 }}><h3>Refer out / not covered</h3><ul className="small">{insp.ai_items.not_covered.map((x, k) => <li key={k}>{x}</li>)}</ul></div>}
        <div className="totals" style={{ marginTop: 14 }}>
          <div><span>Labor ({round2(totals.hrs)} hrs)</span><span>{fmt$(totals.labor)}</span></div>
          <div><span>Materials (your cost {fmt$(totals.cost)})</span><span>{fmt$(totals.mat)}</span></div>
          {trip > 0 && <div><span>Trip charge</span><span>{fmt$(trip)}</span></div>}
          <div className="grand"><span>Estimate before tax</span><span>{fmt$(est)}</span></div>
          {est > totals.labor + totals.mat + trip && <div className="small muted">Raised to your minimum job charge — adjust on the estimate.</div>}
        </div>
        {insp.status !== 'converted' ? (
          <div className="btns"><button className="btn" disabled={!!busy} onClick={convert}>{busy || 'Create request + estimate draft'}</button>
            <button className="btn alt" disabled={!!busy} onClick={async () => { setBusy('Saving…'); try { await saveEdits(); } catch (x) { setErr(x.message); } setBusy(''); }}>Save edits</button>
            <button className="btn alt" disabled={!!busy} onClick={rerun}>Re-run AI</button></div>
        ) : <div className="btns"><a className="btn" href={`#/request/${insp.request_id}`}>Open the job</a></div>}
        <p className="small muted">The estimate is created as a draft. Review it on the job page, then send it — the client signs; the realtor can see it in their portal.</p>
      </>)}
      {!items.length && ['ready', 'error'].includes(insp.status) && <div className="btns"><button className="btn alt" disabled={!!busy} onClick={rerun}>{busy || 'Run the AI again'}</button></div>}
    </Page>
  );
}
