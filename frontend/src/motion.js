import { useEffect, useRef, useState } from "react";

const still = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;

/** True once the element has been on screen. Stays true, so nothing replays on scroll back. */
export function useSeen() {
  const ref = useRef(null);
  const [seen, setSeen] = useState(() => !("IntersectionObserver" in window));
  useEffect(() => {
    if (seen || !ref.current) return;
    const io = new IntersectionObserver(([e]) => e.isIntersecting && setSeen(true), { threshold: 0.15 });
    io.observe(ref.current);
    return () => io.disconnect();
  }, [seen]);
  return [ref, seen];
}

/** Glides towards a number. Reduced motion goes straight to the result. */
export function useTween(target, ms = 450) {
  const [value, setValue] = useState(target);
  const from = useRef(target);
  useEffect(() => {
    if (still()) { from.current = target; setValue(target); return; }
    const start = from.current, t0 = performance.now();
    let frame = requestAnimationFrame(function step(now) {
      const p = Math.min(Math.max((now - t0) / ms, 0), 1);
      from.current = start + (target - start) * (1 - (1 - p) ** 3);
      setValue(from.current);
      if (p < 1) frame = requestAnimationFrame(step);
    });
    return () => cancelAnimationFrame(frame);
  }, [target, ms]);
  return value;
}
