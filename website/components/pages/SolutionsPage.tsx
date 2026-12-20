'use client';
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useState } from 'react';
import { useI18n } from '@/lib/i18n';
import { useLite } from '@/lib/lite';
import { EXPR } from '@/lib/expressions';
import { ROLE_PERSON } from '@/lib/people';
import FaceImage from '../ui/FaceImage';
import { PageHero, Reveal } from '../ui/Bits';
import type { Outfit } from '../three/Character';

const SolutionsScene = dynamic(() => import('../three/SolutionsScene'), { ssr: false });
type Sport = 'football' | 'basketball' | 'handball';
const SPORTS: Sport[] = ['football', 'basketball', 'handball'];

function SportIcon({ s }: { s: Sport }) {
  if (s === 'football')
    return (
      <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={1.5}>
        <circle cx="12" cy="12" r="9" />
        <path d="M12 7 L16 10 L14.5 15 H9.5 L8 10 Z M12 7 V3.5 M16 10 L20 8.5 M14.5 15 L17 19 M9.5 15 L7 19 M8 10 L4 8.5" />
      </svg>
    );
  if (s === 'basketball')
    return (
      <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={1.5}>
        <circle cx="12" cy="12" r="9" />
        <path d="M3 12 H21 M12 3 V21 M5.6 5.6 C9 9 9 15 5.6 18.4 M18.4 5.6 C15 9 15 15 18.4 18.4" />
      </svg>
    );
  return (
    <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth={1.5}>
      <circle cx="12" cy="12" r="9" />
      <path d="M12 3 C8 7 8 17 12 21 M12 3 C16 7 16 17 12 21 M3.5 9 H20.5 M3.5 15 H20.5" />
    </svg>
  );
}

export default function SolutionsPage() {
  const { t } = useI18n();
  const s = t.solutions;
  const lite = useLite();
  const [tab, setTab] = useState(0);
  const [sport, setSport] = useState<Sport>('football');
  const cur = s.tabs[tab];
  return (
    <>
      <PageHero eyebrow={s.eyebrow} title={s.title} />
      <section className="relative z-10 mx-auto max-w-site px-5 pb-24 md:px-8">
        <div role="tablist" aria-label={s.eyebrow} className="inline-flex flex-wrap gap-1 rounded-full border border-white/10 bg-white/[0.03] p-1">
          {s.tabs.map((x, i) => (
            <button
              key={x.k}
              role="tab"
              aria-selected={i === tab}
              onClick={() => setTab(i)}
              className={`rounded-full px-5 py-2 text-sm font-semibold transition ${i === tab ? 'bg-pitch text-night' : 'text-mist hover:text-white'}`}
            >
              {x.k}
            </button>
          ))}
        </div>
        <div className="mt-8 grid gap-6 lg:grid-cols-[1.1fr_1fr]">
          <div className="panel relative min-h-[420px] overflow-hidden">
            {lite === false ? (
              <SolutionsScene outfit={cur.outfit as Outfit} sport={sport} className="absolute inset-0" />
            ) : (
              <FaceImage person={ROLE_PERSON[cur.outfit]} expr={EXPR.friendly} mesh={0.4} className="absolute inset-0 m-auto h-72" />
            )}
            <div className="absolute bottom-4 left-4 flex gap-2" role="group" aria-label={s.sportTitle}>
              {SPORTS.map((sp, i) => (
                <button
                  key={sp}
                  onClick={() => setSport(sp)}
                  aria-pressed={sport === sp}
                  title={s.sports[i]}
                  className={`flex h-11 w-11 items-center justify-center rounded-full border backdrop-blur transition ${
                    sport === sp ? 'border-pitch bg-pitch/20 text-pitch' : 'border-white/15 bg-night/60 text-white/70 hover:text-white'
                  }`}
                >
                  <SportIcon s={sp} />
                  <span className="sr-only">{s.sports[i]}</span>
                </button>
              ))}
            </div>
          </div>
          <div role="tabpanel" className="glass flex flex-col p-7 md:p-9" key={tab}>
            <p className="eyebrow">{cur.k}</p>
            <ul className="mt-5 space-y-4">
              {cur.benefits.map((b, i) => (
                <li key={b} className="reveal reveal-in flex gap-4 text-lg" style={{ transitionDelay: `${i * 60}ms` }}>
                  <span className="mt-1 flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-pitch/15 font-mono text-xs text-pitch">{i + 1}</span>
                  {b}
                </li>
              ))}
            </ul>
            <div className="mt-8 rounded-xl border border-white/10 p-5">
              <div className="font-mono text-5xl font-bold text-white">{cur.metric.value}</div>
              <div className="mt-1 text-sm uppercase tracking-widest text-mist">{cur.metric.label}</div>
            </div>
            <Link href="/contact/" className="btn-primary mt-8 self-start">{t.common.talkLeague}</Link>
          </div>
        </div>
      </section>
      <section className="section pt-0">
        <Reveal>
          <div className="glass flex flex-col gap-6 p-8 md:flex-row md:items-center md:justify-between">
            <div>
              <h2 className="font-display text-2xl font-bold">{s.sportTitle}</h2>
              <p className="mt-2 text-mist">{s.sportSub}</p>
            </div>
            <div className="flex gap-3">
              {SPORTS.map((sp, i) => (
                <button
                  key={sp}
                  onClick={() => {
                    setSport(sp);
                    window.scrollTo({ top: 0, behavior: 'smooth' });
                  }}
                  className={`flex items-center gap-2 rounded-full border px-4 py-2 text-sm transition ${sport === sp ? 'border-pitch text-pitch' : 'border-white/15 text-mist hover:text-white'}`}
                >
                  <SportIcon s={sp} /> {s.sports[i]}
                </button>
              ))}
            </div>
          </div>
        </Reveal>
      </section>
    </>
  );
}
