'use client';
import { useMemo, useRef, type MutableRefObject } from 'react';
import { View, PerspectiveCamera, Line } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { Head, type MeshState, type Region } from './Character';
import { NightLights } from './Stadium';
import { EXPR, mixExpr } from '@/lib/expressions';
import { LIBRARY } from '@/lib/library';
import { ease, seg } from '@/lib/math';

/* ------------------------------------------------------------------ */
/* Exploded view: camera → edge server → cloud → referee device        */
/* ------------------------------------------------------------------ */

const ASSEMBLED = [
  new THREE.Vector3(0, 1.05, 0),
  new THREE.Vector3(0, 0.15, 0),
  new THREE.Vector3(0, -0.75, 0),
  new THREE.Vector3(0, -1.5, 0),
];
const EXPLODED = [
  new THREE.Vector3(-2.6, 3.1, 0),
  new THREE.Vector3(-0.9, 1.0, 0.4),
  new THREE.Vector3(0.9, -1.1, -0.4),
  new THREE.Vector3(2.6, -3.2, 0),
];

export function ExplodedScene({ progress, className }: { progress: MutableRefObject<number>; className?: string }) {
  return (
    <View className={className}>
      <PerspectiveCamera makeDefault position={[0, 0.4, 11]} fov={42} />
      <NightLights intensity={1.3} />
      <pointLight position={[3, 3, 5]} intensity={30} color="#2BD67B" />
      <Exploded progress={progress} />
    </View>
  );
}

function Exploded({ progress }: { progress: MutableRefObject<number> }) {
  const root = useRef<THREE.Group>(null!);
  const parts = useRef<THREE.Group[]>([]);
  const halos = useRef<THREE.Mesh[]>([]);
  const lines = useRef<THREE.Group>(null!);
  const mats = useMemo(
    () => ({
      body: new THREE.MeshStandardMaterial({ color: '#3A4866', roughness: 0.4, metalness: 0.2, emissive: '#101a2e' }),
      dark: new THREE.MeshStandardMaterial({ color: '#141A26', roughness: 0.25, metalness: 0.4 }),
      green: new THREE.MeshBasicMaterial({ color: '#2BD67B' }),
      yellow: new THREE.MeshBasicMaterial({ color: '#FFC93C' }),
      cloud: new THREE.MeshStandardMaterial({ color: '#9FB4D9', roughness: 0.9, transparent: true, opacity: 0.85 }),
      band: new THREE.MeshStandardMaterial({ color: '#FFC93C', roughness: 0.5 }),
      halo: new THREE.MeshBasicMaterial({ color: '#2BD67B', transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false }),
    }),
    [],
  );
  useFrame(({ clock }) => {
    const p = progress.current;
    const e = ease(seg(p, 0.05, 0.4));
    parts.current.forEach((g, i) => {
      g.position.lerpVectors(ASSEMBLED[i], EXPLODED[i], e);
      g.rotation.y = clock.elapsedTime * 0.25 + i * 0.6;
    });
    root.current.rotation.y = Math.sin(clock.elapsedTime * 0.2) * 0.25;
    root.current.rotation.x = 0.12;
    const active = Math.min(3, Math.floor(seg(p, 0.35, 1) * 4));
    halos.current.forEach((h, i) => {
      h.position.copy(parts.current[i].position);
      const m = h.material as THREE.MeshBasicMaterial;
      m.opacity += ((i === active && e > 0.9 ? 0.55 : 0) - m.opacity) * 0.1;
      h.rotation.z = clock.elapsedTime * 0.5;
    });
    lines.current.visible = e > 0.6;
  });
  const set = (i: number) => (g: THREE.Group | null) => {
    if (g) parts.current[i] = g;
  };
  return (
    <group ref={root}>
      {/* camera */}
      <group ref={set(0)}>
        <mesh material={mats.body}>
          <boxGeometry args={[1.3, 0.8, 1.7]} />
        </mesh>
        <mesh material={mats.dark} position={[0, 0, 1.0]} rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.36, 0.42, 0.5, 24]} />
        </mesh>
        <mesh material={mats.green} position={[0, 0, 1.26]} rotation={[Math.PI / 2, 0, 0]}>
          <ringGeometry args={[0.18, 0.24, 24]} />
        </mesh>
      </group>
      {/* edge server */}
      <group ref={set(1)}>
        <mesh material={mats.body}>
          <boxGeometry args={[1.8, 0.7, 1.3]} />
        </mesh>
        {[-0.18, 0, 0.18].map((y) => (
          <mesh key={y} material={mats.green} position={[-0.2, y, 0.66]}>
            <planeGeometry args={[1.1, 0.05]} />
          </mesh>
        ))}
        <mesh material={mats.yellow} position={[0.7, 0.2, 0.66]}>
          <circleGeometry args={[0.06, 12]} />
        </mesh>
      </group>
      {/* cloud */}
      <group ref={set(2)}>
        {[
          [0, 0, 0, 0.55],
          [-0.55, -0.12, 0.05, 0.4],
          [0.55, -0.1, 0, 0.42],
          [0.25, 0.3, -0.1, 0.38],
        ].map(([x, y, z, r], i) => (
          <mesh key={i} material={mats.cloud} position={[x, y, z]}>
            <sphereGeometry args={[r, 24, 16]} />
          </mesh>
        ))}
      </group>
      {/* referee device: wrist band + screen */}
      <group ref={set(3)}>
        <mesh material={mats.band} rotation={[Math.PI / 2, 0, 0]}>
          <torusGeometry args={[0.55, 0.16, 12, 40]} />
        </mesh>
        <mesh material={mats.dark} position={[0, 0, 0.62]}>
          <boxGeometry args={[0.75, 0.5, 0.14]} />
        </mesh>
        <mesh position={[0, 0, 0.7]}>
          <planeGeometry args={[0.62, 0.38]} />
          <meshBasicMaterial color="#FF4D4D" />
        </mesh>
      </group>
      {[0, 1, 2, 3].map((i) => (
        <mesh key={i} ref={(m) => { if (m) halos.current[i] = m; }} material={mats.halo}>
          <ringGeometry args={[1.25, 1.32, 48]} />
        </mesh>
      ))}
      <group ref={lines}>
        {[0, 1, 2].map((i) => (
          <Line key={i} points={[EXPLODED[i], EXPLODED[i + 1]]} color="#2BD67B" lineWidth={1.5} dashed dashSize={0.15} gapSize={0.12} transparent opacity={0.7} />
        ))}
      </group>
    </group>
  );
}

/* ------------------------------------------------------------------ */
/* Reaction library card                                               */
/* ------------------------------------------------------------------ */


export function ReactionCard({ index, hover, className }: { index: number; hover: MutableRefObject<boolean>; className?: string }) {
  return (
    <View className={className}>
      <PerspectiveCamera makeDefault position={[0, 0.05, 5.3]} fov={36} />
      <NightLights intensity={1.25} />
      <CardHead index={index} hover={hover} />
    </View>
  );
}

function CardHead({ index, hover }: { index: number; hover: MutableRefObject<boolean> }) {
  const item = LIBRARY[index];
  const st = useRef({ k: 0, expr: EXPR.neutral, mesh: { on: 0.25, color: '#2BD67B', highlight: [] as Region[] } as MeshState }).current;
  const g = useRef<THREE.Group>(null!);
  useFrame(({ clock }, dt) => {
    st.k += ((hover.current ? 1 : 0) - st.k) * Math.min(1, dt * 5);
    st.expr = mixExpr(EXPR.neutral, item.expr, st.k);
    st.mesh.on = 0.25 + st.k * 0.7;
    st.mesh.highlight = st.k > 0.3 ? item.regions : [];
    g.current.rotation.y = Math.sin(clock.elapsedTime * 0.5 + index) * 0.25 * (1 - st.k);
  });
  return (
    <group ref={g}>
      <Head expr={() => st.expr} mesh={() => st.mesh} skin={item.skin} hair={item.hair} hairStyle={item.style} />
    </group>
  );
}
