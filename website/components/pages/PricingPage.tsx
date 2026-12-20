'use client';
import Link from 'next/link';
import { useState } from 'react';
import { useI18n, fill } from '@/lib/i18n';
import { PageHero, Reveal } from '../ui/Bits';

/** No prices anywhere on the site: every plan is "Get a quote". */
export default function PricingPage() {
  const { t } = useI18n();
  const pr = t.pricing;
  const [stadiums, setStadiums] = useState(1);
  const [matches, setMatches] = useState(5);
  const rec = stadiums <= 1 && matches <= 10 ? 0 : stadiums <= 20 ? 1 : 2;
  const href = `/contact/?stadiums=${stadiums}&matches=${matches}&plan=${encodeURIComponent(pr.plans[rec].k)}`;
  return (
    <>
      <PageHero eyebrow={pr.eyebrow} title={pr.title} sub={pr.sub} />
      <section className="relative z-10 mx-auto max-w-site px-5 pb-20 md:px-8">
        <div className="grid gap-5 md:grid-cols-3">
          {pr.plans.map((p, i) => (
            <Reveal key={p.k} delay={i * 90}>
              <div className={`glass relative flex h-full flex-col p-7 transition ${rec === i ? 'border-pitch/70 shadow-[0_0_50px_-12px_rgba(43,214,123,0.5)]' : ''}`}>
                {rec === i && (
                  <span className="absolute -top-3 left-7 rounded-full bg-pitch px-3 py-1 font-mono text-[11px] font-bold uppercase tracking-wider text-night">
                    {pr.recommended}
                  </span>
                )}
                <h2 className="font-display text-2xl font-bold">{p.k}</h2>
                <p className="mt-2 text-mist">{p.body}</p>
                <ul className="mt-6 space-y-3 text-sm">
                  {p.items.map((it) => (
                    <li key={it} className="flex gap-2">
                      <span className="text-pitch">✓</span>
                      {fill(it)}
                    </li>
                  ))}
                </ul>
                <div className="mt-auto pt-8">
                  <p className="font-mono text-xs uppercase tracking-wider text-mist">{pr.quoteNote}</p>
                  <Link href={`/contact/?plan=${encodeURIComponent(p.k)}`} className={`${rec === i ? 'btn-primary' : 'btn-ghost'} mt-3 w-full justify-center`}>
                    {t.common.getQuote}
                  </Link>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="section pt-0">
        <div className="glass grid gap-8 p-7 md:grid-cols-[1fr_1.2fr] md:p-10">
          <div>
            <h2 className="font-display text-3xl font-bold">{pr.estimator.title}</h2>
            <p className="mt-3 text-mist">{pr.estimator.sub}</p>
          </div>
          <div className="space-y-7">
            <div>
              <div className="flex justify-between">
                <label htmlFor="est-stadiums" className="text-sm text-mist">{pr.estimator.stadiums}</label>
                <span className="font-mono text-xl text-white">{stadiums}</span>
              </div>
              <input id="est-stadiums" type="range" min={1} max={40} value={stadiums} onChange={(e) => setStadiums(Number(e.target.value))} className="mt-3 w-full" />
            </div>
            <div>
              <div className="flex justify-between">
                <label htmlFor="est-matches" className="text-sm text-mist">{pr.estimator.matches}</label>
                <span className="font-mono text-xl text-white">{matches}</span>
              </div>
              <input id="est-matches" type="range" min={1} max={400} value={matches} onChange={(e) => setMatches(Number(e.target.value))} className="mt-3 w-full" />
            </div>
            <div className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-pitch/40 bg-pitch/10 p-4">
              <div>
                <p className="font-mono text-xs uppercase tracking-widest text-pitch">{pr.recommended}</p>
                <p className="font-display text-xl font-bold">{pr.plans[rec].k}</p>
              </div>
              <Link href={href} className="btn-primary">{pr.estimator.cta}</Link>
            </div>
          </div>
        </div>
      </section>

      <section className="section pt-0">
        <h2 className="h2">{pr.compare.title}</h2>
        <div className="mt-8 overflow-x-auto rounded-2xl border border-white/10">
          <table className="w-full min-w-[640px] text-left text-sm">
            <thead>
              <tr className="border-b border-white/10 bg-white/[0.03]">
                <th className="p-4 font-normal text-mist" />
                {pr.plans.map((p, i) => (
                  <th key={p.k} className={`p-4 font-display text-base ${rec === i ? 'text-pitch' : ''}`}>{p.k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {pr.compare.rows.map((r, ri) => (
                <tr key={r} className="border-b border-white/5 last:border-0">
                  <th className="p-4 font-normal text-mist">{r}</th>
                  {pr.compare.values[ri].map((v, ci) => (
                    <td key={ci} className="p-4">{fill(v)}</td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
    </>
  );
}
