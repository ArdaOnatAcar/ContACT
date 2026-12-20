'use client';
import { useEffect, useMemo, useRef, type ReactNode } from 'react';
import { useFrame, useLoader, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { asset } from '@/lib/asset';
import { PEOPLE, type PersonId } from '@/lib/people';
import type { Outfit, Pose } from './Character';
import { hemmed, studioMap, trimFor } from './RealHead';

type V3 = [number, number, number];
type Rig = { bones: string[]; joints: Record<string, V3>; neck: V3; unit: number; chest: [number, number] };
const PARENT: Record<string, string> = { foreL: 'armL', foreR: 'armR', shinL: 'legL', shinR: 'legR' };
const v3 = (a: V3) => new THREE.Vector3(...a);

/** Bend an arm so that the wrist reaches `target` (two-bone IK), blended in by `k`. */
function reachFor(arm: THREE.Bone, fore: THREE.Bone, rest: { s: THREE.Vector3; e: THREE.Vector3; h: THREE.Vector3 }, target: THREE.Vector3, pole: THREE.Vector3, k: number) {
  if (k < 0.001) return;
  const up = rest.e.clone().sub(rest.s);
  const lo = rest.h.clone().sub(rest.e);
  const [a, b] = [up.length(), lo.length()];
  const dir = target.clone().sub(rest.s);
  const d = Math.min(dir.length(), (a + b) * 0.995);
  dir.normalize();
  const along = (a * a - b * b + d * d) / (2 * d);
  const off = Math.sqrt(Math.max(0, a * a - along * along));
  const side = pole.clone().addScaledVector(dir, -pole.dot(dir)).normalize();
  const elbow = rest.s.clone().addScaledVector(dir, along).addScaledVector(side, off);
  const wrist = rest.s.clone().addScaledVector(dir, d);
  const qa = new THREE.Quaternion().setFromUnitVectors(up.normalize(), elbow.clone().sub(rest.s).normalize());
  const qf = new THREE.Quaternion().setFromUnitVectors(lo.normalize(), wrist.sub(elbow).normalize());
  arm.quaternion.slerp(qa, k);
  fore.quaternion.slerp(qa.clone().invert().multiply(qf), k);
}

/** Kit colours: long-sleeved outfits colour the arms and legs as clothing. */
const LONG: Partial<Record<Outfit, boolean>> = { federation: true, league: true, broadcaster: true };

export default function RealBody({
  person,
  outfit,
  colors,
  pose,
  screen,
  card,
  children,
}: {
  person: PersonId;
  outfit: Outfit;
  colors: { kit: string; shorts: string; socks: string };
  pose: () => Pose;
  screen?: () => string;
  card?: string;
  children?: ReactNode;
}) {
  const gl = useThree((s) => s.gl);
  const female = person === 'ada';
  const [body, headGltf] = useLoader(GLTFLoader, [asset(`/heads/body-${female ? 'f' : 'm'}.glb`), asset(`/heads/${person}.glb`)]);
  const p = PEOPLE[person];

  const rig = useMemo(() => {
    const first = body.scene.getObjectByName('shirt')!;
    const info = first.userData as Rig;
    const j = info.joints;
    const bones = info.bones.map((name) => Object.assign(new THREE.Bone(), { name }));
    const by = Object.fromEntries(bones.map((b) => [b.name, b])) as Record<string, THREE.Bone>;
    bones.slice(1).forEach((b) => {
      const par = PARENT[b.name];
      b.position.copy(v3(j[b.name]));
      if (par) b.position.sub(v3(j[par]));
      (par ? by[par] : by.root).add(b);
    });
    by.root.updateMatrixWorld(true);
    const skeleton = new THREE.Skeleton(bones);
    const cloth = (color: string, roughness = 0.82) =>
      new THREE.MeshStandardMaterial({ color, roughness, side: THREE.DoubleSide, envMap: studioMap(gl), envMapIntensity: 0.25 });
    const skin = new THREE.MeshStandardMaterial({ color: p.tone, roughness: 0.55, envMap: studioMap(gl), envMapIntensity: 0.45 });
    const long = LONG[outfit];
    const mats: Record<string, THREE.Material> = {
      shirt: hemmed(cloth(colors.kit), long ? colors.kit : trimFor(colors.kit)),
      arms: long ? cloth(colors.kit) : skin,
      shorts: hemmed(cloth(colors.shorts), long ? colors.shorts : trimFor(colors.shorts), 0.12),
      legs: long ? cloth(colors.shorts) : skin,
      socks: hemmed(cloth(colors.socks, 0.9), long ? colors.socks : trimFor(colors.socks), 0.35),
      hands: skin,
      boots: cloth('#15181f', 0.45),
    };
    const group = new THREE.Group();
    group.add(by.root);
    body.scene.children.forEach((o) => {
      const src = o as THREE.Mesh;
      const m = new THREE.SkinnedMesh(src.geometry, mats[src.name]);
      m.bind(skeleton, new THREE.Matrix4());
      m.frustumCulled = false;
      group.add(m);
    });
    const head = headGltf.scene.getObjectByName('skin')!.userData as { neck: V3; unit: number };
    const scale = info.unit / head.unit;
    const headAt = v3(info.neck).addScaledVector(v3(head.neck), -scale);
    const rest = (s: 'L' | 'R') => ({ s: v3(j[`arm${s}`]), e: v3(j[`fore${s}`]), h: v3(j[`hand${s}`]) });
    return { group, by, mats, scale, headAt, info, L: rest('L'), R: rest('R') };
  }, [body, headGltf, outfit, colors.kit, colors.shorts, colors.socks, p.tone, gl]);
  useEffect(() => () => Object.values(rig.mats).forEach((m) => m.dispose()), [rig]);

  // things worn on the arms follow the forearm bones
  const props = useMemo(() => {
    const dark = new THREE.MeshStandardMaterial({ color: '#0E1116', roughness: 0.3 });
    const metal = new THREE.MeshStandardMaterial({ color: '#C9CED8', metalness: 0.6, roughness: 0.25 });
    const glow = new THREE.MeshBasicMaterial({ color: '#2BD67B' });
    const g = { l: new THREE.Group(), r: new THREE.Group(), glow };
    const len = rig.L.h.clone().sub(rig.L.e);
    const down = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, -1, 0), len.clone().normalize());
    g.l.position.copy(len);
    g.l.quaternion.copy(down);
    g.r.position.copy(rig.R.h).sub(rig.R.e);
    if (outfit === 'referee') {
      const band = new THREE.Mesh(new THREE.CylinderGeometry(0.056, 0.052, 0.06, 20), dark);
      band.position.y = 0.06;
      const face = new THREE.Mesh(new THREE.BoxGeometry(0.1, 0.12, 0.025), dark);
      face.position.set(0.02, 0.06, 0.058);
      const scr = new THREE.Mesh(new THREE.PlaneGeometry(0.084, 0.1), glow);
      scr.position.set(0.02, 0.06, 0.072);
      g.l.add(band, face, scr);
      const whistle = new THREE.Mesh(new THREE.CapsuleGeometry(0.018, 0.05, 4, 10), metal);
      whistle.position.set(0.02, -0.12, 0.05);
      g.r.add(whistle);
    }
    if (card) {
      const c = new THREE.Mesh(
        new THREE.BoxGeometry(0.15, 0.21, 0.006),
        new THREE.MeshStandardMaterial({ color: card, emissive: card, emissiveIntensity: 0.45, roughness: 0.4 }),
      );
      c.position.set(0, -0.27, 0.03);
      g.l.add(c);
    }
    return g;
  }, [rig, outfit, card]);
  useEffect(() => {
    rig.by.foreL.add(props.l);
    rig.by.foreR.add(props.r);
    return () => {
      rig.by.foreL.remove(props.l);
      rig.by.foreR.remove(props.r);
    };
  }, [rig, props]);

  const fallG = useRef<THREE.Group>(null!);
  const bodyG = useRef<THREE.Group>(null!);
  const aim = useMemo(() => {
    const mouth = rig.headAt.clone().add(new THREE.Vector3(0, -0.48, 1.02).multiplyScalar(rig.scale));
    const [cy, cz] = rig.info.chest;
    return {
      whistle: mouth.clone().add(new THREE.Vector3(-0.15, -0.2, 0.1)),
      face: mouth.clone().add(new THREE.Vector3(0.16, 0.0, 0.02)),
      watch: new THREE.Vector3(0.06, cy + 0.02, cz + 0.27),
      out: new THREE.Vector3(1, -0.7, 0),
      outR: new THREE.Vector3(-1, -0.6, 0),
    };
  }, [rig]);

  useFrame(() => {
    const q = pose();
    const run = q.run ?? 0;
    const ph = q.phase ?? 0;
    const fall = q.fall ?? 0;
    const up = q.armsUp ?? 0;
    const wave = q.wave ?? 0;
    const b = rig.by;
    const swing = Math.sin(ph) * 0.85 * run;
    const stand = 1 - fall;
    fallG.current.rotation.x = (-fall * Math.PI) / 2;
    fallG.current.position.y = fall * 0.22;
    bodyG.current.position.y = Math.abs(Math.cos(ph)) * 0.07 * run;
    bodyG.current.rotation.x = run * 0.2;
    // legs: the trailing leg folds at the knee; a fallen player draws one knee up
    b.legL.rotation.set(swing * stand - run * 0.15 - fall * 0.95, 0, 0.04 + fall * 0.1);
    b.legR.rotation.set(-swing * stand - run * 0.15 - fall * 0.2, 0, -0.04 - fall * 0.12);
    b.shinL.rotation.x = (0.35 + 0.9 * Math.max(0, Math.cos(ph))) * run * stand + fall * 1.5;
    b.shinR.rotation.x = (0.35 + 0.9 * Math.max(0, -Math.cos(ph))) * run * stand + fall * 0.35;
    // arms
    b.armL.rotation.set(-swing * 0.9, 0, 0.04 + up * 1.35 + wave * 2.1);
    b.armR.rotation.set(swing * 0.9, 0, -0.04 - up * 1.35);
    b.foreL.rotation.set(-0.12 - run * 1.35 - up * 0.5, 0, wave * (0.45 + Math.sin(performance.now() / 170) * 0.22));
    b.foreR.rotation.set(-0.12 - run * 1.35 - up * 0.5, 0, 0);
    reachFor(b.armL, b.foreL, rig.L, aim.face, aim.out, q.reach ?? 0);
    reachFor(b.armL, b.foreL, rig.L, aim.watch, aim.out, q.wrist ?? 0);
    reachFor(b.armR, b.foreR, rig.R, aim.whistle, aim.outR, q.whistle ?? 0);
    if (screen) props.glow.color.set(screen());
  });

  const [cy, cz] = rig.info.chest;
  return (
    <group ref={fallG}>
      <group ref={bodyG}>
        <primitive object={rig.group} />
        <group position={[0, cy, cz]}>
          <Badge outfit={outfit} />
        </group>
        <group position={rig.headAt} scale={rig.scale}>
          {children}
        </group>
      </group>
    </group>
  );
}

/** Small details on the chest that tell the roles apart. */
function Badge({ outfit }: { outfit: Outfit }) {
  if (outfit === 'federation')
    return (
      <mesh position={[0, -0.02, 0.004]} rotation={[-0.06, 0, 0]}>
        <planeGeometry args={[0.055, 0.42]} />
        <meshStandardMaterial color="#FFC93C" roughness={0.6} side={THREE.DoubleSide} />
      </mesh>
    );
  if (outfit === 'league')
    return (
      <group position={[0, -0.12, 0.02]}>
        <mesh>
          <boxGeometry args={[0.12, 0.16, 0.008]} />
          <meshStandardMaterial color="#F4F6FA" />
        </mesh>
        <mesh position={[0, 0.035, 0.005]}>
          <planeGeometry args={[0.09, 0.03]} />
          <meshBasicMaterial color="#2BD67B" />
        </mesh>
      </group>
    );
  if (outfit === 'broadcaster') return null;
  return (
    <mesh position={[0.12, 0.06, -0.004]} rotation={[-0.1, 0.22, 0]}>
      <planeGeometry args={[0.065, 0.075]} />
      <meshStandardMaterial color={outfit === 'referee' ? '#14161C' : '#F4F6FA'} side={THREE.DoubleSide} />
    </mesh>
  );
}
