'use client';
import { forwardRef, useMemo, useRef } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { EXPR, type Expr } from '@/lib/expressions';
import { clamp, seg } from '@/lib/math';

/* ------------------------------------------------------------------ */
/* Shared helpers                                                      */
/* ------------------------------------------------------------------ */

type Getter<T> = T | (() => T);
const read = <T,>(g: Getter<T> | undefined, fallback: T): T =>
  g === undefined ? fallback : typeof g === 'function' ? (g as () => T)() : g;

export type Region = 'brows' | 'eyes' | 'mouth' | 'cheeks' | 'jaw' | 'head';
export type MeshState = { on: number; color?: string; highlight?: Region[] };

let dotTexture: THREE.Texture | null = null;
export function getDotTexture() {
  if (dotTexture) return dotTexture;
  const c = document.createElement('canvas');
  c.width = c.height = 64;
  const g = c.getContext('2d')!;
  const grd = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  grd.addColorStop(0, 'rgba(255,255,255,1)');
  grd.addColorStop(0.35, 'rgba(255,255,255,0.9)');
  grd.addColorStop(1, 'rgba(255,255,255,0)');
  g.fillStyle = grd;
  g.fillRect(0, 0, 64, 64);
  dotTexture = new THREE.CanvasTexture(c);
  return dotTexture;
}

const clay = (color: string, clip?: THREE.Plane[], extra: Partial<THREE.MeshStandardMaterialParameters> = {}) =>
  new THREE.MeshStandardMaterial({ color, roughness: 0.62, metalness: 0, ...(clip ? { clippingPlanes: clip } : {}), ...extra });

/** z on the face surface for a point (x, y) of the unit head. */
const faceZ = (x: number, y: number) => 0.96 * Math.sqrt(Math.max(0, 1 - x * x - (y / 1.06) ** 2)) + 0.035;

/* ------------------------------------------------------------------ */
/* Landmark dot mesh                                                   */
/* ------------------------------------------------------------------ */

type MPoint = { x: number; y: number; region: Region; feature?: (e: Expr) => [number, number] };

function buildLandmarks(): { pts: MPoint[]; pairs: number[] } {
  const pts: MPoint[] = [];
  const regionOf = (x: number, y: number): Region => {
    if (Math.hypot(Math.abs(x) - 0.35, y - 0.16) < 0.3) return 'eyes';
    if (y > 0.33 && y < 0.62 && Math.abs(x) > 0.12 && Math.abs(x) < 0.62) return 'brows';
    if (Math.hypot(x, y + 0.42) < 0.32) return 'mouth';
    if (Math.abs(x) > 0.4 && y < 0.02 && y > -0.48) return 'cheeks';
    if (y < -0.55) return 'jaw';
    return 'head';
  };
  // Even scatter on the front of the head (Fibonacci sphere).
  const N = 260;
  for (let i = 0; i < N; i++) {
    const yy = 1 - (i / (N - 1)) * 2;
    const r = Math.sqrt(1 - yy * yy);
    const th = i * 2.399963;
    const x = Math.cos(th) * r;
    const z = Math.sin(th) * r;
    if (z < 0.3 || yy > 0.78 || yy < -0.93) continue;
    const reg = regionOf(x, yy);
    if (reg === 'eyes' || reg === 'mouth') continue; // those come from feature points
    pts.push({ x, y: yy, region: reg });
  }
  // Feature points that move with the expression.
  for (const s of [-1, 1]) {
    for (let k = 0; k < 8; k++) {
      const a = (k / 8) * Math.PI * 2;
      pts.push({
        x: 0, y: 0, region: 'eyes',
        feature: (e) => [s * 0.35 + Math.cos(a) * 0.25, 0.16 + Math.sin(a) * 0.19 * clamp(e.eyeOpen, 0.15, 1.3)],
      });
    }
    pts.push({ x: 0, y: 0, region: 'eyes', feature: (e) => [s * 0.35 + e.gazeX * 0.075, 0.16 + e.gazeY * 0.06] });
    for (let k = 0; k < 4; k++) {
      const u = k / 3 - 0.5;
      pts.push({
        x: 0, y: 0, region: 'brows',
        feature: (e) => [s * 0.36 + u * 0.3, 0.47 + e.browY * 0.09 + -s * u * e.browIn * 0.12],
      });
    }
  }
  for (let k = 0; k < 10; k++) {
    const a = (k / 10) * Math.PI * 2;
    pts.push({
      x: 0, y: 0, region: 'mouth',
      feature: (e) => [Math.cos(a) * (0.2 * e.mouthW + 0.05), -0.42 + Math.sin(a) * (0.05 + 0.2 * e.mouthOpen) + (Math.abs(Math.cos(a)) > 0.8 ? e.smile * 0.06 : 0)],
    });
  }
  pts.push({ x: 0, y: -0.02, region: 'head' }, { x: 0, y: -0.14, region: 'head' });

  // Neighbour pairs on the neutral layout.
  const pos = pts.map((p) => (p.feature ? p.feature(EXPR.neutral) : [p.x, p.y]));
  const pairs: number[] = [];
  const seen = new Set<string>();
  pos.forEach((a, i) => {
    const d = pos
      .map((b, j) => ({ j, d: Math.hypot(a[0] - b[0], a[1] - b[1]) }))
      .filter((o) => o.j !== i && o.d < 0.4)
      .sort((p, q) => p.d - q.d)
      .slice(0, 3);
    d.forEach(({ j }) => {
      const key = i < j ? `${i}-${j}` : `${j}-${i}`;
      if (!seen.has(key)) {
        seen.add(key);
        pairs.push(i, j);
      }
    });
  });
  return { pts, pairs };
}

let landmarkCache: ReturnType<typeof buildLandmarks> | null = null;

function LandmarkMesh({ expr, mesh, clip }: { expr: () => Expr; mesh: () => MeshState; clip?: THREE.Plane[] }) {
  const data = useMemo(() => (landmarkCache ??= buildLandmarks()), []);
  const { pointsGeo, linesGeo, pointsMat, linesMat } = useMemo(() => {
    const n = data.pts.length;
    const position = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
    const color = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
    position.setUsage(THREE.DynamicDrawUsage);
    const pointsGeo = new THREE.BufferGeometry();
    pointsGeo.setAttribute('position', position);
    pointsGeo.setAttribute('color', color);
    const linesGeo = new THREE.BufferGeometry();
    linesGeo.setAttribute('position', position);
    linesGeo.setAttribute('color', color);
    linesGeo.setIndex(data.pairs);
    const common = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true, ...(clip ? { clippingPlanes: clip } : {}) };
    const pointsMat = new THREE.PointsMaterial({ ...common, size: 0.075, map: getDotTexture(), sizeAttenuation: true });
    const linesMat = new THREE.LineBasicMaterial({ ...common });
    return { pointsGeo, linesGeo, pointsMat, linesMat };
  }, [data, clip]);
  const last = useRef('');
  const tmp = useMemo(() => new THREE.Color(), []);
  const tmp2 = useMemo(() => new THREE.Color(), []);

  useFrame(({ clock }) => {
    const e = expr();
    const m = mesh();
    const pos = pointsGeo.attributes.position as THREE.BufferAttribute;
    data.pts.forEach((p, i) => {
      const [x, y] = p.feature ? p.feature(e) : [p.x, p.y];
      pos.setXYZ(i, x, y, faceZ(x, y) + (p.feature ? 0.03 : 0));
    });
    pos.needsUpdate = true;
    const key = `${m.color}|${(m.highlight ?? []).join(',')}`;
    if (key !== last.current) {
      last.current = key;
      const col = pointsGeo.attributes.color as THREE.BufferAttribute;
      tmp.set(m.color ?? '#2BD67B');
      tmp2.set('#FFC93C');
      const hl = m.highlight ?? [];
      data.pts.forEach((p, i) => {
        if (hl.length === 0) col.setXYZ(i, tmp.r, tmp.g, tmp.b);
        else if (hl.includes(p.region)) col.setXYZ(i, tmp2.r, tmp2.g, tmp2.b);
        else col.setXYZ(i, tmp.r * 0.35, tmp.g * 0.35, tmp.b * 0.35);
      });
      col.needsUpdate = true;
    }
    const pulse = 0.82 + 0.18 * Math.sin(clock.elapsedTime * 3.2);
    pointsMat.opacity = m.on * pulse;
    linesMat.opacity = m.on * 0.4 * pulse;
    pointsMat.visible = linesMat.visible = m.on > 0.01;
  });

  return (
    <group>
      <lineSegments geometry={linesGeo} material={linesMat} renderOrder={5} />
      <points geometry={pointsGeo} material={pointsMat} renderOrder={6} />
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Head                                                                */
/* ------------------------------------------------------------------ */

export type HeadProps = {
  expr?: Getter<Expr>;
  mesh?: Getter<MeshState>;
  skin?: string;
  hair?: string;
  hairStyle?: 'short' | 'curly' | 'bun' | 'buzz' | 'bald';
  clip?: THREE.Plane[];
} & Omit<JSX.IntrinsicElements['group'], 'ref'>;

export const Head = forwardRef<THREE.Group, HeadProps>(function Head(
  { expr, mesh, skin = '#E7B08A', hair = '#2B1D16', hairStyle = 'short', clip, ...props },
  ref,
) {
  const root = useRef<THREE.Group>(null!);
  const browL = useRef<THREE.Group>(null!);
  const browR = useRef<THREE.Group>(null!);
  const eyeL = useRef<THREE.Group>(null!);
  const eyeR = useRef<THREE.Group>(null!);
  const pupilL = useRef<THREE.Group>(null!);
  const pupilR = useRef<THREE.Group>(null!);
  const hole = useRef<THREE.Mesh>(null!);
  const teeth = useRef<THREE.Mesh>(null!);
  const lip = useRef<THREE.Mesh>(null!);
  const cheekL = useRef<THREE.Mesh>(null!);
  const cheekR = useRef<THREE.Mesh>(null!);

  const mats = useMemo(() => {
    const m = {
      skin: clay(skin, clip),
      hair: clay(hair, clip, { roughness: 0.85 }),
      white: clay('#FBF7F2', clip, { roughness: 0.3 }),
      pupil: clay('#1A1410', clip, { roughness: 0.2 }),
      shine: new THREE.MeshBasicMaterial({ color: '#ffffff', ...(clip ? { clippingPlanes: clip } : {}) }),
      mouth: clay('#4B1518', clip, { roughness: 0.9 }),
      teeth: clay('#ffffff', clip, { roughness: 0.4 }),
      lip: clay('#8E3B36', clip),
      cheek: clay('#F08C8C', clip, { transparent: true, opacity: 0.2, depthWrite: false }),
      nose: clay(new THREE.Color(skin).multiplyScalar(0.93).getStyle(), clip),
    };
    return m;
  }, [skin, hair, clip]);

  const getE = () => read(expr, EXPR.neutral);
  const getM = () => read(mesh, { on: 0 });
  const closed = useMemo(() => new THREE.Color('#5a3b2e'), []);
  const open = useMemo(() => new THREE.Color('#FBF7F2'), []);

  useFrame(() => {
    const e = getE();
    root.current.rotation.set(e.nod, e.turn, e.tilt);
    const frown = Math.max(0, -e.browIn);
    browL.current.position.set(0.36 - frown * 0.05, 0.47 + e.browY * 0.09, 0.86);
    browR.current.position.set(-0.36 + frown * 0.05, 0.47 + e.browY * 0.09, 0.86);
    browL.current.rotation.z = -e.browIn * 0.42;
    browR.current.rotation.z = e.browIn * 0.42;
    const eo = Math.max(0.07, e.eyeOpen);
    eyeL.current.scale.set(1, eo, 1);
    eyeR.current.scale.set(1, eo, 1);
    const c = seg(eo, 0.12, 0.35);
    mats.white.color.copy(closed).lerp(open, c);
    pupilL.current.visible = pupilR.current.visible = eo > 0.2;
    pupilL.current.position.set(e.gazeX * 0.075, e.gazeY * 0.06 / eo, 0.085);
    pupilR.current.position.set(e.gazeX * 0.075, e.gazeY * 0.06 / eo, 0.085);
    hole.current.scale.set(0.22 * e.mouthW, 0.015 + 0.21 * e.mouthOpen, 0.07);
    teeth.current.visible = e.mouthOpen > 0.25;
    teeth.current.scale.set(e.mouthW, 1, 1);
    teeth.current.position.y = 0.015 + 0.21 * e.mouthOpen - 0.045;
    const lipW = 1 - seg(e.mouthOpen, 0.25, 0.45);
    const k = 0.14 + Math.abs(e.smile) * 0.9;
    lip.current.visible = lipW > 0.02;
    lip.current.rotation.z = e.smile >= 0 ? Math.PI : 0;
    lip.current.scale.set(e.mouthW * (0.9 + 0.1 * lipW), k * lipW, 1);
    lip.current.position.y = (e.smile >= 0 ? 1 : -1) * 0.19 * k * lipW * 0.5;
    const puff = 1 + e.cheek * 0.35;
    cheekL.current.scale.set(puff, puff * 0.7, 0.45);
    cheekR.current.scale.set(puff, puff * 0.7, 0.45);
    mats.cheek.opacity = 0.12 + e.cheek * 0.45;
  });

  return (
    <group ref={ref} {...props}>
      <group ref={root}>
        <mesh material={mats.skin} scale={[1, 1.06, 0.96]} castShadow>
          <sphereGeometry args={[1, 48, 32]} />
        </mesh>
        {/* ears */}
        {[-1, 1].map((s) => (
          <mesh key={s} material={mats.skin} position={[s * 0.97, 0, -0.05]} scale={[0.45, 1, 0.75]}>
            <sphereGeometry args={[0.22, 16, 12]} />
          </mesh>
        ))}
        <Hair style={hairStyle} mat={mats.hair} />
        {/* nose */}
        <mesh material={mats.nose} position={[0, -0.08, 0.97]} scale={[1, 0.85, 0.75]}>
          <sphereGeometry args={[0.16, 20, 14]} />
        </mesh>
        {/* eyes: L = character's left (+x) */}
        {[
          [eyeL, pupilL, 0.35],
          [eyeR, pupilR, -0.35],
        ].map(([eye, pupil, x], i) => (
          <group key={i} ref={eye as React.MutableRefObject<THREE.Group>} position={[x as number, 0.16, 0.83]}>
            <mesh material={mats.white} scale={[1, 1, 0.55]}>
              <sphereGeometry args={[0.2, 24, 16]} />
            </mesh>
            <group ref={pupil as React.MutableRefObject<THREE.Group>}>
              <mesh material={mats.pupil} scale={[1, 1, 0.45]}>
                <sphereGeometry args={[0.1, 16, 12]} />
              </mesh>
              <mesh material={mats.shine} position={[0.035, 0.04, 0.05]}>
                <sphereGeometry args={[0.028, 8, 6]} />
              </mesh>
            </group>
          </group>
        ))}
        {/* brows */}
        {[browL, browR].map((b, i) => (
          <group key={i} ref={b}>
            <mesh material={mats.hair} rotation={[0, 0, Math.PI / 2]}>
              <capsuleGeometry args={[0.05, 0.22, 4, 10]} />
            </mesh>
          </group>
        ))}
        {/* mouth */}
        <group position={[0, -0.42, 0.87]} rotation={[-0.32, 0, 0]}>
          <mesh ref={hole} material={mats.mouth}>
            <sphereGeometry args={[1, 24, 16]} />
          </mesh>
          <mesh ref={teeth} material={mats.teeth} position={[0, 0, 0.035]}>
            <boxGeometry args={[0.26, 0.055, 0.03]} />
          </mesh>
          <mesh ref={lip} material={mats.lip} position={[0, 0, 0.03]}>
            <torusGeometry args={[0.19, 0.026, 8, 28, Math.PI]} />
          </mesh>
        </group>
        {/* cheeks */}
        <mesh ref={cheekL} material={mats.cheek} position={[0.55, -0.2, 0.77]}>
          <sphereGeometry args={[0.17, 16, 12]} />
        </mesh>
        <mesh ref={cheekR} material={mats.cheek} position={[-0.55, -0.2, 0.77]}>
          <sphereGeometry args={[0.17, 16, 12]} />
        </mesh>
        <LandmarkMesh expr={getE} mesh={getM} clip={clip} />
      </group>
    </group>
  );
});

function Hair({ style, mat }: { style: HeadProps['hairStyle']; mat: THREE.Material }) {
  if (style === 'bald') return null;
  const theta = style === 'buzz' ? 0.5 : 0.44;
  return (
    <group rotation={[-0.38, 0, 0]}>
      <mesh material={mat} scale={[1.02, 1.07, 1.0]}>
        <sphereGeometry args={[1.04, 40, 20, 0, Math.PI * 2, 0, Math.PI * theta]} />
      </mesh>
      {style === 'curly' &&
        Array.from({ length: 14 }).map((_, i) => {
          const a = (i / 14) * Math.PI * 2;
          return (
            <mesh key={i} material={mat} position={[Math.cos(a) * 0.72, 0.78, Math.sin(a) * 0.72]}>
              <sphereGeometry args={[0.24, 12, 10]} />
            </mesh>
          );
        })}
      {style === 'bun' && (
        <mesh material={mat} position={[0, 0.95, -0.55]}>
          <sphereGeometry args={[0.32, 16, 12]} />
        </mesh>
      )}
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Full-body toy athlete                                               */
/* ------------------------------------------------------------------ */

export type Pose = {
  run?: number; // 0..1 running amplitude
  phase?: number; // running cycle (rad)
  fall?: number; // 0 standing .. 1 lying on the back
  armsUp?: number; // 0..1 arms raised sideways
  reach?: number; // 0..1 one hand towards the face (simulation)
  wrist?: number; // 0..1 left wrist raised to look at the display
  whistle?: number; // 0..1 right hand with whistle to the mouth
  wave?: number; // 0..1 friendly wave
};

export type Outfit = 'kit' | 'referee' | 'federation' | 'league' | 'club' | 'broadcaster';

export type AthleteProps = {
  outfit?: Outfit;
  kit?: string;
  shorts?: string;
  socks?: string;
  skin?: string;
  hair?: string;
  hairStyle?: HeadProps['hairStyle'];
  expr?: Getter<Expr>;
  mesh?: Getter<MeshState>;
  pose?: Getter<Pose>;
  headRef?: React.Ref<THREE.Group>;
  wristScreen?: Getter<string>;
  card?: string;
} & Omit<JSX.IntrinsicElements['group'], 'ref'>;

const OUTFITS: Record<Outfit, { kit: string; shorts: string; socks: string }> = {
  kit: { kit: '#2F6BFF', shorts: '#F4F6FA', socks: '#2F6BFF' },
  club: { kit: '#2BD67B', shorts: '#0B1220', socks: '#2BD67B' },
  referee: { kit: '#FFC93C', shorts: '#14161C', socks: '#14161C' },
  federation: { kit: '#1E2B4D', shorts: '#1E2B4D', socks: '#1E2B4D' },
  league: { kit: '#15181F', shorts: '#2A2F3A', socks: '#2A2F3A' },
  broadcaster: { kit: '#465069', shorts: '#2A2F3A', socks: '#2A2F3A' },
};

export function Athlete({
  outfit = 'kit',
  kit,
  shorts,
  socks,
  skin = '#E7B08A',
  hair = '#2B1D16',
  hairStyle = 'short',
  expr,
  mesh,
  pose,
  headRef,
  wristScreen,
  card,
  ...props
}: AthleteProps) {
  const o = OUTFITS[outfit];
  const mats = useMemo(
    () => ({
      kit: clay(kit ?? o.kit),
      shorts: clay(shorts ?? o.shorts),
      socks: clay(socks ?? o.socks),
      skin: clay(skin),
      boot: clay('#101318', undefined, { roughness: 0.4 }),
      white: clay('#F4F6FA'),
      accent: clay(outfit === 'federation' ? '#FFC93C' : '#2BD67B'),
      dark: clay('#0E1116', undefined, { roughness: 0.3 }),
      screen: new THREE.MeshBasicMaterial({ color: '#2BD67B' }),
      metal: clay('#C9CED8', undefined, { metalness: 0.6, roughness: 0.25 }),
    }),
    [kit, shorts, socks, skin, o, outfit],
  );
  const fallG = useRef<THREE.Group>(null!);
  const bodyG = useRef<THREE.Group>(null!);
  const legL = useRef<THREE.Group>(null!);
  const legR = useRef<THREE.Group>(null!);
  const armL = useRef<THREE.Group>(null!);
  const armR = useRef<THREE.Group>(null!);
  const whistleM = useRef<THREE.Group>(null!);

  useFrame(() => {
    const p = read(pose, {} as Pose);
    const run = p.run ?? 0;
    const ph = p.phase ?? 0;
    const fall = p.fall ?? 0;
    const swing = Math.sin(ph) * 0.75 * run;
    fallG.current.rotation.x = -fall * (Math.PI / 2);
    fallG.current.position.y = fall * 0.44;
    bodyG.current.position.y = Math.abs(Math.sin(ph)) * 0.07 * run;
    bodyG.current.rotation.x = run * 0.12;
    legL.current.rotation.x = swing * (1 - fall) + fall * -0.25;
    legR.current.rotation.x = -swing * (1 - fall) + fall * 0.15;
    const up = p.armsUp ?? 0;
    const wrist = p.wrist ?? 0;
    const wh = p.whistle ?? 0;
    const reach = p.reach ?? 0;
    const wave = p.wave ?? 0;
    // left arm (+x)
    armL.current.rotation.set(
      -swing * 0.9 - wrist * 1.35 - reach * 2.2,
      wrist * 0.3,
      0.12 + up * 1.7 - wrist * 0.85 - reach * 0.55 + wave * 2.5,
    );
    // right arm (-x)
    armR.current.rotation.set(swing * 0.9 - wh * 2.3, 0, -0.12 - up * 1.7 + wh * 0.79);
    if (wave > 0) armL.current.rotation.x += Math.sin(performance.now() / 160) * 0.25 * wave;
    if (whistleM.current) whistleM.current.visible = outfit === 'referee';
    if (wristScreen && outfit === 'referee') mats.screen.color.set(read(wristScreen, '#2BD67B'));
  });

  return (
    <group {...props}>
      <group ref={fallG}>
        <group ref={bodyG}>
          {/* legs */}
          {[
            [legL, 0.2],
            [legR, -0.2],
          ].map(([r, x], i) => (
            <group key={i} ref={r as React.MutableRefObject<THREE.Group>} position={[x as number, 0.86, 0]}>
              <mesh material={outfit === 'federation' || outfit === 'league' ? mats.shorts : mats.skin} position={[0, -0.18, 0]}>
                <capsuleGeometry args={[0.15, 0.22, 4, 12]} />
              </mesh>
              <mesh material={mats.socks} position={[0, -0.5, 0]}>
                <capsuleGeometry args={[0.145, 0.24, 4, 12]} />
              </mesh>
              <mesh material={mats.boot} position={[0, -0.78, 0.07]}>
                <boxGeometry args={[0.24, 0.14, 0.4]} />
              </mesh>
            </group>
          ))}
          {/* shorts */}
          <mesh material={mats.shorts} position={[0, 0.98, 0]}>
            <cylinderGeometry args={[0.43, 0.46, 0.34, 24]} />
          </mesh>
          {/* torso */}
          <mesh material={mats.kit} position={[0, 1.44, 0]} castShadow>
            <capsuleGeometry args={[0.45, 0.52, 8, 24]} />
          </mesh>
          <mesh material={outfit === 'referee' ? mats.dark : mats.white} position={[0, 1.9, 0.02]} rotation={[Math.PI / 2, 0, 0]}>
            <torusGeometry args={[0.2, 0.05, 8, 24]} />
          </mesh>
          {outfit === 'federation' && (
            <group position={[0, 1.55, 0.43]}>
              <mesh material={mats.white} position={[0, 0.12, 0]}>
                <boxGeometry args={[0.22, 0.45, 0.04]} />
              </mesh>
              <mesh material={mats.accent} position={[0, 0.06, 0.03]}>
                <boxGeometry args={[0.08, 0.36, 0.03]} />
              </mesh>
            </group>
          )}
          {outfit === 'league' && (
            <group>
              <mesh material={mats.accent} position={[0, 1.62, 0.12]} rotation={[1.2, 0, 0]}>
                <torusGeometry args={[0.34, 0.018, 6, 32]} />
              </mesh>
              <mesh material={mats.white} position={[0, 1.4, 0.47]}>
                <boxGeometry args={[0.22, 0.28, 0.03]} />
              </mesh>
              <mesh material={mats.accent} position={[0, 1.45, 0.49]}>
                <boxGeometry args={[0.16, 0.05, 0.01]} />
              </mesh>
            </group>
          )}
          {outfit === 'club' && (
            <mesh material={mats.white} position={[0, 1.5, 0.45]}>
              <boxGeometry args={[0.18, 0.18, 0.02]} />
            </mesh>
          )}
          {outfit === 'referee' && (
            <mesh material={mats.dark} position={[0.25, 1.55, 0.42]}>
              <boxGeometry args={[0.14, 0.12, 0.03]} />
            </mesh>
          )}
          {/* arms */}
          {[
            [armL, 0.58],
            [armR, -0.58],
          ].map(([r, x], i) => (
            <group key={i} ref={r as React.MutableRefObject<THREE.Group>} position={[x as number, 1.76, 0]}>
              <mesh material={mats.kit} position={[0, -0.28, 0]}>
                <capsuleGeometry args={[0.13, 0.36, 4, 12]} />
              </mesh>
              <mesh material={mats.skin} position={[0, -0.66, 0]}>
                <sphereGeometry args={[0.14, 16, 12]} />
              </mesh>
              {i === 0 && outfit === 'referee' && (
                <group position={[0.02, -0.5, 0.08]}>
                  <mesh material={mats.dark}>
                    <boxGeometry args={[0.2, 0.14, 0.1]} />
                  </mesh>
                  <mesh material={mats.screen} position={[0, 0, 0.052]}>
                    <planeGeometry args={[0.16, 0.1]} />
                  </mesh>
                </group>
              )}
              {i === 0 && card && (
                <mesh position={[0, -0.95, 0.05]}>
                  <boxGeometry args={[0.36, 0.5, 0.02]} />
                  <meshStandardMaterial color={card} emissive={card} emissiveIntensity={0.45} roughness={0.4} />
                </mesh>
              )}
              {i === 1 && (
                <group ref={whistleM} position={[0.05, -0.76, 0.08]} rotation={[0, 0, Math.PI / 2]}>
                  <mesh material={mats.metal}>
                    <cylinderGeometry args={[0.05, 0.05, 0.16, 12]} />
                  </mesh>
                </group>
              )}
            </group>
          ))}
          {/* neck + head */}
          <mesh material={mats.skin} position={[0, 2.0, 0]}>
            <cylinderGeometry args={[0.15, 0.17, 0.22, 16]} />
          </mesh>
          <group position={[0, 2.5, 0]} scale={0.62}>
            <Head ref={headRef} expr={expr} mesh={mesh} skin={skin} hair={hair} hairStyle={hairStyle} />
            {outfit === 'broadcaster' && (
              <group>
                <mesh material={mats.dark} position={[0, 0.1, -0.05]}>
                  <torusGeometry args={[1.1, 0.07, 8, 32, Math.PI]} />
                </mesh>
                {[-1, 1].map((s) => (
                  <mesh key={s} material={mats.dark} position={[s * 1.08, 0.05, -0.05]} rotation={[0, 0, Math.PI / 2]}>
                    <cylinderGeometry args={[0.3, 0.3, 0.2, 20]} />
                  </mesh>
                ))}
                <mesh material={mats.dark} position={[0.75, -0.45, 0.55]} rotation={[0.2, -0.9, 0.6]}>
                  <capsuleGeometry args={[0.04, 0.7, 4, 8]} />
                </mesh>
                <mesh material={mats.accent} position={[0.38, -0.62, 0.85]}>
                  <sphereGeometry args={[0.1, 12, 10]} />
                </mesh>
              </group>
            )}
          </group>
        </group>
      </group>
    </group>
  );
}
