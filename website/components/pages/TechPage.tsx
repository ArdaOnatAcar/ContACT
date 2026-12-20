'use client';
import dynamic from 'next/dynamic';
import { Fragment, useRef, useState, type MutableRefObject } from 'react';
import { useI18n, fill } from '@/lib/i18n';
import { useLite } from '@/lib/lite';
import { useScrollProgress } from '@/lib/scroll';
import { LIBRARY } from '@/lib/library';
import { EXPR, mixExpr } from '@/lib/expressions';
import FaceSVG from '../ui/FaceSVG';
import { PageHero, Reveal } from '../ui/Bits';
import BriefGate from '../forms/BriefGate';

const ExplodedScene = dynamic(() => import('../three/TechScenes').then((m) => m.ExplodedScene), { ssr: false });
const ReactionCard = dynamic(() => import('../three/TechScenes').then((m) => m.ReactionCard), { ssr: false });

export default function TechPage() {
  const { t } = useI18n();
  const h = t.tech;
  const lite = useLite();
  return (
    <>
      <PageHero eyebrow={h.eyebrow} title={h.title} sub={h.sub} />
      <Exploded lite={lite} />

      <section className="section">
        <Reveal>
          <h2 className="h2 max-w-2xl">{h.tableTitle}</h2>
        </Reveal>
        <div className="mt-10 grid overflow-hidden rounded-2xl border border-white/10 md:grid-cols-2">
          <div className="bg-pitch/[0.06] p-7">
            <h3 className="font-mono text-sm uppercase tracking-widest text-pitch">{h.read}</h3>
            <ul className="mt-5 space-y-4">
              {h.readItems.map((x) => (
                <li key={x} className="flex gap-3 text-lg">
                  <span className="mt-1 text-pitch">●</span>
                  {x}
                </li>
              ))}
            </ul>
          </div>
          <div className="border-t border-white/10 bg-risk/[0.05] p-7 md:border-l md:border-t-0">
            <h3 className="font-mono text-sm uppercase tracking-widest text-risk">{h.never}</h3>
            <ul className="mt-5 space-y-4">
              {h.neverItems.map((x) => (
                <li key={x} className="flex gap-3 text-lg">
                  <span className="mt-0.5 text-risk">✕</span>
                  {fill(x)}
                </li>
              ))}
            </ul>
          </div>
        </div>
      </section>

      <Accuracy />
      <Library lite={lite} />

      <section className="section pt-0">
        <BriefGate />
      </section>
    </>
  );
}

function Exploded({ lite }: { lite: boolean | null }) {
  const { t } = useI18n();
  const parts = t.tech.parts;
  if (lite !== false)
    return (
      <section className="section pt-0">
        <ol className="relative space-y-4 border-l border-pitch/40 pl-6">
          {parts.map((x, i) => (
            <li key={x.k}>
              <span className="absolute -left-[7px] mt-1.5 h-3 w-3 rounded-full bg-pitch" />
              <p className="font-mono text-xs text-pitch">0{i + 1}</p>
              <h3 className="font-display text-xl font-bold">{x.k}</h3>
              <p className="text-mist">{x.body}</p>
            </li>
          ))}
        </ol>
      </section>
    );
  return <Exploded3D />;
}

function Exploded3D() {
  const { t } = useI18n();
  const parts = t.tech.parts;
  const ref = useRef<HTMLDivElement>(null);
  const { ref: progress, p } = useScrollProgress(ref);
  const active = p < 0.35 ? -1 : Math.min(3, Math.floor(((p - 0.35) / 0.65) * 4));
  return (
    <section ref={ref} className="relative z-10" style={{ height: '320vh' }}>
      <div className="sticky top-0 h-screen overflow-hidden">
        <ExplodedScene progress={progress} className="absolute inset-0" />
        <div className="relative mx-auto flex h-full max-w-site items-center justify-end px-5 md:px-8">
          <ol className="w-full max-w-sm space-y-3">
            {parts.map((x, i) => (
              <li
                key={x.k}
                className={`glass p-5 transition-all duration-500 ${i === active ? 'border-pitch/60 opacity-100' : 'opacity-45'}`}
                style={{ transform: `translateX(${i === active ? 0 : 12}px)` }}
              >
                <p className="font-mono text-xs uppercase tracking-widest text-pitch">0{i + 1}</p>
                <h3 className="mt-1 font-display text-lg font-bold">{x.k}</h3>
                <p className="mt-1 text-sm text-mist">{x.body}</p>
              </li>
            ))}
          </ol>
        </div>
      </div>
    </section>
  );
}

function Accuracy() {
  const { t } = useI18n();
  const a = t.tech.accuracy;
  return (
    <section className="section pt-0">
      <Reveal>
        <div className="glass relative overflow-hidden p-7 md:p-10">
          <div className="flex flex-wrap items-start justify-between gap-4">
            <div>
              <h2 className="font-display text-3xl font-bold">{a.title}</h2>
              <p className="mt-2 max-w-xl text-mist">{a.sub}</p>
            </div>
            <span className="rounded-full border border-card/50 bg-card/10 px-4 py-2 font-mono text-xs uppercase tracking-wider text-card">
              {fill(a.placeholder)}
            </span>
          </div>
          <div className="mt-8 grid gap-6 md:grid-cols-2">
            <div className="rounded-xl border border-white/10 p-5">
              <p className="font-mono text-xs uppercase tracking-widest text-mist">{a.matrix}</p>
              <div className="mt-4 grid grid-cols-[auto_1fr_1fr] gap-2 text-sm">
                <span />
                <span className="text-center font-mono text-xs text-mist">{a.predicted}: {a.genuine}</span>
                <span className="text-center font-mono text-xs text-mist">{a.predicted}: {a.sim}</span>
                {[a.genuine, a.sim].map((row, r) => (
                  <Fragment key={r}>
                    <span key={`l${r}`} className="self-center pr-2 font-mono text-xs text-mist">{a.actual}: {row}</span>
                    {[0, 1].map((c) => (
                      <div
                        key={`${r}${c}`}
                        className={`flex h-20 items-center justify-center rounded-lg font-mono text-2xl ${r === c ? 'bg-pitch/10 text-pitch/60' : 'bg-risk/10 text-risk/60'}`}
                      >
                        —
                      </div>
                    ))}
                  </Fragment>
                ))}
              </div>
            </div>
            <div className="rounded-xl border border-white/10 p-5">
              <p className="font-mono text-xs uppercase tracking-widest text-mist">{a.ci}</p>
              <svg viewBox="0 0 300 150" className="mt-4 w-full" aria-hidden>
                {[0, 1, 2, 3].map((i) => (
                  <g key={i} transform={`translate(${40 + i * 70} 0)`}>
                    <line x1={0} y1={30 + i * 6} x2={0} y2={110 - i * 4} stroke="rgba(255,255,255,0.25)" strokeWidth={2} />
                    <line x1={-8} y1={30 + i * 6} x2={8} y2={30 + i * 6} stroke="rgba(255,255,255,0.25)" strokeWidth={2} />
                    <line x1={-8} y1={110 - i * 4} x2={8} y2={110 - i * 4} stroke="rgba(255,255,255,0.25)" strokeWidth={2} />
                    <circle cy={70} r={6} fill="rgba(43,214,123,0.4)" />
                  </g>
                ))}
                <line x1={10} y1={135} x2={290} y2={135} stroke="rgba(255,255,255,0.15)" />
              </svg>
            </div>
          </div>
        </div>
      </Reveal>
    </section>
  );
}

function Library({ lite }: { lite: boolean | null }) {
  const { t } = useI18n();
  const l = t.tech.library;
  return (
    <section className="section">
      <Reveal>
        <h2 className="h2">{l.title}</h2>
        <p className="mt-3 text-mist">{l.sub}</p>
      </Reveal>
      <div className="mt-10 grid grid-cols-2 gap-4 md:grid-cols-3">
        {l.items.map((it, i) => (
          <LibraryCard key={i} index={i} title={it.k} regions={it.regions} lite={lite} />
        ))}
      </div>
    </section>
  );
}

function LibraryCard({ index, title, regions, lite }: { index: number; title: string; regions: string; lite: boolean | null }) {
  const hover = useRef(false) as MutableRefObject<boolean>;
  const [on, setOn] = useState(false);
  const item = LIBRARY[index];
  const set = (v: boolean) => {
    hover.current = v;
    setOn(v);
  };
  return (
    <div
      className={`panel group relative cursor-default overflow-hidden transition ${on ? 'border-card/50' : ''}`}
      onMouseEnter={() => set(true)}
      onMouseLeave={() => set(false)}
      onFocus={() => set(true)}
      onBlur={() => set(false)}
      onClick={() => set(!hover.current)}
      tabIndex={0}
    >
      <div className="relative aspect-square">
        {lite === false ? (
          <ReactionCard index={index} hover={hover} className="absolute inset-0" />
        ) : (
          <FaceSVG
            expr={on ? item.expr : mixExpr(EXPR.neutral, item.expr, 0)}
            skin={item.skin}
            hair={item.hair}
            mesh={on ? 0.9 : 0.3}
            highlight={on ? item.regions : []}
            className="absolute inset-0 m-auto h-[80%]"
          />
        )}
      </div>
      <div className="flex items-center justify-between border-t border-white/10 px-4 py-3">
        <span className="font-display font-bold">{title}</span>
        <span className={`font-mono text-[11px] uppercase tracking-wider transition ${on ? 'text-card' : 'text-mist'}`}>{regions}</span>
      </div>
    </div>
  );
}
