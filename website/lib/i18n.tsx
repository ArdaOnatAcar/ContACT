'use client';
import { createContext, useContext, useEffect, useState, type ReactNode } from 'react';
import { en, SETTINGS, type Dict } from '@/content/en';
import { tr } from '@/content/tr';

export type Locale = 'en' | 'tr';
const dicts: Record<Locale, Dict> = { en, tr };

type Ctx = { t: Dict; locale: Locale; setLocale: (l: Locale) => void };
const I18nCtx = createContext<Ctx>({ t: en, locale: 'en', setLocale: () => {} });

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, setLocaleState] = useState<Locale>('en');
  useEffect(() => {
    try {
      const saved = localStorage.getItem('contact-locale');
      if (saved === 'en' || saved === 'tr') setLocaleState(saved);
    } catch {}
  }, []);
  useEffect(() => {
    document.documentElement.lang = locale;
  }, [locale]);
  const setLocale = (l: Locale) => {
    setLocaleState(l);
    try {
      localStorage.setItem('contact-locale', l);
    } catch {}
  };
  return <I18nCtx.Provider value={{ t: dicts[locale], locale, setLocale }}>{children}</I18nCtx.Provider>;
}

export const useI18n = () => useContext(I18nCtx);

/** Replace {hours}, {days}, {matches}, {season} placeholders. */
export function fill(s: string, extra: Record<string, string | number> = {}) {
  const vars: Record<string, string | number> = {
    hours: SETTINGS.retentionHours,
    days: SETTINGS.installDays,
    matches: SETTINGS.pilotMatches,
    season: SETTINGS.pilotSeason,
    ...extra,
  };
  return s.replace(/\{(\w+)\}/g, (_, k) => String(vars[k] ?? `{${k}}`));
}
