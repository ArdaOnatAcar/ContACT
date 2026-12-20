'use client';
import { useRef } from 'react';
import { View, PerspectiveCamera } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { Head } from './Character';
import { NightLights } from './Stadium';
import { EXPR } from '@/lib/expressions';

const LOOKS = [
  { skin: '#E7B08A', hair: '#2B1D16', style: 'short' as const },
  { skin: '#B9805A', hair: '#16100C', style: 'curly' as const },
  { skin: '#F0C29E', hair: '#7A4B2A', style: 'buzz' as const },
  { skin: '#E9B896', hair: '#3B2418', style: 'bun' as const },
];

export default function TeamHead({ index, className }: { index: number; className?: string }) {
  const l = LOOKS[index % LOOKS.length];
  return (
    <View className={className}>
      <PerspectiveCamera makeDefault position={[0, 0, 4.9]} fov={36} />
      <NightLights intensity={1.25} />
      <Bob index={index}>
        <Head expr={EXPR.friendly} mesh={{ on: 0.25 }} skin={l.skin} hair={l.hair} hairStyle={l.style} />
      </Bob>
    </View>
  );
}

function Bob({ index, children }: { index: number; children: React.ReactNode }) {
  const g = useRef<THREE.Group>(null!);
  useFrame(({ clock }) => {
    g.current.rotation.y = Math.sin(clock.elapsedTime * 0.6 + index * 1.3) * 0.3;
    g.current.position.y = Math.sin(clock.elapsedTime * 1.1 + index) * 0.05;
  });
  return <group ref={g}>{children}</group>;
}
