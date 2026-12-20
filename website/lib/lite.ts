'use client';
import { useEffect, useState } from 'react';

/**
 * "Lite" mode = small screens, coarse pointers or prefers-reduced-motion.
 * In lite mode no WebGL is loaded: 3D scenes are replaced by light SVG versions.
 * Returns null until measured on the client.
 */
export function useLite(): boolean | null {
  const [lite, setLite] = useState<boolean | null>(null);
  useEffect(() => {
    const mq = [
      window.matchMedia('(max-width: 767px)'),
      window.matchMedia('(prefers-reduced-motion: reduce)'),
    ];
    const update = () => {
      let noGL = false;
      try {
        const c = document.createElement('canvas');
        noGL = !(c.getContext('webgl2') || c.getContext('webgl'));
      } catch {
        noGL = true;
      }
      const forced = new URLSearchParams(location.search).get('lite');
      setLite(forced === '1' ? true : forced === '0' ? false : mq.some((m) => m.matches) || noGL);
    };
    update();
    mq.forEach((m) => m.addEventListener('change', update));
    return () => mq.forEach((m) => m.removeEventListener('change', update));
  }, []);
  return lite;
}

export function useReducedMotion() {
  const [r, setR] = useState(false);
  useEffect(() => {
    const m = window.matchMedia('(prefers-reduced-motion: reduce)');
    setR(m.matches);
    const f = () => setR(m.matches);
    m.addEventListener('change', f);
    return () => m.removeEventListener('change', f);
  }, []);
  return r;
}
