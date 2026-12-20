'use client';
import { CAMERAS, conePoints, type CamId } from '@/lib/cameras';

/**
 * Top-down pitch with the 7 cameras. Clicking a camera highlights it and shows
 * its coverage cone. Cameras 3 and 4 are on the touchlines at the halfway line.
 */
export default function CameraMap({
  selected,
  onSelect,
  labels,
}: {
  selected: CamId;
  onSelect: (id: CamId) => void;
  labels: Record<string, string>;
}) {
  const sel = CAMERAS.find((c) => c.id === selected)!;
  const line = 'rgba(43,214,123,0.55)';
  return (
    <svg viewBox="-90 -100 1230 880" className="w-full" role="group" aria-label="Camera layout">
      <defs>
        <clipPath id="pitch-clip">
          <rect x={0} y={0} width={1050} height={680} rx={14} />
        </clipPath>
        <radialGradient id="cone-grad" cx="0" cy="0" r="1">
          <stop offset="0" stopColor="#2BD67B" stopOpacity="0.45" />
          <stop offset="1" stopColor="#2BD67B" stopOpacity="0.08" />
        </radialGradient>
      </defs>
      {/* pitch */}
      <rect x={0} y={0} width={1050} height={680} rx={14} fill="#0F1A2C" stroke={line} strokeWidth={4} />
      <g stroke={line} strokeWidth={3} fill="none">
        <line x1={525} y1={0} x2={525} y2={680} />
        <circle cx={525} cy={340} r={91.5} />
        <rect x={0} y={138.4} width={165} height={403.2} />
        <rect x={885} y={138.4} width={165} height={403.2} />
        <rect x={0} y={248.4} width={55} height={183.2} />
        <rect x={995} y={248.4} width={55} height={183.2} />
        <path d="M 165 267 A 91.5 91.5 0 0 1 165 413" />
        <path d="M 885 267 A 91.5 91.5 0 0 0 885 413" />
      </g>
      {/* example incident in the left box */}
      <g aria-hidden>
        <circle cx={113} cy={362} r={22} fill="none" stroke="#FFC93C" strokeWidth={3} strokeDasharray="6 6" />
        <circle cx={108} cy={368} r={8} fill="#2F6BFF" />
        <circle cx={118} cy={356} r={8} fill="#F4F6FA" />
      </g>
      {/* coverage cone */}
      <g clipPath="url(#pitch-clip)">
        <polygon key={sel.id} points={conePoints(sel)} fill="#2BD67B" fillOpacity={0.22} stroke="#2BD67B" strokeOpacity={0.7} strokeWidth={2} className="cone-in" />
      </g>
      <polygon points={conePoints(sel)} fill="none" stroke="#2BD67B" strokeOpacity={0.35} strokeWidth={1.5} strokeDasharray="5 7" />
      {/* cameras */}
      {CAMERAS.map((c) => {
        const active = c.id === selected;
        const isRef = c.id === 'R';
        return (
          <g
            key={c.id}
            transform={`translate(${c.x} ${c.y})`}
            className="cursor-pointer outline-none"
            role="button"
            tabIndex={0}
            aria-pressed={active}
            aria-label={labels[c.id]}
            onClick={() => onSelect(c.id)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' || e.key === ' ') {
                e.preventDefault();
                onSelect(c.id);
              }
            }}
          >
            {active && <circle r={44} fill={isRef ? '#38BDF8' : '#2BD67B'} opacity={0.18} />}
            <circle r={active ? 30 : 24} fill={active ? (isRef ? '#38BDF8' : '#2BD67B') : isRef ? '#38BDF8' : '#FFC93C'} stroke="#0B1220" strokeWidth={4} />
            <text textAnchor="middle" dy="0.35em" fontSize={active ? 26 : 22} fontWeight={700} fill="#0B1220" fontFamily="JetBrains Mono Variable, monospace">
              {c.id}
            </text>
          </g>
        );
      })}
      <style>{`.cone-in{animation:cone .5s ease-out} @keyframes cone{from{opacity:0}to{opacity:1}} g[role=button]:focus-visible circle{stroke:#fff}`}</style>
    </svg>
  );
}
