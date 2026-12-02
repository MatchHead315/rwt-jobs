import React, { useEffect, useRef, useState } from 'react';
import { portal } from './lib.js';

// Google Places address autocomplete (Places API "New").
// Falls back to a plain text box if no Maps key is set or Google can't load.

const LAKE_WYLIE = { lat: 35.1085, lng: -81.0425 };
let loader = null;

function loadGoogle(key) {
  if (window.google?.maps?.importLibrary) return Promise.resolve();
  if (loader) return loader;
  loader = new Promise((resolve, reject) => {
    const s = document.createElement('script');
    s.src = `https://maps.googleapis.com/maps/api/js?key=${encodeURIComponent(key)}&loading=async&v=weekly&callback=__rwtMapsReady`;
    s.async = true;
    window.__rwtMapsReady = () => resolve();
    s.onerror = () => reject(new Error('maps failed'));
    document.head.appendChild(s);
  });
  return loader;
}

let keyPromise = null;
const getKey = () => (keyPromise ||= portal('public_config').then((r) => r.maps_key || '').catch(() => ''));

function partsFrom(components) {
  const get = (type, short = false) => {
    const c = (components || []).find((x) => x.types.includes(type));
    return c ? (short ? c.shortText : c.longText) : '';
  };
  const street = [get('street_number'), get('route')].filter(Boolean).join(' ');
  const unit = get('subpremise');
  return {
    street: unit ? `${street} #${unit}` : street,
    town: get('locality') || get('postal_town') || get('sublocality') || get('neighborhood') || get('administrative_area_level_3'),
    zip: get('postal_code'),
    state: get('administrative_area_level_1', true),
  };
}

/**
 * props.value: current street text
 * props.onText(text): typing
 * props.onPick({ street, town, zip, state, lat, lng, place_id, formatted })
 */
export function AddressInput({ value, onText, onPick, required }) {
  const [ready, setReady] = useState(false);
  const [sugs, setSugs] = useState([]);
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(-1);
  const lib = useRef(null);
  const token = useRef(null);
  const timer = useRef(null);
  const lastPicked = useRef('');

  useEffect(() => {
    let alive = true;
    (async () => {
      const key = await getKey();
      if (!key) return;
      try {
        await loadGoogle(key);
        lib.current = await window.google.maps.importLibrary('places');
        if (alive) setReady(true);
      } catch { /* plain input fallback */ }
    })();
    return () => { alive = false; };
  }, []);

  const search = (text) => {
    clearTimeout(timer.current);
    if (!ready || text.trim().length < 3 || text === lastPicked.current) { setSugs([]); return; }
    timer.current = setTimeout(async () => {
      try {
        const { AutocompleteSuggestion, AutocompleteSessionToken } = lib.current;
        if (!token.current) token.current = new AutocompleteSessionToken();
        const { suggestions } = await AutocompleteSuggestion.fetchAutocompleteSuggestions({
          input: text,
          sessionToken: token.current,
          includedRegionCodes: ['us'],
          includedPrimaryTypes: ['street_address', 'premise', 'subpremise'],
          locationBias: { center: LAKE_WYLIE, radius: 50000 },
        });
        setSugs((suggestions || []).filter((s) => s.placePrediction).slice(0, 5));
        setOpen(true); setActive(-1);
      } catch { setSugs([]); }
    }, 220);
  };

  const pick = async (s) => {
    setOpen(false); setSugs([]);
    try {
      const place = s.placePrediction.toPlace();
      await place.fetchFields({ fields: ['addressComponents', 'formattedAddress', 'location'] });
      const p = partsFrom(place.addressComponents);
      const street = p.street || s.placePrediction.mainText?.text || s.placePrediction.text.text;
      lastPicked.current = street;
      onPick({ ...p, street, lat: place.location?.lat(), lng: place.location?.lng(), place_id: place.id, formatted: place.formattedAddress });
    } catch {
      onText(s.placePrediction.text.text);
    } finally {
      token.current = null; // session ends after a pick
    }
  };

  const onKey = (e) => {
    if (!open || !sugs.length) return;
    if (e.key === 'ArrowDown') { e.preventDefault(); setActive((a) => Math.min(a + 1, sugs.length - 1)); }
    else if (e.key === 'ArrowUp') { e.preventDefault(); setActive((a) => Math.max(a - 1, 0)); }
    else if (e.key === 'Enter' && active >= 0) { e.preventDefault(); pick(sugs[active]); }
    else if (e.key === 'Escape') setOpen(false);
  };

  return (
    <div className="ac">
      <input
        required={required}
        value={value}
        onChange={(e) => { onText(e.target.value); search(e.target.value); }}
        onKeyDown={onKey}
        onBlur={() => setTimeout(() => setOpen(false), 150)}
        onFocus={() => sugs.length && setOpen(true)}
        autoComplete={ready ? 'off' : 'street-address'}
        placeholder={ready ? 'Start typing your address…' : ''}
        role="combobox"
        aria-expanded={open}
      />
      {open && sugs.length > 0 && (
        <ul className="ac-list" role="listbox">
          {sugs.map((s, i) => (
            <li key={s.placePrediction.placeId} role="option" aria-selected={i === active}
              className={i === active ? 'on' : ''} onMouseDown={(e) => { e.preventDefault(); pick(s); }}>
              <strong>{s.placePrediction.mainText?.text || s.placePrediction.text.text}</strong>
              <span>{s.placePrediction.secondaryText?.text || ''}</span>
            </li>))}
          <li className="ac-foot">Powered by Google</li>
        </ul>)}
    </div>
  );
}
