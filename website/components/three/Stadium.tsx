'use client';
import { useMemo } from 'react';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { getDotTexture } from './Character';

export type Sport = 'football' | 'basketball' | 'handball';

/** Pitch / court texture drawn on a canvas (1 px = 0.1 m on a 105 x 68 area). */
export function makeCourtTexture(sport: Sport) {
  const W = 1050;
  const H = 680;
  const c = document.createElement('canvas');
  c.width = W;
  c.height = H;
  const g = c.getContext('2d')!;
  const line = (w = 3) => {
    g.lineWidth = w;
    g.strokeStyle = 'rgba(235,245,240,0.85)';
  };
  if (sport === 'football') {
    for (let i = 0; i < 14; i++) {
      g.fillStyle = i % 2 ? '#0F3B2A' : '#124630';
      g.fillRect((i * W) / 14, 0, W / 14 + 1, H);
    }
    line(3);
    const m = 6;
    g.strokeRect(m, m, W - 2 * m, H - 2 * m);
    g.beginPath();
    g.moveTo(W / 2, m);
    g.lineTo(W / 2, H - m);
    g.stroke();
    g.beginPath();
    g.arc(W / 2, H / 2, 91.5, 0, Math.PI * 2);
    g.stroke();
    for (const side of [0, 1]) {
      const x0 = side ? W - m : m;
      const dir = side ? -1 : 1;
      g.strokeRect(Math.min(x0, x0 + dir * 165), H / 2 - 201.6, 165, 403.2);
      g.strokeRect(Math.min(x0, x0 + dir * 55), H / 2 - 91.6, 55, 183.2);
      g.beginPath();
      g.arc(x0 + dir * 110, H / 2, 91.5, side ? Math.PI - 0.93 : -0.93, side ? Math.PI + 0.93 : 0.93);
      g.stroke();
      g.fillStyle = 'rgba(235,245,240,0.85)';
      g.beginPath();
      g.arc(x0 + dir * 110, H / 2, 4, 0, Math.PI * 2);
      g.fill();
    }
  } else {
    // surround
    g.fillStyle = sport === 'basketball' ? '#2A1A12' : '#0F1E3D';
    g.fillRect(0, 0, W, H);
    const cw = sport === 'basketball' ? 280 * 2.4 : 400 * 1.9;
    const ch = sport === 'basketball' ? 150 * 2.4 : 200 * 1.9;
    const x = (W - cw) / 2;
    const y = (H - ch) / 2;
    if (sport === 'basketball') {
      for (let i = 0; i < 24; i++) {
        g.fillStyle = i % 2 ? '#B9783E' : '#C2834A';
        g.fillRect(x + (i * cw) / 24, y, cw / 24 + 1, ch);
      }
    } else {
      g.fillStyle = '#1F5FB8';
      g.fillRect(x, y, cw, ch);
    }
    line(4);
    g.strokeRect(x, y, cw, ch);
    g.beginPath();
    g.moveTo(W / 2, y);
    g.lineTo(W / 2, y + ch);
    g.stroke();
    g.beginPath();
    g.arc(W / 2, H / 2, sport === 'basketball' ? 43 : 30, 0, Math.PI * 2);
    g.stroke();
    for (const side of [0, 1]) {
      const x0 = side ? x + cw : x;
      const dir = side ? -1 : 1;
      if (sport === 'basketball') {
        g.fillStyle = 'rgba(255,201,60,0.35)';
        g.fillRect(Math.min(x0, x0 + dir * 139), H / 2 - 59, 139, 118);
        g.strokeRect(Math.min(x0, x0 + dir * 139), H / 2 - 59, 139, 118);
        g.beginPath();
        g.arc(x0 + dir * 38, H / 2, 162, side ? Math.PI / 2 : -Math.PI / 2, side ? (Math.PI * 3) / 2 : Math.PI / 2);
        g.stroke();
      } else {
        g.fillStyle = 'rgba(255,201,60,0.4)';
        g.beginPath();
        g.arc(x0, H / 2, 114, side ? Math.PI / 2 : -Math.PI / 2, side ? (Math.PI * 3) / 2 : Math.PI / 2);
        g.fill();
        g.stroke();
        g.setLineDash([12, 10]);
        g.beginPath();
        g.arc(x0, H / 2, 171, side ? Math.PI / 2 : -Math.PI / 2, side ? (Math.PI * 3) / 2 : Math.PI / 2);
        g.stroke();
        g.setLineDash([]);
      }
    }
  }
  const tex = new THREE.CanvasTexture(c);
  tex.colorSpace = THREE.SRGBColorSpace;
  tex.anisotropy = 8;
  return tex;
}

export function Pitch({ sport = 'football', opacity = 1 }: { sport?: Sport; opacity?: number }) {
  const tex = useMemo(() => makeCourtTexture(sport), [sport]);
  return (
    <group>
      <mesh rotation={[-Math.PI / 2, 0, 0]} receiveShadow>
        <planeGeometry args={[105, 68]} />
        <meshStandardMaterial map={tex} roughness={0.95} transparent={opacity < 1} opacity={opacity} />
      </mesh>
      {/* run-off area */}
      <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, -0.02, 0]}>
        <planeGeometry args={[140, 100]} />
        <meshStandardMaterial color="#0A2419" roughness={1} />
      </mesh>
      {sport === 'football' && (
        <>
          <Goal x={-52.5} />
          <Goal x={52.5} flip />
        </>
      )}
    </group>
  );
}

function Goal({ x, flip }: { x: number; flip?: boolean }) {
  const s = flip ? -1 : 1;
  return (
    <group position={[x, 0, 0]}>
      {[-3.66, 3.66].map((z) => (
        <mesh key={z} position={[0, 1.22, z]}>
          <cylinderGeometry args={[0.07, 0.07, 2.44, 10]} />
          <meshStandardMaterial color="#F4F6FA" />
        </mesh>
      ))}
      <mesh position={[0, 2.44, 0]} rotation={[Math.PI / 2, 0, 0]}>
        <cylinderGeometry args={[0.07, 0.07, 7.32, 10]} />
        <meshStandardMaterial color="#F4F6FA" />
      </mesh>
      <mesh position={[-s * 1, 1.22, 0]} rotation={[0, Math.PI / 2, 0]}>
        <planeGeometry args={[7.32, 2.44]} />
        <meshStandardMaterial color="#cfd8e3" transparent opacity={0.12} side={THREE.DoubleSide} />
      </mesh>
    </group>
  );
}

/** Blurred night-stadium lights: soft additive sprites around the pitch. */
export function StadiumLights({ radius = 95, count = 340 }: { radius?: number; count?: number }) {
  const { geo, mat } = useMemo(() => {
    const pos: number[] = [];
    const col: number[] = [];
    const palette = ['#FFF4D6', '#FFE3A1', '#CFE8FF', '#2BD67B', '#FFC93C'];
    const rnd = mulberry(7);
    for (let i = 0; i < count; i++) {
      const a = rnd() * Math.PI * 2;
      const r = radius * (0.85 + rnd() * 0.35);
      const y = 6 + rnd() * 26;
      pos.push(Math.cos(a) * r * 1.25, y, Math.sin(a) * r);
      const c = new THREE.Color(palette[Math.floor(rnd() * (rnd() < 0.8 ? 3 : 5))]);
      c.multiplyScalar(0.35 + rnd() * 0.65);
      col.push(c.r, c.g, c.b);
    }
    // floodlight banks
    for (const [x, z] of [
      [-70, -55],
      [70, -55],
      [-70, 55],
      [70, 55],
    ]) {
      for (let k = 0; k < 12; k++) {
        pos.push(x + (k % 4) * 1.6 - 2.4, 40 + Math.floor(k / 4) * 1.6, z);
        col.push(1, 0.98, 0.9);
      }
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
    geo.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    const mat = new THREE.PointsMaterial({
      size: 9,
      map: getDotTexture(),
      vertexColors: true,
      transparent: true,
      opacity: 0.55,
      depthWrite: false,
      blending: THREE.AdditiveBlending,
      sizeAttenuation: true,
    });
    return { geo, mat };
  }, [radius, count]);
  useFrame(({ clock }) => {
    mat.opacity = 0.5 + Math.sin(clock.elapsedTime * 0.6) * 0.05;
  });
  return (
    <group>
      <points geometry={geo} material={mat} />
      {/* dark stands so the lights sit "in" a bowl */}
      <mesh position={[0, 10, 0]} scale={[1.25, 1, 1]}>
        <cylinderGeometry args={[radius * 0.78, radius * 0.7, 22, 64, 1, true]} />
        <meshBasicMaterial color="#0A1020" side={THREE.BackSide} transparent opacity={0.85} />
      </mesh>
    </group>
  );
}

export function NightLights({ intensity = 1 }: { intensity?: number }) {
  return (
    <>
      <hemisphereLight args={['#B8D4FF', '#0B1220', 0.55 * intensity]} />
      <directionalLight position={[-30, 45, 25]} intensity={1.6 * intensity} color="#FFF1D6" />
      <directionalLight position={[35, 25, -20]} intensity={0.55 * intensity} color="#7FB8FF" />
      <ambientLight intensity={0.18 * intensity} />
    </>
  );
}

/** Small deterministic RNG. */
export function mulberry(seed: number) {
  return () => {
    seed |= 0;
    seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
