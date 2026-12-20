'use client';
import { useState, type FormEvent } from 'react';
import { useI18n } from '@/lib/i18n';
import { asset } from '@/lib/asset';
import { submitForm } from '@/lib/submit';

/** Email-gated download of the technical brief. */
export default function BriefGate() {
  const { t } = useI18n();
  const f = t.forms;
  const [email, setEmail] = useState('');
  const [org, setOrg] = useState('');
  const [err, setErr] = useState('');
  const [state, setState] = useState<'idle' | 'sending' | 'done'>('idle');
  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return setErr(f.invalidEmail);
    setErr('');
    setState('sending');
    await submitForm('brief', { email, organisation: org }).catch(() => true);
    setState('done');
  };
  return (
    <div className="glass p-6 md:p-8">
      <p className="eyebrow">PDF</p>
      <h3 className="mt-2 font-display text-2xl font-bold">{f.briefTitle}</h3>
      <p className="mt-2 text-sm text-mist">{f.briefSub}</p>
      {state === 'done' ? (
        <div className="mt-6 flex flex-wrap items-center gap-4" role="status">
          <span className="text-pitch">✓ {f.briefReady}</span>
          <a className="btn-primary" href={asset('/briefs/contact-technical-brief.pdf')} download>
            {f.briefDownload}
          </a>
        </div>
      ) : (
        <form onSubmit={onSubmit} noValidate className="mt-6 grid gap-3 sm:grid-cols-[1fr_1fr_auto]">
          <div>
            <label className="sr-only" htmlFor="brief-email">{f.email}</label>
            <input id="brief-email" className="field" type="email" placeholder={f.email} value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={!!err} />
          </div>
          <div>
            <label className="sr-only" htmlFor="brief-org">{f.organisation}</label>
            <input id="brief-org" className="field" placeholder={f.organisation} value={org} onChange={(e) => setOrg(e.target.value)} />
          </div>
          <button className="btn-primary justify-center" disabled={state === 'sending'}>
            {state === 'sending' ? f.sending : f.briefSubmit}
          </button>
          {err && <p className="text-xs text-risk sm:col-span-3">{err}</p>}
        </form>
      )}
    </div>
  );
}
