'use client';
import { useEffect, useState, type FormEvent } from 'react';
import { useI18n } from '@/lib/i18n';
import { submitForm } from '@/lib/submit';
import Success from './Success';

type Kind = 'demo' | 'pilot';

export default function DemoForm({ kind = 'demo', prefill = false }: { kind?: Kind; prefill?: boolean }) {
  const { t } = useI18n();
  const f = t.forms;
  const [state, setState] = useState<'idle' | 'sending' | 'done' | 'error'>('idle');
  const [values, setValues] = useState<Record<string, string>>({ leagueLevel: f.leagueLevels[0] });
  const [errors, setErrors] = useState<Record<string, string>>({});

  useEffect(() => {
    if (!prefill) return;
    const q = new URLSearchParams(window.location.search);
    const next: Record<string, string> = {};
    if (q.get('stadiums')) next.stadiums = q.get('stadiums')!;
    if (q.get('matches')) next.matches = q.get('matches')!;
    if (q.get('plan')) next.message = `${q.get('plan')} — `;
    if (Object.keys(next).length) setValues((v) => ({ ...v, ...next }));
  }, [prefill]);

  const set = (k: string) => (e: { target: { value: string } }) => setValues((v) => ({ ...v, [k]: e.target.value }));

  const onSubmit = async (e: FormEvent) => {
    e.preventDefault();
    const err: Record<string, string> = {};
    for (const k of ['name', 'email', 'organisation']) if (!values[k]?.trim()) err[k] = f.required;
    if (values.email && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(values.email)) err.email = f.invalidEmail;
    setErrors(err);
    if (Object.keys(err).length) return;
    setState('sending');
    const ok = await submitForm(kind, values).catch(() => false);
    setState(ok ? 'done' : 'error');
  };

  if (state === 'done')
    return (
      <Success
        title={f.received}
        sub={f.receivedSub}
        resetLabel={f.another}
        onReset={() => {
          setValues({ leagueLevel: f.leagueLevels[0] });
          setState('idle');
        }}
      />
    );

  const input = (k: string, label: string, type = 'text', required = false) => (
    <div>
      <label className="label" htmlFor={`${kind}-${k}`}>
        {label}
        {required && <span className="text-pitch"> *</span>}
      </label>
      <input
        id={`${kind}-${k}`}
        className="field"
        type={type}
        value={values[k] ?? ''}
        onChange={set(k)}
        aria-invalid={!!errors[k]}
        aria-describedby={errors[k] ? `${kind}-${k}-err` : undefined}
        min={type === 'number' ? 0 : undefined}
      />
      {errors[k] && (
        <p id={`${kind}-${k}-err`} className="mt-1 text-xs text-risk">
          {errors[k]}
        </p>
      )}
    </div>
  );

  return (
    <form onSubmit={onSubmit} noValidate className="grid gap-4 sm:grid-cols-2">
      {input('name', f.name, 'text', true)}
      {input('email', f.email, 'email', true)}
      {input('organisation', f.organisation, 'text', true)}
      {input('role', f.role)}
      {input('country', f.country)}
      <div>
        <label className="label" htmlFor={`${kind}-level`}>{f.leagueLevel}</label>
        <select id={`${kind}-level`} className="field" value={values.leagueLevel} onChange={set('leagueLevel')}>
          {f.leagueLevels.map((l) => (
            <option key={l} className="bg-night">{l}</option>
          ))}
        </select>
      </div>
      {input('stadiums', f.stadiums, 'number')}
      {input('matches', f.matches, 'number')}
      <div className="sm:col-span-2">
        <label className="label" htmlFor={`${kind}-msg`}>{f.message}</label>
        <textarea id={`${kind}-msg`} className="field min-h-[110px]" placeholder={f.messagePh} value={values.message ?? ''} onChange={set('message')} />
      </div>
      <div className="flex flex-wrap items-center justify-between gap-4 sm:col-span-2">
        <p className="text-xs text-mist">{f.privacy}</p>
        <button className="btn-primary" disabled={state === 'sending'}>
          {state === 'sending' ? f.sending : kind === 'pilot' ? f.pilotSubmit : f.submit}
        </button>
      </div>
      {state === 'error' && <p className="text-sm text-risk sm:col-span-2">Something went wrong. Please try again.</p>}
    </form>
  );
}
