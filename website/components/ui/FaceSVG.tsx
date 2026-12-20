'use client';
import { useMemo } from 'react';
import { EXPR, type Expr } from '@/lib/expressions';

type Props = {
  expr?: Expr;
  skin?: string;
  hair?: string;
  mesh?: number; // 0..1 landmark mesh opacity
  meshColor?: string;
  highlight?: ('brows' | 'eyes' | 'mouth' | 'cheeks' | 'jaw' | 'head')[];
  className?: string;
  title?: string;
};

/** Lightweight 2D version of the 3D toy head — used on mobile / reduced motion. */
export default function FaceSVG({
  expr = EXPR.neutral,
  skin = '#E7B08A',
  hair = '#2B1D16',
  mesh = 0,
  meshColor = '#2BD67B',
  highlight = [],
  className,
  title,
}: Props) {
  const e = expr;
  const sx = e.turn * 40;
  const eo = Math.max(0.07, e.eyeOpen);
  const dots = useMemo(() => {
    const out: { x: number; y: number; r: string }[] = [];
    const N = 150;
    for (let i = 0; i < N; i++) {
      const rr = Math.sqrt(i / N) * 92;
      const a = i * 2.399963;
      const x = Math.cos(a) * rr;
      const y = Math.sin(a) * rr * 1.04;
      if (y < -70) continue;
      const region =
        Math.hypot(Math.abs(x) - 35, y + 16) < 28 ? 'eyes'
        : y > -62 && y < -33 && Math.abs(x) > 12 && Math.abs(x) < 62 ? 'brows'
        : Math.hypot(x, y - 42) < 30 ? 'mouth'
        : Math.abs(x) > 40 && y > -2 && y < 48 ? 'cheeks'
        : y > 55 ? 'jaw'
        : 'head';
      out.push({ x, y, r: region });
    }
    return out;
  }, []);
  const browY = -47 - e.browY * 9;
  const brow = (s: number) => {
    const inner = s * 20;
    const outer = s * 52;
    const dy = e.browIn * 10;
    return `M ${outer + sx} ${browY + dy * 0.2} L ${inner + sx} ${browY - dy}`;
  };
  const mw = e.mouthW;
  const my = 42;
  return (
    <svg viewBox="-125 -135 250 260" className={className} role="img" aria-label={title ?? 'Character face'}>
      <g transform={`rotate(${(-e.tilt * 180) / Math.PI})`}>
        <ellipse cx={-100} cy={4} rx={12} ry={22} fill={skin} />
        <ellipse cx={100} cy={4} rx={12} ry={22} fill={skin} />
        <ellipse cx={0} cy={0} rx={100} ry={106} fill={skin} />
        <path d="M -103 -8 C -112 -142, 112 -142, 103 -8 C 84 -58, -84 -58, -103 -8 Z" fill={hair} />
        {/* cheeks */}
        <circle cx={-55 + sx} cy={20} r={16 + e.cheek * 5} fill="#F08C8C" opacity={0.15 + e.cheek * 0.45} />
        <circle cx={55 + sx} cy={20} r={16 + e.cheek * 5} fill="#F08C8C" opacity={0.15 + e.cheek * 0.45} />
        {/* eyes */}
        {[-1, 1].map((s) => (
          <g key={s} transform={`translate(${s * 35 + sx} -16)`}>
            <ellipse rx={20} ry={19 * eo} fill={eo < 0.25 ? '#5a3b2e' : '#FBF7F2'} />
            {eo > 0.2 && <circle cx={e.gazeX * 8} cy={-e.gazeY * 6} r={Math.min(10, 19 * eo)} fill="#1A1410" />}
          </g>
        ))}
        <path d={brow(-1)} stroke={hair} strokeWidth={9} strokeLinecap="round" />
        <path d={brow(1)} stroke={hair} strokeWidth={9} strokeLinecap="round" />
        <ellipse cx={sx * 1.1} cy={8} rx={15} ry={13} fill="#000" opacity={0.07} />
        {/* mouth */}
        {e.mouthOpen > 0.05 && <ellipse cx={sx} cy={my} rx={22 * mw} ry={1.5 + 21 * e.mouthOpen} fill="#4B1518" />}
        {e.mouthOpen > 0.25 && <rect x={-13 * mw + sx} y={my - (1.5 + 21 * e.mouthOpen) + 1} width={26 * mw} height={5} rx={2} fill="#fff" />}
        {e.mouthOpen < 0.45 && (
          <path
            d={`M ${-19 * mw + sx} ${my} Q ${sx} ${my + e.smile * 28} ${19 * mw + sx} ${my}`}
            stroke="#8E3B36"
            strokeWidth={5}
            fill="none"
            strokeLinecap="round"
          />
        )}
        {mesh > 0 && (
          <g opacity={mesh}>
            {dots.map((d, i) => {
              const hl = highlight.length === 0 ? true : highlight.includes(d.r as never);
              return (
                <circle
                  key={i}
                  cx={d.x + sx * 0.6}
                  cy={d.y}
                  r={2.2}
                  fill={highlight.length && hl ? '#FFC93C' : meshColor}
                  opacity={hl ? 0.95 : 0.3}
                />
              );
            })}
          </g>
        )}
      </g>
    </svg>
  );
}
