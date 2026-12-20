import { EXPR, type Expr } from '@/lib/expressions';
import { asset } from '@/lib/asset';
import type { PersonId } from '@/lib/people';

/** Ready-made pictures of the 3D heads (public/faces), per person. */
const READY: Record<PersonId, string[]> = {
  deniz: ['neutral', 'friendly', 'focus', 'shock', 'delayed', 'simulation', 'genuine'],
  malik: ['neutral', 'friendly', 'delayed'],
  kenji: ['neutral', 'friendly', 'shock'],
  marco: ['neutral', 'friendly', 'frustration', 'whistle'],
  ada: ['neutral', 'friendly', 'refGlance', 'relief'],
};

/** The picture that comes closest to an expression. */
function nearest(person: PersonId, expr: Expr) {
  const keys = Object.keys(expr) as (keyof Expr)[];
  const far = (name: string) => keys.reduce((sum, k) => sum + (EXPR[name][k] - expr[k]) ** 2, 0);
  return READY[person].reduce((a, b) => (far(b) < far(a) ? b : a));
}

/** Lets the shirt fade out instead of ending in a hard edge. */
const FADE = 'linear-gradient(#000 80%, transparent 99%)';

/** Picture of a 3D head with tinted tracking dots — used on phones and with reduced motion. */
export default function FaceImage({
  person = 'deniz',
  expr = EXPR.neutral,
  mesh = 0,
  meshColor = '#2BD67B',
  className = '',
  title,
}: {
  person?: PersonId;
  expr?: Expr;
  mesh?: number; // 0..1 opacity of the tracking dots
  meshColor?: string;
  className?: string;
  title?: string;
}) {
  const file = `/faces/${person}-${nearest(person, expr)}`;
  const dots = `url(${asset(`${file}-dots.webp`)}) center / contain no-repeat`;
  // keeps the caller's positioning: only add `relative` when none is given
  const pos = /\b(absolute|relative)\b/.test(className) ? '' : 'relative';
  return (
    <div className={`${pos} aspect-square ${className}`}>
      {/* eslint-disable-next-line @next/next/no-img-element */}
      <img src={asset(`${file}.webp`)} width={512} height={512} alt={title ?? 'Character face'} className="h-full w-full object-contain" style={{ maskImage: FADE, WebkitMaskImage: FADE }} />
      {mesh > 0 && (
        <div aria-hidden className="absolute inset-0 transition-colors" style={{ opacity: mesh, backgroundColor: meshColor, mask: dots, WebkitMask: dots }} />
      )}
    </div>
  );
}
