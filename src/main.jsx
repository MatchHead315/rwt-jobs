import React, { useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import './styles.css';
import { sb } from './lib.js';
import { QuoteForm, SubPage, EstimatePage, InvoicePage, WorkOrderPage } from './public.jsx';
import { Login, Dashboard, RequestDetail, Subs, Settings, NewRequest } from './owner.jsx';

function useHash() {
  const get = () => {
    const h = window.location.hash.replace(/^#/, '');
    if (h.includes('access_token') || h.includes('error_description')) return '/';
    return h.startsWith('/') ? h : '/';
  };
  const [h, setH] = useState(get());
  useEffect(() => {
    const on = () => setH(get());
    window.addEventListener('hashchange', on);
    return () => window.removeEventListener('hashchange', on);
  }, []);
  return h;
}

function OwnerGate({ children }) {
  const [state, setState] = useState({ loading: true, session: null, admin: false });
  useEffect(() => {
    let alive = true;
    const check = async (session) => {
      if (!session) return alive && setState({ loading: false, session: null, admin: false });
      // clean the sign-in tokens out of the address bar
      if (window.location.hash.includes('access_token')) window.history.replaceState(null, '', window.location.pathname + '#/');
      const { data } = await sb.rpc('is_admin');
      if (alive) setState({ loading: false, session, admin: !!data });
    };
    sb.auth.getSession().then(({ data }) => check(data.session));
    const { data: sub } = sb.auth.onAuthStateChange((_e, session) => check(session));
    return () => { alive = false; sub.subscription.unsubscribe(); };
  }, []);
  if (state.loading) return <div className="wrap">Loading…</div>;
  if (!state.session) return <Login />;
  if (!state.admin) return (
    <div className="wrap narrow"><div className="err">This account doesn't have access.</div>
      <button className="btn alt" onClick={() => sb.auth.signOut()}>Sign out</button></div>
  );
  return children;
}

function App() {
  const h = useHash();
  const path = h.split('?')[0];
  const parts = path.split('/').filter(Boolean);
  const [a, b] = parts;

  // Public pages (no login)
  if (a === 'quote') return <QuoteForm />;
  if (a === 's' && b) return <SubPage token={b} />;
  if (a === 'e' && b) return <EstimatePage token={b} />;
  if (a === 'i' && b) return <InvoicePage token={b} />;
  if (a === 'w' && b) return <WorkOrderPage token={b} />;

  // Owner pages
  let page;
  if (a === 'request' && b) page = <RequestDetail id={b} />;
  else if (a === 'subs') page = <Subs />;
  else if (a === 'settings') page = <Settings />;
  else if (a === 'new') page = <NewRequest />;
  else page = <Dashboard />;
  return <OwnerGate>{page}</OwnerGate>;
}

createRoot(document.getElementById('root')).render(<App />);
