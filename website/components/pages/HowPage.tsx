'use client';
import dynamic from 'next/dynamic';
import Link from 'next/link';
import { useEffect, useRef, useState } from 'react';
import { useI18n, fill } from '@/lib/i18n';
import { useLite } from '@/lib/lite';
import { useScrollProgress } from '@/lib/scroll';
import { CAMERAS, type CamId } from '@/lib/cameras';
import { INCIDENT_KEYS, incidentScore, riskColor, sampleExpr } from '@/lib/expressions';
import CameraMap from '../how/CameraMap';
import FaceImage from '../ui/FaceImage';
import { Gauge, PageHero, Reveal, Sparkline } from '../ui/Bits';
import BriefGate from '../forms/BriefGate';

const CameraFrame = dynamic(() => import('../three/HowScenes').then((m) => m.CameraFrame), { ssr: false });
const StepsScene = dynamic(() => import('../three/HowScenes').then((m) => m.StepsScene), { ssr: false });
const IncidentHead = dynamic(() => import('../three/HowScenes').then((m) => m.IncidentHead), { ssr: false });

export default function HowPage() {
  const { t } = useI18n();
  const h = t.how;
  const lite = useLite();
  const [cam, setCam] = useState<CamId>('3');
  const def = CAMERAS.find((c) => c.id === cam)!;

  return (
    <>
      <PageHero eyebrow={h.eyebrow} title={h.title} sub={h.sub} />

      {/* camera layout */}
      <section className="relative z-10 mx-auto max-w-site px-5 pb-20 md:px-8">
        <div className="grid gap-6 lg:grid-cols-[1.5fr_1fr]">
          <div className="glass p-4 md:p-6">
            <div className="mb-3 flex items-center justify-between">
              <h2 className="font-display text-xl font-bold">{h.mapTitle}</h2>
              <p className="text-xs text-mist">{h.mapHint}</p>
            </div>
            <CameraMap selected={cam} onSelect={setCam} labels={h.cameras} />
          </div>
          <div className="panel flex flex-col overflow-hidden">
            <div className="relative aspect-video w-full bg-black/30">
              {lite === false ? (
                <CameraFrame selected={cam} className="absolute inset-0" />
              ) : (
                <div className="flex h-full items-center justify-center font-mono text-sm text-mist">CAM {cam}</div>
              )}
              <div className="pointer-events-none absolute left-3 top-3 flex items-center gap-2 rounded bg-night/70 px-2 py-1 font-mono text-[11px] uppercase tracking-wider">
                <span className="h-2 w-2 animate-pulse rounded-full bg-risk" /> CAM {cam} · 4K · 50 fps
              </div>
              <div className="pointer-events-none absolute bottom-3 right-3 rounded bg-night/70 px-2 py-1 font-mono text-[11px] text-mist">
                {h.frame}
              </div>
            </div>
            <div className="p-5">
              <p className="font-mono text-xs uppercase tracking-widest text-pitch">Camera {cam}</p>
              <p className="mt-1 font-display text-lg font-bold">{h.cameras[cam]}</p>
              <p className="mt-2 font-mono text-xs text-mist">
                FOV {def.fov * 2}° · {def.height} m{def.tilt > 0 && ` · ↑ ${def.tilt}°`}
              </p>
              <div className="mt-4 flex flex-wrap gap-2">
                {CAMERAS.map((c) => (
                  <button
                    key={c.id}
                    onClick={() => setCam(c.id)}
                    className={`h-8 w-8 rounded-full font-mono text-xs font-bold transition ${c.id === cam ? 'bg-pitch text-night' : 'bg-white/10 text-white hover:bg-white/20'}`}
                    aria-label={h.cameras[c.id]}
                  >
                    {c.id}
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <Steps lite={lite} />
      <IncidentPlayer lite={lite} />

      <section className="section">
        <div className="grid gap-6 lg:grid-cols-2">
          <Reveal>
            <div className="glass h-full p-8">
              <p className="eyebrow">{h.install.title}</p>
              <p className="mt-4 font-display text-3xl font-bold leading-snug">
                {fill(h.install.body)
                  .split(/(\d+ (?:day|günde)|No permanent cabling\.|Kalıcı kablolama gerekmez\.)/)
                  .map((part, i) =>
                    i % 2 ? (
                      <span key={i} className="font-mono text-pitch">{part}</span>
                    ) : (
                      <span key={i}>{part}</span>
                    ),
                  )}
              </p>
              <Link href="/pilot/" className="btn-ghost mt-8">{t.common.applyPilot}</Link>
            </div>
          </Reveal>
          <Reveal delay={100}>
            <BriefGate />
          </Reveal>
        </div>
      </section>
    </>
  );
}

function Steps({ lite }: { lite: boolean | null }) {
  const { t } = useI18n();
  const steps = t.how.steps;
  if (lite !== false)
    return (
      <section className="section">
        <div className="grid gap-5 md:grid-cols-2">
          {steps.map((s, i) => (
            <Reveal key={s.k} delay={i * 80}>
              <div className="glass h-full p-6">
                <p className="font-mono text-xs text-pitch">0{i + 1} — {s.k}</p>
                <h3 className="mt-2 font-display text-xl font-bold">{s.title}</h3>
                <p className="mt-2 text-mist">{s.body}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>
    );
  return <Steps3D />;
}

function Steps3D() {
  const { t } = useI18n();
  const steps = t.how.steps;
  const ref = useRef<HTMLDivElement>(null);
  const { ref: progress, p } = useScrollProgress(ref);
  const active = Math.min(3, Math.floor(p * 4));
  return (
    <section ref={ref} className="relative z-10" style={{ height: '420vh' }}>
      <div className="sticky top-0 flex h-screen items-center overflow-hidden">
        <StepsScene progress={progress} className="absolute inset-0" />
        <div className="pointer-events-none absolute inset-0 bg-gradient-to-r from-night via-night/50 to-transparent" />
        <div className="relative mx-auto w-full max-w-site px-5 md:px-8">
          <ol className="max-w-md space-y-3">
            {steps.map((s, i) => (
              <li
                key={s.k}
                className={`rounded-2xl border p-5 transition-all duration-500 ${
                  i === active ? 'border-pitch/50 bg-night/70 backdrop-blur' : 'border-transparent opacity-40'
                }`}
              >
                <p className="font-mono text-xs uppercase tracking-widest text-pitch">
                  0{i + 1} — {s.k}
                </p>
                <h3 className="mt-1 font-display text-xl font-bold">{s.title}</h3>
                <div className={`grid transition-all duration-500 ${i === active ? 'mt-2 grid-rows-[1fr]' : 'grid-rows-[0fr]'}`}>
                  <p className="overflow-hidden text-mist">{s.body}</p>
                </div>
              </li>
            ))}
          </ol>
          <div className="mt-6 flex max-w-md gap-1.5">
            {steps.map((_, i) => (
              <div key={i} className="h-1 flex-1 overflow-hidden rounded-full bg-white/10">
                <div className="h-full bg-pitch" style={{ width: `${Math.min(1, Math.max(0, p * 4 - i)) * 100}%` }} />
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}

function IncidentPlayer({ lite }: { lite: boolean | null }) {
  const { t } = useI18n();
  const h = t.how.player;
  const [time, setTime] = useState(0);
  const [playing, setPlaying] = useState(false);
  const tRef = useRef(0);
  tRef.current = time;
  useEffect(() => {
    if (!playing) return;
    let raf = 0;
    let last = performance.now();
    const tick = (now: number) => {
      setTime((v) => {
        const n = v + (now - last) / 1000;
        if (n >= 4) {
          setPlaying(false);
          return 4;
        }
        return n;
      });
      last = now;
      raf = requestAnimationFrame(tick);
    };
    raf = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(raf);
  }, [playing]);
  const score = incidentScore(time);
  const spark = Array.from({ length: Math.max(2, Math.round((time / 4) * 40)) }, (_, i) => incidentScore((i / 40) * 4));
  return (
    <section className="section">
      <Reveal>
        <p className="eyebrow">{h.eyebrow}</p>
        <h2 className="h2 mt-3">{h.title}</h2>
        <p className="mt-3 max-w-xl text-mist">{h.sub}</p>
      </Reveal>
      <div className="mt-10 grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <div className="panel relative aspect-[4/3] overflow-hidden lg:aspect-auto lg:min-h-[420px]">
          {lite === false ? (
            <IncidentHead time={tRef} className="absolute inset-0" />
          ) : (
            <FaceImage expr={sampleExpr(INCIDENT_KEYS, time)} mesh={0.9} meshColor={riskColor(score)} className="absolute inset-0 m-auto h-[90%]" />
          )}
          <div className="pointer-events-none absolute left-4 top-4 font-mono text-xs text-mist">CAM 1 + 3 + R · face track</div>
        </div>
        <div className="glass flex flex-col justify-between p-6">
          <div>
            <p className="font-mono text-xs uppercase tracking-widest text-mist">{h.score}</p>
            <div className="mt-2 flex items-end justify-between">
              <span className="font-mono text-6xl font-bold tabular-nums" style={{ color: riskColor(score) }}>
                {Math.round(score * 100)}
              </span>
              <Gauge value={score} size={140} />
            </div>
            <div className="mt-4">
              <Sparkline data={spark} color={riskColor(score)} w={300} h={60} />
            </div>
          </div>
          <div className="mt-6">
            <div className="flex items-center gap-3">
              <button onClick={() => { if (time >= 4) setTime(0); setPlaying((v) => !v); }} className="btn-primary px-4" aria-label={playing ? 'Pause' : 'Play'}>
                {playing ? '❚❚' : '▶'}
              </button>
              <span className="font-mono text-sm tabular-nums text-pitch">00:{time.toFixed(2).padStart(5, '0')}</span>
              <span className="ml-auto font-mono text-sm text-mist">00:04.00</span>
            </div>
            <label htmlFor="scrub" className="sr-only">Timeline</label>
            <input
              id="scrub"
              type="range"
              min={0}
              max={4}
              step={0.01}
              value={time}
              onChange={(e) => {
                setPlaying(false);
                setTime(Number(e.target.value));
              }}
              className="mt-4 w-full"
            />
          </div>
        </div>
      </div>
    </section>
  );
}
