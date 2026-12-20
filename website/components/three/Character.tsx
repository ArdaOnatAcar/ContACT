'use client';
import { forwardRef, Suspense } from 'react';
import * as THREE from 'three';
import { EXPR, type Expr } from '@/lib/expressions';
import type { PersonId } from '@/lib/people';
import RealBody from './RealBody';
import RealHead from './RealHead';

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

/* ------------------------------------------------------------------ */
/* Head                                                                */
/* ------------------------------------------------------------------ */

export type HeadProps = {
  person?: PersonId;
  expr?: Getter<Expr>;
  mesh?: Getter<MeshState>;
  clip?: THREE.Plane[];
  bust?: boolean; // neck and shoulders in a shirt, for heads shown on their own
  kit?: string; // shirt colour of the bust
  seed?: number; // offsets blinking so that people do not blink together
} & Omit<JSX.IntrinsicElements['group'], 'ref'>;

/** A realistic head. The group exists at once; the model appears when it has loaded. */
export const Head = forwardRef<THREE.Group, HeadProps>(function Head(
  { person = 'deniz', expr, mesh, clip, bust = true, kit, seed, ...props },
  ref,
) {
  return (
    <group ref={ref} {...props}>
      <Suspense fallback={null}>
        <RealHead
          key={person}
          person={person}
          expr={() => read(expr, EXPR.neutral)}
          mesh={() => read(mesh, NO_MESH)}
          clip={clip}
          bust={bust}
          kit={kit}
          seed={seed}
        />
      </Suspense>
    </group>
  );
});
const NO_MESH: MeshState = { on: 0 };

/* ------------------------------------------------------------------ */
/* Full-body athlete                                                   */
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
  person?: PersonId;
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

export function Athlete({ outfit = 'kit', kit, shorts, socks, person = 'deniz', expr, mesh, pose, headRef, wristScreen, card, ...props }: AthleteProps) {
  const o = OUTFITS[outfit];
  return (
    <group {...props}>
      <Suspense fallback={null}>
        <RealBody
          person={person}
          outfit={outfit}
          colors={{ kit: kit ?? o.kit, shorts: shorts ?? o.shorts, socks: socks ?? o.socks }}
          pose={() => read(pose, NO_POSE)}
          screen={wristScreen ? () => read(wristScreen, '#2BD67B') : undefined}
          card={card}
        >
          <Head ref={headRef} person={person} bust={false} expr={expr} mesh={mesh} />
          {outfit === 'broadcaster' && <Headset />}
        </RealBody>
      </Suspense>
    </group>
  );
}
const NO_POSE: Pose = {};

function Headset() {
  return (
    <group>
      <mesh position={[0, 0.16, -0.12]}>
        <torusGeometry args={[0.96, 0.05, 8, 40, Math.PI]} />
        <meshStandardMaterial color="#0E1116" roughness={0.35} />
      </mesh>
      {[-1, 1].map((s) => (
        <mesh key={s} position={[s * 0.88, 0.02, -0.12]} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[0.25, 0.25, 0.17, 24]} />
          <meshStandardMaterial color="#0E1116" roughness={0.35} />
        </mesh>
      ))}
      <mesh position={[0.68, -0.33, 0.35]} rotation={[0.95, 0, 0.45]}>
        <capsuleGeometry args={[0.025, 0.95, 4, 8]} />
        <meshStandardMaterial color="#0E1116" roughness={0.35} />
      </mesh>
      <mesh position={[0.42, -0.55, 0.78]}>
        <sphereGeometry args={[0.06, 12, 10]} />
        <meshStandardMaterial color="#2BD67B" />
      </mesh>
    </group>
  );
}
