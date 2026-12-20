'use client';
import { useEffect, useMemo, useRef } from 'react';
import { View, PerspectiveCamera } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { Athlete, type Outfit, type Pose } from './Character';
import { NightLights, StadiumLights, makeCourtTexture, type Sport } from './Stadium';
import { EXPR } from '@/lib/expressions';
import { ease } from '@/lib/math';

const LOOK: Record<string, { skin: string; hair: string; style: 'short' | 'curly' | 'bun' | 'buzz' }> = {
  federation: { skin: '#D99A70', hair: '#3A2A20', style: 'short' },
  league: { skin: '#F0C29E', hair: '#7A4B2A', style: 'bun' },
  club: { skin: '#8C5A3C', hair: '#0F0B08', style: 'curly' },
  broadcaster: { skin: '#E7B08A', hair: '#2B1D16', style: 'buzz' },
};

export default function SolutionsScene({ outfit, sport, className }: { outfit: Outfit; sport: Sport; className?: string }) {
  return (
    <View className={className}>
      <PerspectiveCamera makeDefault position={[0, 2.0, 8.4]} fov={34} onUpdate={(c) => c.lookAt(0, 1.5, 0)} />
      <NightLights intensity={1.2} />
      <StadiumLights radius={60} count={220} />
      <Court sport={sport} />
      <Character outfit={outfit} />
    </View>
  );
}

function Court({ sport }: { sport: Sport }) {
  const textures = useMemo(
    () => ({ football: makeCourtTexture('football'), basketball: makeCourtTexture('basketball'), handball: makeCourtTexture('handball') }),
    [],
  );
  const a = useRef<THREE.MeshStandardMaterial>(null!);
  const b = useRef<THREE.MeshStandardMaterial>(null!);
  const fade = useRef(1);
  const initial = useRef(sport).current;
  const group = useRef<THREE.Group>(null!);
  useEffect(() => {
    if (!a.current || !b.current || a.current.map === textures[sport]) return;
    b.current.map = a.current.map;
    b.current.needsUpdate = true;
    a.current.map = textures[sport];
    a.current.needsUpdate = true;
    fade.current = 0;
  }, [sport, textures]);
  useFrame((_, dt) => {
    fade.current = Math.min(1, fade.current + dt * 1.6);
    const f = ease(fade.current);
    a.current.opacity = f;
    // a little "flip" of the floor while it morphs
    group.current.rotation.y = (1 - f) * 0.5;
    group.current.scale.setScalar(0.92 + 0.08 * f);
  });
  return (
    <group ref={group} position={[0, 0, -6]}>
      <mesh rotation={[-Math.PI / 2, 0, 0]}>
        <planeGeometry args={[52, 34]} />
        <meshStandardMaterial ref={b} map={textures[initial]} roughness={0.9} />
      </mesh>
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, 0.01, 0]}>
        <planeGeometry args={[52, 34]} />
        <meshStandardMaterial ref={a} map={textures[initial]} roughness={0.9} transparent />
      </mesh>
    </group>
  );
}

function Character({ outfit }: { outfit: Outfit }) {
  const g = useRef<THREE.Group>(null!);
  const spin = useRef(1);
  const pose = useRef<Pose>({ wave: 0 }).current;
  useEffect(() => {
    spin.current = 0;
  }, [outfit]);
  useFrame(({ clock }, dt) => {
    spin.current = Math.min(1, spin.current + dt * 1.8);
    g.current.rotation.y = -0.35 + (1 - ease(spin.current)) * Math.PI * 2 + Math.sin(clock.elapsedTime * 0.6) * 0.08;
    pose.wave = spin.current > 0.85 ? Math.max(0, Math.sin(clock.elapsedTime * 0.7)) * 0.9 : 0;
  });
  const l = LOOK[outfit] ?? LOOK.club;
  return (
    <group ref={g}>
      <Athlete key={outfit} outfit={outfit} skin={l.skin} hair={l.hair} hairStyle={l.style} expr={EXPR.friendly} pose={pose} />
    </group>
  );
}
