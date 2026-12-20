'use client';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import { riskColor } from '@/lib/expressions';

export function Eyebrow({ children }: { children: ReactNode }) {
  return <p className="eyebrow">{children}</p>;
}

/** Fades content up when it scrolls into view. */
export function Reveal({ children, className = '', delay = 0 }: { children: ReactNode; className?: string; delay?: number }) {
  const ref = useRef<HTMLDivElement>(null);
  const [shown, setShown] = useState(false);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(
      ([e]) => {
        if (e.isIntersecting) {
          setShown(true);
          io.disconnect();
        }
      },
      { rootMargin: '0px 0px -10% 0px' },
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return (
    <div
      ref={ref}
      className={`reveal ${shown ? 'reveal-in' : ''} ${className}`}
      style={{ transitionDelay: `${delay}ms` }}
    >
      {children}
    </div>
  );
}

export function PageHero({ eyebrow, title, sub, children }: { eyebrow: string; title: string; sub?: string; children?: ReactNode }) {
  return (
    <section className="relative z-10 mx-auto max-w-site px-5 pb-12 pt-36 md:px-8 md:pt-44">
      <Reveal>
        <Eyebrow>{eyebrow}</Eyebrow>
        <h1 className="mt-4 max-w-4xl font-display text-4xl font-bold leading-[1.05] tracking-tight text-white md:text-6xl">{title}</h1>
        {sub && <p className="mt-5 max-w-2xl text-lg text-mist">{sub}</p>}
        {children}
      </Reveal>
    </section>
  );
}

/** Semi-circular gauge, value 0..1 (green → yellow → red). */
export function Gauge({ value, label, size = 180 }: { value: number; label?: string; size?: number }) {
  const r = 70;
  const a = Math.PI * (1 - value);
  const x = Math.cos(a) * r;
  const y = -Math.sin(a) * r;
  const arc = (from: number, to: number) => {
    const a0 = Math.PI * (1 - from);
    const a1 = Math.PI * (1 - to);
    return `M ${Math.cos(a0) * r} ${-Math.sin(a0) * r} A ${r} ${r} 0 0 1 ${Math.cos(a1) * r} ${-Math.sin(a1) * r}`;
  };
  return (
    <svg viewBox="-90 -85 180 100" width={size} role="img" aria-label={label ?? `Gauge ${Math.round(value * 100)}%`}>
      <path d={arc(0, 0.4)} stroke="#2BD67B" strokeWidth={10} fill="none" opacity={0.35} />
      <path d={arc(0.4, 0.7)} stroke="#FFC93C" strokeWidth={10} fill="none" opacity={0.35} />
      <path d={arc(0.7, 1)} stroke="#FF4D4D" strokeWidth={10} fill="none" opacity={0.35} />
      <path d={arc(0, Math.max(0.001, value))} stroke={riskColor(value)} strokeWidth={10} fill="none" strokeLinecap="round" />
      <line x1={0} y1={0} x2={x * 0.82} y2={y * 0.82} stroke="white" strokeWidth={3} strokeLinecap="round" />
      <circle r={6} fill="white" />
    </svg>
  );
}

export function Sparkline({ data, color = '#2BD67B', w = 120, h = 32 }: { data: number[]; color?: string; w?: number; h?: number }) {
  if (data.length < 2) return <svg width={w} height={h} />;
  const pts = data.map((v, i) => `${(i / (data.length - 1)) * w},${h - 2 - v * (h - 4)}`).join(' ');
  return (
    <svg width={w} height={h} aria-hidden>
      <polyline points={pts} fill="none" stroke={color} strokeWidth={1.8} strokeLinejoin="round" />
    </svg>
  );
}

export function Metric({ label, value, color }: { label: string; value: string; color?: string }) {
  return (
    <div className="flex items-baseline justify-between gap-4 border-b border-white/10 py-2.5 last:border-0">
      <span className="text-sm text-mist">{label}</span>
      <span className="font-mono text-lg tabular-nums" style={{ color: color ?? 'white' }}>{value}</span>
    </div>
  );
}
