export const clamp = (v: number, a = 0, b = 1) => Math.min(b, Math.max(a, v));
export const lerp = (a: number, b: number, t: number) => a + (b - a) * t;
/** 0..1 progress of p inside [a, b]. */
export const seg = (p: number, a: number, b: number) => clamp((p - a) / (b - a));
export const ease = (t: number) => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2);
export const smooth = (t: number) => t * t * (3 - 2 * t);
/** Opacity for an overlay visible inside [a, b] with fade length f. */
export const windowFade = (p: number, a: number, b: number, f = 0.02) =>
  Math.min(seg(p, a - f, a), 1 - seg(p, b, b + f));
