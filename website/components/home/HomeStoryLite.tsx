'use client';
import Link from 'next/link';
import { useState } from 'react';
import { useI18n } from '@/lib/i18n';
import { EXPR } from '@/lib/expressions';
import FaceSVG from '../ui/FaceSVG';
import { Gauge, Metric, Reveal } from '../ui/Bits';

/** Mobile / reduced-motion version of the home story: no WebGL, no pinning. */
export default function HomeStoryLite() {
  const { t } = useI18n();
  const h = t.home;
  const [sl, setSl] = useState(50);
  return (
    <div className="relative z-10">
      <section className="mx-auto max-w-site px-5 pb-16 pt-32">
        <FaceSVG expr={EXPR.friendly} mesh={0.8} skin="#D99A70" hair="#1F1611" className="mx-auto mb-8 h-48 w-48" />
        <p className="eyebrow">{h.hero.eyebrow}</p>
        <h1 className="mt-4 font-display text-5xl font-bold leading-[1.02] tracking-tight">{h.hero.h1}</h1>
        <p className="mt-5 text-lg text-mist">{h.hero.sub}</p>
        <div className="mt-8 flex flex-wrap gap-3">
          <Link href="/contact/" className="btn-primary">{t.common.requestDemo}</Link>
          <Link href="/how-it-works/" className="btn-ghost">{t.common.seeHow}</Link>
        </div>
      </section>

      <section className="mx-auto max-w-site px-5 py-14">
        <Reveal>
          <p className="eyebrow">{h.incident.eyebrow}</p>
          <h2 className="mt-3 font-display text-3xl font-bold">{h.incident.title}</h2>
          <p className="mt-3 text-mist">{h.incident.sub}</p>
          <svg viewBox="0 0 320 180" className="mt-6 w-full rounded-2xl border border-white/10 bg-[#0F3B2A]">
            <rect x="10" y="10" width="300" height="160" fill="none" stroke="rgba(255,255,255,.5)" />
            <rect x="10" y="45" width="70" height="90" fill="none" stroke="rgba(255,255,255,.5)" />
            <circle cx="160" cy="90" r="26" fill="none" stroke="rgba(255,255,255,.5)" />
            <line x1="160" y1="10" x2="160" y2="170" stroke="rgba(255,255,255,.5)" />
            <path d="M 150 92 C 120 92, 95 92, 72 94" stroke="#2F6BFF" strokeDasharray="4 4" fill="none" />
            <path d="M 52 52 C 60 70, 65 84, 70 92" stroke="#F4F6FA" strokeDasharray="4 4" fill="none" />
            <circle cx="72" cy="94" r="7" fill="#2F6BFF" />
            <circle cx="69" cy="88" r="7" fill="#F4F6FA" />
            <circle cx="70" cy="91" r="16" fill="none" stroke="#FFC93C" strokeWidth="2" />
          </svg>
          <div className="glass mt-4 flex items-center gap-3 px-4 py-3 font-mono text-sm">
            <span className="text-pitch">00:00.00</span>
            <div className="h-1.5 flex-1 rounded-full bg-pitch/80" />
            <span className="text-mist">00:04.00</span>
          </div>
        </Reveal>
      </section>

      <section className="mx-auto max-w-site px-5 py-14">
        <Reveal>
          <p className="eyebrow">{h.face.eyebrow}</p>
          <h2 className="mt-3 font-display text-3xl font-bold">{h.face.title}</h2>
          <p className="mt-3 text-mist">{h.face.sub}</p>
          <FaceSVG expr={EXPR.simulation} mesh={0.9} meshColor="#FF4D4D" className="mx-auto my-8 h-52 w-52" />
          <div className="glass p-5">
            <Metric label={h.face.delay} value="0.8 s" />
            <Metric label={h.face.consistency} value="23%" color="#FF4D4D" />
            <Metric label={h.face.gaze} value={h.face.yes} color="#FF4D4D" />
            <div className="mt-3 flex items-center gap-4">
              <Gauge value={0.87} size={130} />
              <p className="font-display text-lg font-bold text-risk">{h.face.high}</p>
            </div>
          </div>
        </Reveal>
      </section>

      <section className="mx-auto max-w-site px-5 py-14">
        <p className="eyebrow">{h.scenarios.eyebrow}</p>
        <h2 className="mt-3 font-display text-3xl font-bold">{h.scenarios.title}</h2>
        <p className="mt-3 text-mist">{h.scenarios.sub}</p>
        <div className="relative mx-auto mt-8 aspect-square max-w-sm">
          <FaceSVG expr={EXPR.simulation} mesh={0.9} meshColor="#FF4D4D" className="absolute inset-0 h-full w-full" />
          <div className="absolute inset-0" style={{ clipPath: `inset(0 ${100 - sl}% 0 0)` }}>
            <FaceSVG expr={EXPR.genuine} mesh={0.9} className="h-full w-full bg-night" />
          </div>
          <div className="absolute inset-y-0 w-px bg-white" style={{ left: `${sl}%` }} />
        </div>
        <label className="sr-only" htmlFor="wipe-lite">{h.scenarios.drag}</label>
        <input id="wipe-lite" type="range" min={0} max={100} value={sl} onChange={(e) => setSl(Number(e.target.value))} className="mt-4 w-full" />
        <div className="mt-3 flex justify-between font-mono text-xs">
          <span className="text-pitch">● {h.scenarios.genuine}</span>
          <span className="text-risk">● {h.scenarios.sim}</span>
        </div>
      </section>

      <section className="mx-auto max-w-site px-5 py-14">
        <Reveal>
          <p className="eyebrow">{h.referee.eyebrow}</p>
          <h2 className="mt-3 font-display text-3xl font-bold leading-tight">{t.common.coreLine}</h2>
          <div className="glass mt-6 p-5">
            <p className="font-mono text-xs uppercase tracking-widest text-mist">VAR · {h.referee.signalCard}</p>
            <p className="mt-2 font-display text-xl font-bold text-risk">{h.referee.signalValue}</p>
            <p className="mt-2 text-sm text-mist">{h.referee.note}</p>
          </div>
        </Reveal>
      </section>
    </div>
  );
}
