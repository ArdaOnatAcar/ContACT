'use client';
import Link from 'next/link';
import HomeStory from '../home/HomeStory';
import DemoForm from '../forms/DemoForm';
import BriefGate from '../forms/BriefGate';
import { Reveal } from '../ui/Bits';
import { useI18n } from '@/lib/i18n';

const icons = [
  // federation: shield
  <path key="f" d="M16 3 L27 7 V15 C27 22 22 27 16 29 C10 27 5 22 5 15 V7 Z" />,
  // league: trophy
  <path key="l" d="M9 5 H23 V11 C23 16 20 19 16 19 C12 19 9 16 9 11 Z M16 19 V25 M10 27 H22 M9 8 H5 C5 12 7 14 9 14 M23 8 H27 C27 12 25 14 23 14" />,
  // club: shirt
  <path key="c" d="M11 4 L5 8 L8 13 L10 12 V28 H22 V12 L24 13 L27 8 L21 4 C20 6 18 7 16 7 C14 7 12 6 11 4 Z" />,
];

export default function HomePage() {
  const { t } = useI18n();
  const h = t.home;
  return (
    <>
      <HomeStory />

      <section className="relative z-10 border-y border-white/10 bg-night/60 backdrop-blur">
        <div className="mx-auto grid max-w-site grid-cols-1 divide-y divide-white/10 px-5 sm:grid-cols-3 sm:divide-x sm:divide-y-0 md:px-8">
          {h.stats.map((s) => (
            <div key={s.label} className="py-10 text-center">
              <div className="font-mono text-6xl font-bold tabular-nums text-white md:text-7xl">{s.value}</div>
              <div className="mt-2 text-sm uppercase tracking-widest text-mist">{s.label}</div>
            </div>
          ))}
        </div>
      </section>

      <section className="section">
        <Reveal>
          <p className="eyebrow">{h.builtFor.eyebrow}</p>
          <h2 className="h2 mt-3">{h.builtFor.title}</h2>
        </Reveal>
        <div className="mt-12 grid gap-5 md:grid-cols-3">
          {h.builtFor.cards.map((c, i) => (
            <Reveal key={c.title} delay={i * 100}>
              <div className="glass h-full p-7">
                <svg viewBox="0 0 32 32" className="h-10 w-10" fill="none" stroke="#2BD67B" strokeWidth={1.6} strokeLinejoin="round" strokeLinecap="round">
                  {icons[i]}
                </svg>
                <h3 className="mt-6 font-display text-2xl font-bold">{c.title}</h3>
                <p className="mt-3 text-mist">{c.body}</p>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="relative z-10 mx-auto max-w-site px-5 md:px-8">
        <div className="glass flex flex-col items-center gap-6 px-6 py-8 md:flex-row md:justify-between">
          <p className="font-mono text-xs uppercase tracking-widest text-mist">{h.partners.title}</p>
          <div className="flex flex-wrap justify-center gap-4">
            {[0, 1, 2, 3, 4].map((i) => (
              <div key={i} className="flex h-10 w-28 items-center justify-center rounded-lg border border-dashed border-white/15 text-white/20" aria-hidden>
                ◎
              </div>
            ))}
          </div>
          <p className="text-sm text-mist">{h.partners.soon}</p>
        </div>
      </section>

      <section className="section" id="demo">
        <div className="grid gap-10 lg:grid-cols-[1fr_1.3fr]">
          <Reveal>
            <p className="eyebrow">{h.demo.eyebrow}</p>
            <h2 className="h2 mt-3">{h.demo.title}</h2>
            <p className="mt-4 text-lg text-mist">{h.demo.sub}</p>
            <div className="mt-8">
              <BriefGate />
            </div>
          </Reveal>
          <Reveal delay={100}>
            <div className="panel bg-night2/80 p-6 md:p-8">
              <DemoForm />
            </div>
          </Reveal>
        </div>
        <p className="mt-10 text-center text-sm text-mist">
          <Link href="/trust/" className="underline decoration-white/30 underline-offset-4 hover:text-white">{t.footer.trust}</Link>
        </p>
      </section>
    </>
  );
}
