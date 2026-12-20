'use client';
import { useI18n } from '@/lib/i18n';
import { SETTINGS } from '@/content/en';
import { PageHero } from '../ui/Bits';
import DemoForm from '../forms/DemoForm';

export default function ContactPage() {
  const { t } = useI18n();
  const c = t.contact;
  return (
    <>
      <PageHero eyebrow={c.eyebrow} title={c.title} sub={c.sub} />
      <section className="relative z-10 mx-auto max-w-site px-5 pb-24 md:px-8">
        <div className="panel bg-night2/80 p-6 md:p-10">
          <DemoForm prefill />
        </div>
        <p className="mt-6 text-sm text-mist">
          {c.direct}{' '}
          <a className="text-white underline decoration-white/30 underline-offset-4" href={`mailto:${SETTINGS.contactEmail}`}>
            {SETTINGS.contactEmail}
          </a>
        </p>
      </section>
    </>
  );
}
