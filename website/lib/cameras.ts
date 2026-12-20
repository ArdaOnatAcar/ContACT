// Camera layout on a 105 x 68 m pitch, in map units of 0.1 m
// (x: 0..1050 west → east, y: 0..680 north → south).
// Cameras 3 and 4 sit on the touchlines at the halfway line (where the centre circle is),
// not behind the goals. All six pitch cameras film from near ground level, tilted upward.

export type CamId = '1' | '2' | '3' | '4' | '5' | '6' | 'R';

export type CamDef = {
  id: CamId;
  x: number;
  y: number;
  aimX: number;
  aimY: number;
  fov: number; // half-angle in degrees for the coverage cone
  range: number; // cone length in map units
  height: number; // metres above the pitch
  tilt: number; // degrees the camera looks up from horizontal
};

export const CAMERAS: CamDef[] = [
  { id: '5', x: -28, y: -28, aimX: 250, aimY: 330, fov: 24, range: 560, height: 0.5, tilt: 10 },
  { id: '3', x: 525, y: -46, aimX: 525, aimY: 360, fov: 34, range: 520, height: 0.5, tilt: 10 },
  { id: '6', x: 1078, y: -28, aimX: 800, aimY: 330, fov: 24, range: 560, height: 0.5, tilt: 10 },
  { id: '1', x: -28, y: 708, aimX: 250, aimY: 350, fov: 24, range: 560, height: 0.5, tilt: 10 },
  { id: '4', x: 525, y: 726, aimX: 525, aimY: 320, fov: 34, range: 520, height: 0.5, tilt: 10 },
  { id: '2', x: 1078, y: 708, aimX: 800, aimY: 350, fov: 24, range: 560, height: 0.5, tilt: 10 },
  { id: 'R', x: 525, y: 340, aimX: 180, aimY: 340, fov: 30, range: 330, height: 1.75, tilt: 0 },
];

/** Map units → world metres (pitch centred on the origin, north = -z). */
export const toWorld = (x: number, y: number): [number, number] => [x / 10 - 52.5, y / 10 - 34];

/** Coverage cone polygon in map units. */
export function conePoints(c: CamDef) {
  const a = Math.atan2(c.aimY - c.y, c.aimX - c.x);
  const h = (c.fov * Math.PI) / 180;
  const p1 = [c.x + Math.cos(a - h) * c.range, c.y + Math.sin(a - h) * c.range];
  const p2 = [c.x + Math.cos(a + h) * c.range, c.y + Math.sin(a + h) * c.range];
  return `${c.x},${c.y} ${p1[0]},${p1[1]} ${p2[0]},${p2[1]}`;
}
