/** Contact logo: a face drawn with the landmark dot-mesh motif. */
export default function Logo({ className = '', withText = true }: { className?: string; withText?: boolean }) {
  const ring = Array.from({ length: 18 }, (_, i) => {
    const a = (i / 18) * Math.PI * 2;
    return [Math.cos(a) * 13, Math.sin(a) * 14.5];
  });
  return (
    <span className={`inline-flex items-center gap-2.5 ${className}`}>
      <svg viewBox="-18 -18 36 36" className="h-8 w-8" aria-hidden>
        <g fill="#2BD67B">
          {ring.map(([x, y], i) => (
            <circle key={i} cx={x} cy={y} r={1.25} opacity={0.55 + 0.45 * Math.abs(Math.sin(i))} />
          ))}
          <circle cx={-5} cy={-3} r={2} />
          <circle cx={5} cy={-3} r={2} />
          {[-6, -3, 0, 3, 6].map((x) => (
            <circle key={x} cx={x} cy={6 + Math.abs(x) * -0.25 + 1.5} r={1.2} fill="#FFC93C" />
          ))}
        </g>
        <g stroke="#2BD67B" strokeWidth={0.4} opacity={0.5}>
          <line x1={-5} y1={-3} x2={5} y2={-3} />
          <line x1={-5} y1={-3} x2={0} y2={7.5} />
          <line x1={5} y1={-3} x2={0} y2={7.5} />
        </g>
      </svg>
      {withText && <span className="font-display text-xl font-bold tracking-tight text-white">contact</span>}
    </span>
  );
}
