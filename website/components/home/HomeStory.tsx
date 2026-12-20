'use client';
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useCallback, useRef, useState, type PointerEvent } from 'react';
import { useI18n } from '@/lib/i18n';
import { useLite } from '@/lib/lite';
import { useScrollProgress } from '@/lib/scroll';
import { seg, windowFade } from '@/lib/math';
import { riskColor } from '@/lib/expressions';
import { Gauge, Metric, Sparkline } from '../ui/Bits';
import HomeStoryLite from './HomeStoryLite';

const HomeScene = dynamic(() => import('../three/HomeScene'), { ssr: false });

// Must match STORY in components/three/HomeScene.tsx
const S = {
  incident: [0.12, 0.32],
  face: [0.38, 0.6],
  faceMorph: [0.39, 0.57],
  scenarios: [0.65, 0.8],
  referee: [0.85, 1],
};

export default function HomeStory() {
  const lite = useLite();
  if (lite === null) return <div className="h-screen" />;
  if (lite) return <HomeStoryLite />;
  return <HomeStory3D />;
}

function HomeStory3D() {
  const { t } = useI18n();
  const h = t.home;
  const container = useRef<HTMLDivElement>(null);
  const { ref: progress, p } = useScrollProgress(container);
  const slider = useRef(0.5);
  const [sl, setSl] = useState(0.5);
  const setSlider = useCallback((v: number) => {
    const c = Math.min(0.98, Math.max(0.02, v));
    slider.current = c;
    setSl(c);
  }, []);
  const dragging = useRef(false);
  const onPointer = (e: PointerEvent<HTMLDivElement>) => {
    if (e.type === 'pointerdown') {
      dragging.current = true;
      (e.target as HTMLElement).setPointerCapture?.(e.pointerId);
    }
    if (e.type === 'pointerup' || e.type === 'pointercancel') dragging.current = false;
    if (dragging.current) {
      const r = e.currentTarget.getBoundingClientRect();
      setSlider((e.clientX - r.left) / r.width);
    }
  };

  const tInc = seg(p, S.incident[0] + 0.01, S.incident[1]) * 4;
  const fm = seg(p, S.faceMorph[0], S.faceMorph[1]);
  const risk = 0.1 + fm * 0.8;
  const riskLabel = risk < 0.4 ? h.face.low : risk < 0.7 ? h.face.mid : h.face.high;
  const spark = Array.from({ length: Math.max(2, Math.round(fm * 24)) }, (_, i) => 0.1 + (i / 24) * 0.8 + Math.sin(i * 1.7) * 0.05);
  const heroO = 1 - seg(p, 0.02, 0.055);
  const incO = windowFade(p, S.incident[0], S.incident[1] - 0.01, 0.02);
  const faceO = windowFade(p, S.face[0], S.face[1], 0.02);
  const scenO = windowFade(p, S.scenarios[0], S.scenarios[1], 0.02);
  const refO = windowFade(p, S.referee[0] + 0.005, 1.2, 0.02);
  const cardO = seg(p, 0.87, 0.9);
  const whistle = seg(p, 0.925, 0.96);

  return (
    <section ref={container} className="relative" style={{ height: '700vh' }} aria-label="ContACT story">
      <div className="sticky top-0 h-screen w-full overflow-hidden">
        <HomeScene progress={progress} slider={slider} />
        {/* vignette for legibility */}
        <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,transparent_40%,rgba(11,18,32,0.7)_100%)]" />

        {/* 1 — hero */}
        <div className="absolute inset-0 flex items-center" style={{ opacity: heroO, visibility: heroO > 0 ? 'visible' : 'hidden' }}>
          <div className="mx-auto w-full max-w-site px-5 md:px-8">
            <div className="max-w-xl">
              <p className="eyebrow">{h.hero.eyebrow}</p>
              <h1 className="mt-5 font-display text-5xl font-bold leading-[1.02] tracking-tight md:text-7xl">{h.hero.h1}</h1>
              <p className="mt-6 max-w-md text-lg text-mist">{h.hero.sub}</p>
              <div className="mt-9 flex flex-wrap gap-3">
                <Link href="/contact/" className="btn-primary">{t.common.requestDemo}</Link>
                <Link href="/how-it-works/" className="btn-ghost">{t.common.seeHow}</Link>
              </div>
            </div>
          </div>
          <div className="bob absolute bottom-8 left-1/2 -translate-x-1/2 font-mono text-xs uppercase tracking-[0.3em] text-mist">
            {t.common.scroll} ↓
          </div>
        </div>

        {/* 2 — incident */}
        <div className="pointer-events-none absolute inset-0" style={{ opacity: incO, visibility: incO > 0 ? 'visible' : 'hidden' }}>
          <div className="mx-auto max-w-site px-5 pt-28 md:px-8">
            <p className="eyebrow">{h.incident.eyebrow}</p>
            <h2 className="mt-3 max-w-lg font-display text-3xl font-bold md:text-4xl">{h.incident.title}</h2>
            <p className="mt-3 max-w-md text-mist">{h.incident.sub}</p>
          </div>
          <div className="absolute inset-x-0 bottom-10 mx-auto max-w-3xl px-5">
            <div className="glass flex items-center gap-4 px-5 py-3">
              <span className="font-mono text-sm tabular-nums text-pitch">00:{tInc.toFixed(2).padStart(5, '0')}</span>
              <div className="relative h-1.5 flex-1 rounded-full bg-white/10">
                <div className="absolute inset-y-0 left-0 rounded-full bg-pitch" style={{ width: `${(tInc / 4) * 100}%` }} />
                <div className="absolute top-1/2 h-3 w-0.5 -translate-y-1/2 bg-card" style={{ left: '40%' }} title="contact" />
              </div>
              <span className="font-mono text-sm text-mist">00:04.00</span>
            </div>
          </div>
        </div>

        {/* 3 — face close-up */}
        <div className="pointer-events-none absolute inset-0" style={{ opacity: faceO, visibility: faceO > 0 ? 'visible' : 'hidden' }}>
          <div className="mx-auto flex h-full max-w-site items-end justify-between gap-8 px-5 pb-14 md:items-center md:px-8 md:pb-0">
            <div className="hidden max-w-sm self-end pb-16 md:block">
              <p className="eyebrow">{h.face.eyebrow}</p>
              <h2 className="mt-3 font-display text-3xl font-bold md:text-4xl">{h.face.title}</h2>
              <p className="mt-3 text-mist">{h.face.sub}</p>
            </div>
            <div className="glass ml-auto w-full max-w-sm p-6">
              <div className="flex items-center justify-between">
                <p className="font-mono text-xs uppercase tracking-widest text-mist">{h.face.card}</p>
                <span className="relative flex h-2.5 w-2.5 text-risk">
                  <span className="pulse-ring relative h-2.5 w-2.5 rounded-full bg-risk" />
                </span>
              </div>
              <div className="mt-4">
                <Metric label={h.face.delay} value={`${(fm * 0.8).toFixed(1)} s`} />
                <Metric label={h.face.consistency} value={`${Math.round(100 - fm * 77)}%`} color={riskColor(fm)} />
                <Metric label={h.face.gaze} value={fm > 0.6 ? h.face.yes : h.face.no} color={fm > 0.6 ? '#FF4D4D' : undefined} />
              </div>
              <div className="mt-4 flex items-end justify-between">
                <Gauge value={risk} size={150} />
                <Sparkline data={spark} color={riskColor(risk)} w={110} />
              </div>
              <p className="mt-2 text-xs uppercase tracking-widest text-mist">{h.face.signal}</p>
              <p className="font-display text-xl font-bold" style={{ color: riskColor(risk) }}>{riskLabel}</p>
            </div>
          </div>
        </div>

        {/* 4 — two scenarios */}
        <div className="absolute inset-0" style={{ opacity: scenO, visibility: scenO > 0.05 ? 'visible' : 'hidden' }}>
          <div className="pointer-events-none absolute inset-x-0 top-24 text-center">
            <p className="eyebrow">{h.scenarios.eyebrow}</p>
            <h2 className="mt-3 font-display text-3xl font-bold md:text-4xl">{h.scenarios.title}</h2>
            <p className="mt-2 text-mist">{h.scenarios.sub}</p>
          </div>
          <div
            className="absolute inset-x-0 top-[38%] bottom-[18%] cursor-ew-resize touch-none"
            onPointerDown={onPointer}
            onPointerMove={onPointer}
            onPointerUp={onPointer}
            onPointerCancel={onPointer}
          />
          <div className="pointer-events-none absolute inset-y-0 w-px bg-white/70" style={{ left: `${sl * 100}%` }}>
            <div className="absolute left-1/2 top-1/2 flex h-12 w-12 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border border-white/40 bg-night/80 font-mono text-xs backdrop-blur">
              ⟷
            </div>
          </div>
          <div className="pointer-events-none absolute bottom-10 left-6 md:left-16">
            <span className="rounded-full bg-pitch/15 px-4 py-2 font-mono text-sm text-pitch ring-1 ring-pitch/50">● {h.scenarios.genuine}</span>
          </div>
          <div className="pointer-events-none absolute bottom-10 right-6 md:right-16">
            <span className="rounded-full bg-risk/15 px-4 py-2 font-mono text-sm text-risk ring-1 ring-risk/50">● {h.scenarios.sim}</span>
          </div>
          <label className="sr-only" htmlFor="wipe">{h.scenarios.drag}</label>
          <input
            id="wipe"
            type="range"
            min={2}
            max={98}
            value={Math.round(sl * 100)}
            onChange={(e) => setSlider(Number(e.target.value) / 100)}
            className="sr-only"
          />
        </div>

        {/* 5 — the referee decides */}
        <div className="pointer-events-none absolute inset-0" style={{ opacity: refO, visibility: refO > 0 ? 'visible' : 'hidden' }}>
          <div className="mx-auto flex h-full max-w-site items-center px-5 md:px-8">
            <div className="max-w-md">
              <p className="eyebrow">{h.referee.eyebrow}</p>
              <h2 className="mt-4 font-display text-4xl font-bold leading-tight md:text-5xl">{t.common.coreLine}</h2>
              <p className="mt-4 text-sm text-mist">{h.referee.note}</p>
            </div>
          </div>
          <div
            className="glass absolute bottom-12 right-6 w-72 p-5 md:right-16"
            style={{ opacity: cardO, transform: `translateY(${(1 - cardO) * 20}px)` }}
          >
            <div className="flex items-center justify-between font-mono text-xs uppercase tracking-widest text-mist">
              <span>VAR · {h.referee.signalCard}</span>
              <span>{h.referee.angles}</span>
            </div>
            <p className="mt-3 font-display text-xl font-bold text-risk">{h.referee.signalValue}</p>
            <div className="mt-3 h-1.5 rounded-full bg-white/10">
              <div className="h-full rounded-full bg-risk" style={{ width: '87%' }} />
            </div>
            <p className="mt-2 font-mono text-xs text-mist">{h.referee.confidence} 0.87</p>
            {whistle > 0.5 && <p className="mt-3 font-mono text-sm text-card">♪ ♪ ♪</p>}
          </div>
        </div>
      </div>
    </section>
  );
}
