'use client';
import dynamic from 'next/dynamic';
import { useLite } from '@/lib/lite';
import { EXPR } from '@/lib/expressions';
import FaceImage from '../ui/FaceImage';

const WhistleScene = dynamic(() => import('../three/WhistleScene'), { ssr: false });

export default function Success({ title, sub, onReset, resetLabel }: { title: string; sub: string; onReset: () => void; resetLabel: string }) {
  const lite = useLite();
  return (
    <div className="grid items-center gap-6 md:grid-cols-[260px_1fr]" role="status" aria-live="polite">
      <div className="relative mx-auto h-72 w-60">
        {lite === false ? (
          <WhistleScene className="absolute inset-0" />
        ) : (
          <div className="relative flex h-full items-center justify-center">
            <FaceImage person="marco" expr={EXPR.whistle} className="h-56 w-56" />
            <div className="absolute right-4 top-6 h-20 w-14 rotate-12 rounded-md bg-pitch shadow-[0_0_30px_rgba(43,214,123,0.6)]" />
          </div>
        )}
      </div>
      <div>
        <div className="inline-flex items-center gap-3 rounded-xl bg-pitch px-4 py-3 text-night shadow-[0_0_40px_rgba(43,214,123,0.35)]">
          <span className="h-7 w-5 rounded-sm bg-night/20" aria-hidden />
          <span className="font-display text-xl font-bold">{title}</span>
        </div>
        <p className="mt-4 text-mist">{sub}</p>
        <button onClick={onReset} className="btn-ghost mt-6">{resetLabel}</button>
      </div>
    </div>
  );
}
