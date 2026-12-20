'use client';
import { useI18n, fill } from '@/lib/i18n';
import { asset } from '@/lib/asset';
import { PageHero, Reveal } from '../ui/Bits';

export default function TrustPage() {
  const { t } = useI18n();
  const tr = t.trust;
  return (
    <>
      <PageHero eyebrow={tr.eyebrow} title={tr.title} sub={tr.sub} />
      <section className="relative z-10 mx-auto max-w-site px-5 pb-20 md:px-8">
        <div className="glass overflow-x-auto p-8 md:p-12">
          <div className="relative min-w-[640px]">
            <div className="absolute left-[6%] right-[6%] top-[22px] h-0.5 bg-gradient-to-r from-pitch via-pitch to-risk/80" />
            <div className="absolute top-[18px] h-2.5 w-2.5 rounded-full bg-white shadow-[0_0_12px_#2BD67B]" style={{ animation: 'travel 5s linear infinite', marginLeft: '6%', width: 10 }} aria-hidden />
            <ol className="relative grid grid-cols-4">
              {tr.journey.map((s, i) => (
                <li key={s} className="flex flex-col items-center text-center">
                  <span className={`flex h-11 w-11 items-center justify-center rounded-full border-2 bg-night font-mono text-sm ${i === 3 ? 'border-risk/80 text-risk' : 'border-pitch text-pitch'}`}>
                    {i + 1}
                  </span>
                  <span className="mt-4 font-display text-lg font-bold">{fill(s)}</span>
                  <span className="mt-1 max-w-[12rem] text-sm text-mist">{tr.journeyNotes[i]}</span>
                </li>
              ))}
            </ol>
          </div>
        </div>
      </section>
      <section className="section pt-0">
        <h2 className="h2">{tr.principlesTitle}</h2>
        <div className="mt-8 grid gap-5 md:grid-cols-2">
          {tr.principles.map((p, i) => (
            <Reveal key={p.k} delay={i * 80}>
              <div className="h-full border-l-2 border-pitch/60 pl-6">
                <h3 className="font-display text-xl font-bold">{p.k}</h3>
                <p className="mt-2 text-mist">{p.body}</p>
              </div>
            </Reveal>
          ))}
        </div>
        <a href={asset('/briefs/contact-compliance-brief.pdf')} download className="btn-primary mt-12">
          ↓ {tr.download}
        </a>
      </section>
    </>
  );
}
