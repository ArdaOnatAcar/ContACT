'use client';
import { useEffect, useRef, useState, type RefObject } from 'react';
import { gsap } from 'gsap';
import { ScrollTrigger } from 'gsap/ScrollTrigger';

if (typeof window !== 'undefined') gsap.registerPlugin(ScrollTrigger);

/**
 * Scroll progress (0..1) of a tall section whose inner stage is pinned (sticky).
 * Returns a ref (read every frame by 3D scenes) and a state value (for DOM overlays).
 */
export function useScrollProgress(target: RefObject<HTMLElement>) {
  const ref = useRef(0);
  const [p, setP] = useState(0);
  useEffect(() => {
    if (!target.current) return;
    const st = ScrollTrigger.create({
      trigger: target.current,
      start: 'top top',
      end: 'bottom bottom',
      scrub: true,
      onUpdate: (self) => {
        ref.current = self.progress;
        setP(self.progress);
      },
    });
    ref.current = st.progress;
    setP(st.progress);
    // page height can change once fonts / lite mode settle
    const id = window.setTimeout(() => ScrollTrigger.refresh(), 400);
    return () => {
      window.clearTimeout(id);
      st.kill();
    };
  }, [target]);
  return { ref, p };
}

export { gsap, ScrollTrigger };
