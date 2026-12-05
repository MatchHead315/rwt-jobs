import React, { useEffect, useRef, useState } from 'react';

export const reduceMotion = () => typeof window !== 'undefined' && !!window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;

// A number that counts up from where it was to its new value (from 0 the first time). Shows the
// final number straight away for people who have "reduce motion" turned on.
// With onceKey it only counts up the first time that number shows in this visit (the sidebar is on every
// office screen, so its numbers should not count up again on each one).
const counted = new Set();
export function CountUp({ value, format = (n) => String(n), ms = 900, onceKey }) {
  const target = Number(value);
  const [shown, setShown] = useState(() => (reduceMotion() || !Number.isFinite(target) || (onceKey && counted.has(onceKey)) ? target : 0));
  if (onceKey && Number.isFinite(target)) counted.add(onceKey);
  const from = useRef(shown);
  useEffect(() => {
    if (!Number.isFinite(target) || reduceMotion()) { setShown(target); from.current = target; return undefined; }
    const start = from.current, t0 = performance.now();
    let raf = 0;
    const step = (t) => {
      const p = Math.min(1, (t - t0) / ms);
      const v = start + (target - start) * (1 - Math.pow(1 - p, 3));
      setShown(p < 1 ? v : target);
      if (p < 1) raf = requestAnimationFrame(step); else from.current = target;
    };
    raf = requestAnimationFrame(step);
    return () => { cancelAnimationFrame(raf); from.current = target; };
  }, [target, ms]);
  if (!Number.isFinite(target)) return <>{value}</>;
  return <>{format(Number.isInteger(target) ? Math.round(shown) : shown)}</>;
}
