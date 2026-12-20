'use client';
import { useMemo, useRef, type MutableRefObject } from 'react';
import { View, PerspectiveCamera, Line } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { Athlete, Head } from './Character';
import { NightLights, Pitch, StadiumLights } from './Stadium';
import { CAMERAS, toWorld, type CamId } from '@/lib/cameras';
import { EXPR, INCIDENT_KEYS, incidentScore, riskColor, sampleExpr } from '@/lib/expressions';
import { clamp, ease, lerp, seg } from '@/lib/math';

const B_POS = new THREE.Vector3(-40.6, 0, 2.6);
const A_POS = new THREE.Vector3(-42.2, 0, 1.0);
const REF_POS = new THREE.Vector3(-26, 0, -6);
const INCIDENT = new THREE.Vector3(-41.3, 1.1, 1.8);
const S = 0.69;

function CamRig({ position, target, height, tilt }: { position: [number, number, number]; target: THREE.Vector3; height: number; tilt: number }) {
  const yaw = Math.atan2(target.x - position[0], target.z - position[2]);
  return (
    <group position={position}>
      <mesh position={[0, height / 2, 0]}>
        <cylinderGeometry args={[0.15, 0.2, height, 8]} />
        <meshStandardMaterial color="#2A3348" />
      </mesh>
      <group position={[0, height + 0.5, 0]} rotation={[-THREE.MathUtils.degToRad(tilt), yaw, 0, 'YXZ']}>
        <mesh>
          <boxGeometry args={[1.1, 0.8, 1.8]} />
          <meshStandardMaterial color="#1B2232" roughness={0.4} />
        </mesh>
        <mesh position={[0, 0, 1.0]} rotation={[Math.PI / 2, 0, 0]}>
          <cylinderGeometry args={[0.35, 0.4, 0.4, 16]} />
          <meshStandardMaterial color="#0B0F18" />
        </mesh>
        <mesh position={[0.35, 0.3, 0.92]}>
          <sphereGeometry args={[0.1, 8, 8]} />
          <meshBasicMaterial color="#2BD67B" />
        </mesh>
      </group>
    </group>
  );
}

function Match({ bExpr, bMesh, refPose, hideCam }: { hideCam?: CamId; bExpr?: () => import('@/lib/expressions').Expr; bMesh?: () => import('./Character').MeshState; refPose?: () => import('./Character').Pose }) {
  const refYaw = Math.atan2(INCIDENT.x - REF_POS.x, INCIDENT.z - REF_POS.z);
  return (
    <>
      <NightLights />
      <StadiumLights />
      <Pitch />
      {CAMERAS.filter((c) => c.id !== 'R' && c.id !== hideCam).map((c) => {
        const [x, z] = toWorld(c.x, c.y);
        return <CamRig key={c.id} position={[x, 0, z]} target={INCIDENT} height={c.height} tilt={c.tilt} />;
      })}
      <group position={B_POS} rotation={[0, 0.5, 0]} scale={S}>
        <Athlete kit="#2F6BFF" expr={bExpr ?? EXPR.focus} mesh={bMesh} pose={{ armsUp: 0.15 }} />
      </group>
      <group position={A_POS} rotation={[0, 2.2, 0]} scale={S}>
        <Athlete kit="#F4F6FA" shorts="#1B2130" socks="#F4F6FA" person="malik" expr={EXPR.focus} pose={{ armsUp: 0.3 }} />
      </group>
      <group visible={hideCam !== 'R'} position={REF_POS} rotation={[0, refYaw, 0]} scale={S}>
        <Athlete outfit="referee" person="marco" expr={EXPR.focus} pose={refPose} />
      </group>
    </>
  );
}

/* ------------------------------------------------------------------ */
/* Sample frame from the selected camera                               */
/* ------------------------------------------------------------------ */

export function CameraFrame({ selected, className }: { selected: CamId; className?: string }) {
  return (
    <View className={className}>
      <FrameInner selected={selected} />
    </View>
  );
}

function FrameInner({ selected }: { selected: CamId }) {
  const cam = useRef<THREE.PerspectiveCamera>(null!);
  const look = useRef(new THREE.Vector3(-30, 0, 0));
  const tgtPos = useMemo(() => new THREE.Vector3(), []);
  const tgtLook = useMemo(() => new THREE.Vector3(), []);
  useFrame((_, dt) => {
    const c = CAMERAS.find((k) => k.id === selected)!;
    const [x, z] = toWorld(c.x, c.y);
    const [ax, az] = toWorld(c.aimX, c.aimY);
    if (c.id === 'R') {
      tgtPos.set(REF_POS.x, 1.75, REF_POS.z);
      tgtLook.set(INCIDENT.x, 1.2, INCIDENT.z);
    } else {
      tgtPos.set(x, c.height + 0.6, z);
      const rise = Math.hypot(ax - x, az - z) * Math.tan(THREE.MathUtils.degToRad(c.tilt));
      tgtLook.set(ax, tgtPos.y + rise, az);
    }
    const k = 1 - Math.pow(0.002, dt);
    cam.current.position.lerp(tgtPos, k);
    look.current.lerp(tgtLook, k);
    cam.current.lookAt(look.current);
    const fov = THREE.MathUtils.lerp(cam.current.fov, c.id === 'R' ? 26 : 36, k);
    if (Math.abs(fov - cam.current.fov) > 0.01) {
      cam.current.fov = fov;
      cam.current.updateProjectionMatrix();
    }
  });
  return (
    <>
      <PerspectiveCamera ref={cam} makeDefault fov={46} near={0.1} far={400} position={[-30, 20, 40]} />
      {/* hide the selected camera's own model, otherwise it blocks its view */}
      <Match hideCam={selected} />
    </>
  );
}

/* ------------------------------------------------------------------ */
/* Pinned steps: Capture → Detect → Read → Signal                      */
/* ------------------------------------------------------------------ */

export function StepsScene({ progress, className }: { progress: MutableRefObject<number>; className?: string }) {
  return (
    <View className={className}>
      <StepsInner progress={progress} />
    </View>
  );
}

type K = { pos: THREE.Vector3; look: THREE.Vector3 };

function StepsInner({ progress }: { progress: MutableRefObject<number> }) {
  const cam = useRef<THREE.PerspectiveCamera>(null!);
  const beams = useRef<THREE.Group>(null!);
  const boxes = useRef<THREE.Group>(null!);
  const signal = useRef<THREE.Group>(null!);
  const pulses = useRef<THREE.Mesh[]>([]);
  const st = useRef({ expr: EXPR.focus, mesh: { on: 0, color: '#2BD67B' }, ref: { wrist: 0 } }).current;
  const headWorld = useMemo(() => {
    // B's head: body scale S, eyes at 2.5 → ~1.7 m; facing yaw 0.5
    return new THREE.Vector3(B_POS.x, 2.5 * S, B_POS.z);
  }, []);
  const faceDir = useMemo(() => new THREE.Vector3(Math.sin(0.5), 0, Math.cos(0.5)), []);
  const keys = useMemo<[number, K][]>(() => {
    const k0 = { pos: new THREE.Vector3(-8, 52, 66), look: new THREE.Vector3(-6, 0, 2) };
    const k1 = { pos: new THREE.Vector3(-36.4, 3.2, 8.6), look: new THREE.Vector3(-41, 0.95, 1.8) };
    const k2 = { pos: headWorld.clone().add(faceDir.clone().multiplyScalar(0.62)).add(new THREE.Vector3(-0.09, 0.01, 0)), look: headWorld.clone().add(new THREE.Vector3(0.06, -0.01, 0)) };
    const k3 = { pos: new THREE.Vector3(-30, 11, 22), look: new THREE.Vector3(-33, 1, -1) };
    return [
      [0, k0], [0.17, k0], [0.3, k1], [0.42, k1], [0.55, k2], [0.67, k2], [0.8, k3], [1, k3],
    ];
  }, [headWorld, faceDir]);

  const curves = useMemo(() => {
    const ref = REF_POS.clone().add(new THREE.Vector3(0, 1.2, 0));
    const varPos = new THREE.Vector3(-24, 5.5, -14);
    return [
      new THREE.QuadraticBezierCurve3(INCIDENT.clone(), new THREE.Vector3(-34, 7, -2), ref),
      new THREE.QuadraticBezierCurve3(INCIDENT.clone(), new THREE.Vector3(-34, 10, -9), varPos),
    ];
  }, []);
  const camPositions = useMemo(
    () => CAMERAS.filter((c) => c.id !== 'R').map((c) => {
      const [x, z] = toWorld(c.x, c.y);
      return new THREE.Vector3(x, c.height + 0.5, z);
    }),
    [],
  );

  useFrame(({ clock }) => {
    const p = progress.current;
    let i = 1;
    while (i < keys.length - 1 && p > keys[i][0]) i++;
    const [t0, a] = keys[i - 1];
    const [t1, b] = keys[i];
    const u = ease(clamp((p - t0) / (t1 - t0 || 1)));
    cam.current.position.lerpVectors(a.pos, b.pos, u);
    cam.current.lookAt(new THREE.Vector3().lerpVectors(a.look, b.look, u));

    const w0 = 1 - seg(p, 0.2, 0.3);
    const w1 = seg(p, 0.27, 0.32) * (1 - seg(p, 0.48, 0.54));
    const w2 = seg(p, 0.5, 0.56) * (1 - seg(p, 0.72, 0.78));
    const w3 = seg(p, 0.76, 0.82);
    beams.current.visible = w0 > 0.01;
    beams.current.children.forEach((l) => {
      const m = (l as THREE.Mesh).material as THREE.Material & { opacity: number };
      m.opacity = w0 * (0.45 + 0.35 * Math.sin(clock.elapsedTime * 3));
    });
    boxes.current.visible = w1 > 0.01;
    boxes.current.scale.setScalar(0.85 + 0.15 * w1);
    boxes.current.children.forEach((l) => (((l as THREE.LineSegments).material as THREE.LineBasicMaterial).opacity = w1));
    const fm = seg(p, 0.52, 0.68);
    st.expr = sampleExpr([[0, EXPR.focus], [0.4, EXPR.delayed], [1, EXPR.simulation]], fm);
    st.mesh.on = w2 + w1 * 0.3;
    st.mesh.color = riskColor(0.2 + fm * 0.7);
    signal.current.visible = w3 > 0.01;
    pulses.current.forEach((m, k) => {
      const c = curves[k % 2];
      const ph = (clock.elapsedTime * 0.6 + k * 0.33) % 1;
      c.getPoint(ph, m.position);
      (m.material as THREE.MeshBasicMaterial).opacity = w3;
    });
    st.ref.wrist = w3;
  });

  const boxEdges = useMemo(() => new THREE.EdgesGeometry(new THREE.BoxGeometry(1, 1, 1)), []);
  return (
    <>
      <PerspectiveCamera ref={cam} makeDefault fov={40} near={0.1} far={500} />
      <Match bExpr={() => st.expr} bMesh={() => st.mesh} refPose={() => st.ref} />
      <group ref={beams}>
        {camPositions.map((p, k) => (
          <Line key={k} points={[p, INCIDENT]} color="#2BD67B" lineWidth={1.5} transparent opacity={0.6} />
        ))}
      </group>
      <group ref={boxes} position={[0, 0, 0]}>
        {[
          [B_POS, 0.95, 1.95, '#2BD67B'],
          [A_POS, 0.95, 1.95, '#2BD67B'],
        ].map(([pos, w, h, col], k) => (
          <lineSegments key={k} geometry={boxEdges} position={[(pos as THREE.Vector3).x, (h as number) / 2, (pos as THREE.Vector3).z]} scale={[w as number, h as number, w as number]}>
            <lineBasicMaterial color={col as string} transparent />
          </lineSegments>
        ))}
        {[B_POS, A_POS].map((pos, k) => (
          <lineSegments key={`f${k}`} geometry={boxEdges} position={[pos.x, 2.5 * S, pos.z]} scale={[0.36, 0.36, 0.36]}>
            <lineBasicMaterial color="#FFC93C" transparent />
          </lineSegments>
        ))}
      </group>
      <group ref={signal}>
        {curves.map((c, k) => (
          <Line key={k} points={c.getPoints(30)} color={k ? '#FFC93C' : '#2BD67B'} lineWidth={1.5} transparent opacity={0.5} dashed dashSize={0.6} gapSize={0.4} />
        ))}
        {Array.from({ length: 6 }).map((_, k) => (
          <mesh key={k} ref={(m) => { if (m) pulses.current[k] = m; }}>
            <sphereGeometry args={[0.28, 12, 10]} />
            <meshBasicMaterial color={k % 2 ? '#FFC93C' : '#2BD67B'} transparent />
          </mesh>
        ))}
        {/* VAR monitor */}
        <group position={[-24, 5.5, -14]} rotation={[0, 0.5, 0]}>
          <mesh>
            <boxGeometry args={[4.2, 2.6, 0.2]} />
            <meshStandardMaterial color="#111827" />
          </mesh>
          <mesh position={[0, 0, 0.11]}>
            <planeGeometry args={[3.9, 2.3]} />
            <meshBasicMaterial color="#1a2a22" />
          </mesh>
          <mesh position={[-0.6, 0.2, 0.12]}>
            <planeGeometry args={[2.2, 0.35]} />
            <meshBasicMaterial color="#FF4D4D" />
          </mesh>
          <mesh position={[-0.9, -0.4, 0.12]}>
            <planeGeometry args={[1.6, 0.18]} />
            <meshBasicMaterial color="#2BD67B" />
          </mesh>
        </group>
      </group>
    </>
  );
}

/* ------------------------------------------------------------------ */
/* Sample incident: one head driven by the scrubber time               */
/* ------------------------------------------------------------------ */

export function IncidentHead({ time, className }: { time: MutableRefObject<number>; className?: string }) {
  return (
    <View className={className}>
      <PerspectiveCamera makeDefault position={[0, 0.1, 4.6]} fov={38} />
      <NightLights intensity={1.2} />
      <HeadByTime time={time} />
    </View>
  );
}

function HeadByTime({ time }: { time: MutableRefObject<number> }) {
  const st = useRef({ expr: EXPR.focus, mesh: { on: 0.9, color: '#2BD67B' } }).current;
  const g = useRef<THREE.Group>(null!);
  useFrame(({ clock }) => {
    st.expr = sampleExpr(INCIDENT_KEYS, time.current);
    st.mesh.color = riskColor(incidentScore(time.current));
    g.current.rotation.y = lerp(-0.25, 0.1, Math.sin(clock.elapsedTime * 0.3) * 0.5 + 0.5);
  });
  return (
    <group ref={g}>
      <Head expr={() => st.expr} mesh={() => st.mesh} person="deniz" kit="#2F6BFF" />
    </group>
  );
}
