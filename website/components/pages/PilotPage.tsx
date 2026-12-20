'use client';
import { useEffect, useRef, useState } from 'react';
import { useI18n, fill } from '@/lib/i18n';
import { PageHero, Reveal } from '../ui/Bits';
import DemoForm from '../forms/DemoForm';

export default function PilotPage() {
  const { t } = useI18n();
  const p = t.pilot;
  return (
    <>
      <PageHero eyebrow={p.eyebrow} title={p.title} sub={p.sub}>
        <a href="#apply" className="btn-primary mt-8">{t.common.applyPilot}</a>
      </PageHero>

      <section className="relative z-10 mx-auto max-w-site px-5 pb-20 md:px-8">
        <ol className="relative grid gap-5 md:grid-cols-3">
          <div className="absolute left-0 right-0 top-[34px] hidden h-px bg-gradient-to-r from-pitch via-card to-pitch opacity-40 md:block" />
          {p.steps.map((s, i) => (
            <Reveal key={s.k} delay={i * 120}>
              <li className="relative">
                <div className="relative z-10 flex h-[68px] w-[68px] items-center justify-center rounded-full border border-pitch/60 bg-night font-mono text-xl text-pitch">
                  0{i + 1}
                </div>
                <h3 className="mt-5 font-display text-2xl font-bold">{fill(s.k)}</h3>
                <p className="mt-2 text-mist">{s.body}</p>
              </li>
            </Reveal>
          ))}
        </ol>
      </section>

      <ShadowMode />

      <section className="section pt-0">
        <Reveal>
          <h2 className="h2">{p.cases.title}</h2>
          <p className="mt-3 text-mist">{fill(p.cases.soon)}</p>
        </Reveal>
        <div className="mt-8 grid gap-5 md:grid-cols-3">
          {[0, 1, 2].map((i) => (
            <div key={i} className="glass p-6 opacity-60">
              <div className="flex h-12 w-12 items-center justify-center rounded-xl border border-dashed border-white/20 text-white/30">◎</div>
              <div className="mt-6 grid grid-cols-2 gap-4">
                <div>
                  <div className="font-mono text-3xl text-white/40">—</div>
                  <div className="text-xs uppercase tracking-wider text-mist">{p.cases.matches}</div>
                </div>
                <div>
                  <div className="font-mono text-3xl text-white/40">—</div>
                  <div className="text-xs uppercase tracking-wider text-mist">{p.cases.flagged}</div>
                </div>
              </div>
              <div className="mt-6 h-3 w-4/5 rounded bg-white/10" />
              <div className="mt-2 h-3 w-3/5 rounded bg-white/10" />
            </div>
          ))}
        </div>
      </section>

      <section className="section pt-0" id="apply">
        <div className="panel bg-night2/80 p-6 md:p-10">
          <h2 className="font-display text-3xl font-bold">{t.forms.pilotTitle}</h2>
          <div className="mt-8">
            <DemoForm kind="pilot" />
          </div>
        </div>
      </section>
    </>
  );
}

/** Animated explainer: signals stay hidden during the match, then get compared. */
function ShadowMode() {
  const { t } = useI18n();
  const s = t.pilot.shadow;
  const ref = useRef<HTMLDivElement>(null);
  const [phase, setPhase] = useState(0); // 0..1 match, then reveal
  const [run, setRun] = useState(false);
  useEffect(() => {
    const io = new IntersectionObserver(([e]) => e.isIntersecting && setRun(true), { threshold: 0.4 });
    if (ref.current) io.observe(ref.current);
    return () => io.disconnect();
  }, []);
  useEffect(() => {
    if (!run) return;
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return setPhase(1.4);
    let raf = 0;
    const t0 = performance.now();
    const f = (now: number) => {
      const v = (now - t0) / 6000;
      setPhase(Math.min(1.4, v));
      if (v < 1.4) raf = requestAnimationFrame(f);
    };
    raf = requestAnimationFrame(f);
    return () => cancelAnimationFrame(raf);
  }, [run]);
  const minutes = [12, 34, 58, 77, 88];
  const reveal = phase >= 1.05;
  const agrees = [true, true, false, true, false];
  return (
    <section className="section pt-0" ref={ref}>
      <Reveal>
        <h2 className="h2">{s.title}</h2>
        <p className="mt-3 max-w-2xl text-mist">{s.sub}</p>
      </Reveal>
      <div className="glass mt-10 overflow-x-auto p-6 md:p-8">
        <div className="min-w-[640px]">
          <div className="flex justify-between font-mono text-xs text-mist">
            <span>0′</span>
            <span>45′</span>
            <span>90′</span>
          </div>
          <div className="relative mt-2 h-1.5 rounded-full bg-white/10">
            <div className="absolute inset-y-0 left-0 rounded-full bg-pitch" style={{ width: `${Math.min(1, phase) * 100}%` }} />
          </div>
          {[s.ref, s.contact].map((lane, li) => (
            <div key={lane} className="mt-6">
              <p className="font-mono text-xs uppercase tracking-widest text-mist">{lane}</p>
              <div className="relative mt-3 h-14 rounded-xl border border-white/10 bg-white/[0.02]">
                {minutes.map((m, i) => {
                  const shown = phase * 90 >= m;
                  const hidden = li === 1 && !reveal;
                  const call = li === 0 ? s.refCalls[i] : s.sigCalls[i];
                  const color = li === 0 ? '#FFFFFF' : s.sigCalls[i].match(/High|Yüksek/) ? '#FF4D4D' : s.sigCalls[i].match(/Uncertain|Belirsiz/) ? '#FFC93C' : '#2BD67B';
                  return (
                    <div
                      key={m}
                      className="absolute top-1/2 -translate-x-1/2 -translate-y-1/2 transition-all duration-500"
                      style={{ left: `${(m / 90) * 100}%`, opacity: shown ? 1 : 0 }}
                    >
                      <div
                        className={`whitespace-nowrap rounded-md px-2 py-1 font-mono text-[11px] ${hidden ? 'bg-white/10 text-transparent' : ''}`}
                        style={hidden ? { textShadow: '0 0 8px rgba(255,255,255,0.6)' } : { background: `${color}22`, color }}
                      >
                        {hidden ? '■■■■■' : call}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          ))}
          <div className={`mt-8 transition-opacity duration-700 ${reveal ? 'opacity-100' : 'opacity-0'}`}>
            <p className="font-mono text-xs uppercase tracking-widest text-pitch">{s.after}</p>
            <div className="mt-3 grid grid-cols-5 gap-2">
              {s.incidents.map((inc, i) => (
                <div key={inc} className="rounded-lg border border-white/10 p-3">
                  <p className="text-xs text-mist">{inc}</p>
                  <p className={`mt-1 font-mono text-sm ${agrees[i] ? 'text-pitch' : 'text-card'}`}>{agrees[i] ? `✓ ${s.agree}` : `⚑ ${s.review}`}</p>
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </section>
  );
}
