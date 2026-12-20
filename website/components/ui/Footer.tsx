'use client';
import Link from 'next/link';
import Logo from './Logo';
import { useI18n } from '@/lib/i18n';
import { SETTINGS } from '@/content/en';

export default function Footer() {
  const { t, locale, setLocale } = useI18n();
  const f = t.footer;
  return (
    <footer className="relative z-10 border-t border-white/10 bg-night/90">
      <div className="mx-auto grid max-w-site gap-10 px-5 py-14 md:grid-cols-[1.4fr_1fr_1fr] md:px-8">
        <div>
          <Logo />
          <p className="mt-4 max-w-xs text-sm text-mist">{t.common.coreLine}</p>
        </div>
        <ul className="space-y-3 text-sm">
          <li className="text-mist">
            {f.blog} <span className="ml-1 rounded bg-white/10 px-1.5 py-0.5 font-mono text-[10px] uppercase">{f.soon}</span>
          </li>
          <li>
            <Link className="text-white/85 hover:text-white" href="/trust/">{f.trust}</Link>
          </li>
          <li className="text-mist">
            {f.careers} <span className="ml-1 rounded bg-white/10 px-1.5 py-0.5 font-mono text-[10px] uppercase">{f.soon}</span>
          </li>
          <li>
            <a className="text-white/85 hover:text-white" href={SETTINGS.linkedin} target="_blank" rel="noreferrer">{f.linkedin} ↗</a>
          </li>
        </ul>
        <div className="space-y-3 text-sm">
          <Link className="block text-white/85 hover:text-white" href="/about/">{f.about}</Link>
          <Link className="block text-white/85 hover:text-white" href="/contact/">{f.contact}</Link>
          <div className="pt-2">
            <span className="mr-3 text-mist">{f.language}</span>
            <div className="inline-flex rounded-full border border-white/15 p-0.5 font-mono text-xs">
              {(['en', 'tr'] as const).map((l) => (
                <button
                  key={l}
                  onClick={() => setLocale(l)}
                  className={`rounded-full px-3 py-1 uppercase transition ${locale === l ? 'bg-pitch text-night' : 'text-mist hover:text-white'}`}
                  aria-pressed={locale === l}
                >
                  {l}
                </button>
              ))}
            </div>
          </div>
        </div>
      </div>
      <div className="border-t border-white/5 py-5 text-center font-mono text-xs text-mist">
        © {new Date().getFullYear()} ContACT. {f.rights}
      </div>
    </footer>
  );
}
