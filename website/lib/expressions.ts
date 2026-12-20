// Facial expression parameters shared by the 3D heads and their pictures (components/ui/FaceImage).

export type Expr = {
  browIn: number; // -1 angry (inner down) .. 1 pain/sad (inner up)
  browY: number; // -1 low .. 1 raised
  eyeOpen: number; // 0 shut .. 1 normal .. 1.3 wide
  gazeX: number; // -1 left .. 1 right (from the character's point of view: + = screen right)
  gazeY: number; // -1 down .. 1 up
  mouthOpen: number; // 0 .. 1
  mouthW: number; // 0.6 narrow .. 1.4 wide
  smile: number; // -1 frown .. 1 smile
  cheek: number; // 0 .. 1 (puffed / flushed)
  tilt: number; // head roll (rad)
  turn: number; // head yaw (rad)
  nod: number; // head pitch (rad)
};

export const EXPR: Record<string, Expr> = {
  neutral: { browIn: 0, browY: 0, eyeOpen: 1, gazeX: 0, gazeY: 0, mouthOpen: 0, mouthW: 1, smile: 0.15, cheek: 0, tilt: 0, turn: 0, nod: 0 },
  friendly: { browIn: 0.1, browY: 0.2, eyeOpen: 0.95, gazeX: 0, gazeY: 0, mouthOpen: 0.12, mouthW: 1.15, smile: 0.85, cheek: 0.35, tilt: 0.05, turn: 0, nod: 0 },
  genuine: { browIn: 0.95, browY: -0.35, eyeOpen: 0.08, gazeX: 0, gazeY: -0.3, mouthOpen: 0.45, mouthW: 1.35, smile: -0.55, cheek: 0.5, tilt: 0.18, turn: -0.08, nod: 0.12 },
  simulation: { browIn: 0.55, browY: 0.75, eyeOpen: 1.2, gazeX: 0.95, gazeY: 0.15, mouthOpen: 0.95, mouthW: 0.85, smile: -0.15, cheek: 0.1, tilt: -0.1, turn: 0.28, nod: -0.05 },
  shock: { browIn: 0.2, browY: 0.9, eyeOpen: 1.3, gazeX: 0, gazeY: 0, mouthOpen: 0.75, mouthW: 0.7, smile: 0, cheek: 0, tilt: 0, turn: 0, nod: -0.08 },
  frustration: { browIn: -0.9, browY: -0.4, eyeOpen: 0.7, gazeX: -0.3, gazeY: -0.1, mouthOpen: 0.08, mouthW: 1.1, smile: -0.7, cheek: 0.4, tilt: -0.08, turn: -0.1, nod: 0.08 },
  relief: { browIn: 0.25, browY: 0.1, eyeOpen: 0.45, gazeX: 0, gazeY: 0.2, mouthOpen: 0.18, mouthW: 1.2, smile: 0.9, cheek: 0.6, tilt: 0.12, turn: 0, nod: -0.1 },
  refGlance: { browIn: 0.35, browY: 0.45, eyeOpen: 1.05, gazeX: 1, gazeY: 0.1, mouthOpen: 0.2, mouthW: 0.9, smile: -0.1, cheek: 0, tilt: 0, turn: 0.38, nod: 0 },
  delayed: { browIn: 0.6, browY: 0.2, eyeOpen: 0.85, gazeX: 0.5, gazeY: 0, mouthOpen: 0.35, mouthW: 1, smile: -0.25, cheek: 0.1, tilt: 0.05, turn: 0.12, nod: 0 },
  whistle: { browIn: -0.35, browY: 0.05, eyeOpen: 0.85, gazeX: 0, gazeY: 0, mouthOpen: 0.06, mouthW: 0.55, smile: 0, cheek: 1, tilt: 0, turn: 0, nod: 0 },
  focus: { browIn: -0.3, browY: -0.1, eyeOpen: 0.9, gazeX: 0, gazeY: -0.5, mouthOpen: 0, mouthW: 0.9, smile: 0, cheek: 0, tilt: 0, turn: 0, nod: 0.15 },
};

export function mixExpr(a: Expr, b: Expr, t: number): Expr {
  const o = {} as Expr;
  (Object.keys(a) as (keyof Expr)[]).forEach((k) => {
    o[k] = a[k] + (b[k] - a[k]) * t;
  });
  return o;
}

/** Sample a list of [time, expr] keys at time t (keys sorted by time). */
export function sampleExpr(keys: [number, Expr][], t: number): Expr {
  if (t <= keys[0][0]) return keys[0][1];
  for (let i = 1; i < keys.length; i++) {
    if (t <= keys[i][0]) {
      const [t0, e0] = keys[i - 1];
      const [t1, e1] = keys[i];
      const u = (t - t0) / (t1 - t0);
      return mixExpr(e0, e1, u * u * (3 - 2 * u));
    }
  }
  return keys[keys.length - 1][1];
}

/** The sample incident (0–4 s) used on Home and How it works. */
export const INCIDENT_KEYS: [number, Expr][] = [
  [0, EXPR.focus],
  [1.5, EXPR.focus],
  [1.9, EXPR.shock],
  [2.5, EXPR.delayed],
  [3.2, EXPR.simulation],
  [4, EXPR.simulation],
];

/** Simulation-risk score (0..1) over the sample incident timeline. */
export function incidentScore(t: number) {
  if (t < 1.6) return 0.08;
  if (t < 2.4) return 0.08 + ((t - 1.6) / 0.8) * 0.3;
  if (t < 3.4) return 0.38 + ((t - 2.4) / 1.0) * 0.45;
  return 0.83 + Math.min(1, (t - 3.4) / 0.6) * 0.04;
}

export const riskColor = (v: number) => (v < 0.4 ? '#2BD67B' : v < 0.7 ? '#FFC93C' : '#FF4D4D');
