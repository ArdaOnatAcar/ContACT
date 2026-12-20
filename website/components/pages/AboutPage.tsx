'use client';
import dynamic from 'next/dynamic';
import { useI18n } from '@/lib/i18n';
import { useLite } from '@/lib/lite';
import { EXPR } from '@/lib/expressions';
import FaceSVG from '../ui/FaceSVG';
import { PageHero, Reveal } from '../ui/Bits';

const TeamHead = dynamic(() => import('../three/TeamHead'), { ssr: false });
const SKINS = ['#E7B08A', '#B9805A', '#F0C29E', '#E9B896'];
// Add real photos here when ready, e.g. '/team/member-1.jpg' (put the files in /public/team/).
const PHOTOS: string[] = [];

export default function AboutPage() {
  const { t } = useI18n();
  const a = t.about;
  const lite = useLite();
  return (
    <>
      <PageHero eyebrow={a.eyebrow} title={a.title} sub={a.sub} />
      <section className="relative z-10 mx-auto max-w-site px-5 pb-20 md:px-8">
        <div className="flex items-end justify-between">
          <h2 className="font-display text-2xl font-bold">{a.teamTitle}</h2>
          <p className="text-xs text-mist">{a.hoverHint}</p>
        </div>
        <div className="mt-6 grid grid-cols-2 gap-4 md:grid-cols-4">
          {a.team.map((m, i) => (
            <Reveal key={i} delay={i * 80}>
              <div className="panel group overflow-hidden" tabIndex={0}>
                <div className="relative aspect-square">
                  {lite === false ? (
                    <TeamHead index={i} className="absolute inset-0" />
                  ) : (
                    <FaceSVG expr={EXPR.friendly} skin={SKINS[i % 4]} className="absolute inset-0 m-auto h-[75%]" />
                  )}
                  <div
                    className="absolute inset-0 flex items-end justify-center bg-gradient-to-b from-night2 to-night bg-cover bg-center opacity-0 transition-opacity duration-500 group-hover:opacity-100 group-focus:opacity-100"
                    style={{ backgroundImage: PHOTOS[i] ? `url(${PHOTOS[i]})` : 'linear-gradient(160deg, #1b2740, #0b1220)' }}
                  >
                    {!PHOTOS[i] && (
                      <>
                        <span className="absolute inset-0 flex items-center justify-center font-display text-5xl font-bold text-white/15">
                          {m.name.split(' ').map((w) => w[0]).join('').slice(0, 2)}
                        </span>
                        <span className="mb-4 rounded-full bg-night/70 px-3 py-1 font-mono text-[11px] uppercase tracking-wider text-mist">{a.photo}</span>
                      </>
                    )}
                  </div>
                </div>
                <div className="border-t border-white/10 p-4">
                  <p className="font-display font-bold">{m.name}</p>
                  <p className="text-sm text-mist">{m.role}</p>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>
      <section className="section pt-0">
        <h2 className="font-display text-2xl font-bold">{a.advisorsTitle}</h2>
        <div className="mt-6 grid gap-4 md:grid-cols-3">
          {a.advisors.map((m, i) => (
            <Reveal key={i} delay={i * 80}>
              <div className="glass flex items-center gap-4 p-5">
                <div className="flex h-14 w-14 items-center justify-center rounded-full border border-pitch/40 bg-pitch/10 font-mono text-pitch">0{i + 1}</div>
                <div>
                  <p className="font-display font-bold">{m.name}</p>
                  <p className="text-sm text-mist">{m.role}</p>
                </div>
              </div>
            </Reveal>
          ))}
        </div>
      </section>
    </>
  );
}
