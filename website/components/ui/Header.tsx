'use client';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { useEffect, useState } from 'react';
import Logo from './Logo';
import { useI18n } from '@/lib/i18n';

export default function Header() {
  const { t } = useI18n();
  const path = usePathname();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);
  useEffect(() => {
    const f = () => setScrolled(window.scrollY > 12);
    f();
    window.addEventListener('scroll', f, { passive: true });
    return () => window.removeEventListener('scroll', f);
  }, []);
  useEffect(() => setOpen(false), [path]);
  const links = [
    ['/how-it-works/', t.nav.how],
    ['/technology/', t.nav.tech],
    ['/solutions/', t.nav.solutions],
    ['/pilot/', t.nav.pilot],
    ['/pricing/', t.nav.pricing],
  ];
  return (
    <header
      className={`fixed inset-x-0 top-0 z-50 transition-colors duration-300 ${
        scrolled || open ? 'border-b border-white/10 bg-night/75 backdrop-blur-xl' : 'bg-transparent'
      }`}
    >
      <div className="mx-auto flex h-16 max-w-site items-center justify-between px-5 md:px-8">
        <Link href="/" aria-label="ContACT home">
          <Logo />
        </Link>
        <nav className="hidden items-center gap-7 lg:flex" aria-label="Main">
          {links.map(([href, label]) => (
            <Link
              key={href}
              href={href}
              className={`text-sm transition-colors hover:text-white ${path === href ? 'text-white' : 'text-mist'}`}
            >
              {label}
            </Link>
          ))}
        </nav>
        <div className="flex items-center gap-3">
          <Link href="/contact/" className="btn-primary hidden sm:inline-flex">
            {t.nav.demo}
          </Link>
          <button
            className="rounded-lg border border-white/15 px-3 py-2 text-sm text-white lg:hidden"
            onClick={() => setOpen((o) => !o)}
            aria-expanded={open}
          >
            {open ? t.nav.close : t.nav.menu}
          </button>
        </div>
      </div>
      {open && (
        <nav className="border-t border-white/10 px-5 pb-6 pt-2 lg:hidden" aria-label="Mobile">
          {links.map(([href, label]) => (
            <Link key={href} href={href} className="block border-b border-white/5 py-3 text-lg text-white">
              {label}
            </Link>
          ))}
          <Link href="/contact/" className="btn-primary mt-5 w-full justify-center">
            {t.nav.demo}
          </Link>
        </nav>
      )}
    </header>
  );
}
