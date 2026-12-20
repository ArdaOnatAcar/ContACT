'use client';
import { useMemo, useRef, type MutableRefObject } from 'react';
import { View, PerspectiveCamera } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import * as THREE from 'three';
import { Athlete, Head, type MeshState, type Pose } from './Character';
import { NightLights, Pitch, StadiumLights } from './Stadium';
import { EXPR, INCIDENT_KEYS, incidentScore, mixExpr, riskColor, sampleExpr, type Expr } from '@/lib/expressions';
import { clamp, ease, lerp, seg } from '@/lib/math';

/*
 * Scroll map of the home story (progress 0..1):
 *  0.00–0.05  hero head
 *  0.05–0.12  short fly-down to the pitch (kept short on purpose)
 *  0.12–0.32  incident, 00:00 → 00:04
 *  0.32–0.38  zoom to the fallen player's face
 *  0.38–0.60  face close-up, expression morph + landmark mesh
 *  0.60–0.65  move to the two scenarios
 *  0.65–0.80  genuine vs simulation wipe
 *  0.80–0.85  move to the referee
 *  0.85–1.00  referee checks the wrist, blows the whistle
 */
export const STORY = {
  heroOut: [0.02, 0.06],
  fly: [0.05, 0.12],
  incident: [0.12, 0.32],
  face: [0.38, 0.6],
  faceMorph: [0.39, 0.57],
  scenarios: [0.65, 0.8],
  referee: [0.85, 1],
} as const;

const HERO = new THREE.Vector3(-38, 19, 6);
const SCEN = new THREE.Vector3(-42, 15, 30);
const REF = new THREE.Vector3(-31, 0, -9);
const CONTACT = new THREE.Vector3(-41.2, 0, 2.2);
const B_START = new THREE.Vector3(-29.5, 0, 2.6);
const A_START = new THREE.Vector3(-45, 0, -7);
const SCALE = 0.75;

type Cam = { pos: THREE.Vector3; look: THREE.Vector3; up: THREE.Vector3; fov: number };

export default function HomeScene({
  progress,
  slider,
}: {
  progress: MutableRefObject<number>;
  slider: MutableRefObject<number>;
}) {
  return (
    <View className="absolute inset-0">
      <Scene progress={progress} slider={slider} />
    </View>
  );
}

function Scene({ progress, slider }: { progress: MutableRefObject<number>; slider: MutableRefObject<number> }) {
  const camRef = useRef<THREE.PerspectiveCamera>(null!);
  const heroG = useRef<THREE.Group>(null!);
  const bHead = useRef<THREE.Group>(null!);
  const aRoot = useRef<THREE.Group>(null!);
  const bRoot = useRef<THREE.Group>(null!);
  const scenG = useRef<THREE.Group>(null!);
  const burst = useRef<THREE.Mesh>(null!);

  const planeA = useMemo(() => new THREE.Plane(), []);
  const planeB = useMemo(() => new THREE.Plane(), []);
  const clipA = useMemo(() => [planeA], [planeA]);
  const clipB = useMemo(() => [planeB], [planeB]);

  const st = useRef({
    t: 0,
    aPose: {} as Pose,
    bPose: {} as Pose,
    refPose: {} as Pose,
    bExpr: EXPR.focus as Expr,
    refExpr: EXPR.focus as Expr,
    bMesh: { on: 0, color: '#2BD67B' } as MeshState,
    heroExpr: EXPR.friendly as Expr,
    wrist: '#2BD67B',
  }).current;

  const refYaw = Math.atan2(CONTACT.x - REF.x, CONTACT.z - REF.z);
  const refLeft = useMemo(() => new THREE.Vector3(Math.cos(refYaw), 0, -Math.sin(refYaw)), [refYaw]);
  const refFwd = useMemo(() => new THREE.Vector3(Math.sin(refYaw), 0, Math.cos(refYaw)), [refYaw]);

  const tmp = useMemo(
    () => ({ head: new THREE.Vector3(), a: new THREE.Vector3(), b: new THREE.Vector3(), v: new THREE.Vector3(), q: new THREE.Vector3(), r: new THREE.Vector3() }),
    [],
  );

  // Camera key frames ------------------------------------------------------
  const K = useMemo(() => {
    const k0: Cam = { pos: HERO.clone().add(new THREE.Vector3(0, 0.2, 6.6)), look: HERO.clone().add(new THREE.Vector3(-2.0, 0.1, 0)), up: new THREE.Vector3(0, 1, 0), fov: 38 };
    const k1: Cam = { pos: new THREE.Vector3(-34, 6.8, 15.5), look: new THREE.Vector3(-40.5, 0.6, 1), up: new THREE.Vector3(0, 1, 0), fov: 40 };
    const k1b: Cam = { pos: new THREE.Vector3(-35.5, 5.2, 12.5), look: new THREE.Vector3(-41.5, 0.5, 1.5), up: new THREE.Vector3(0, 1, 0), fov: 40 };
    const k3: Cam = { pos: SCEN.clone().add(new THREE.Vector3(0, 0, 4.8)), look: SCEN.clone(), up: new THREE.Vector3(0, 1, 0), fov: 38 };
    const refHead = REF.clone().add(new THREE.Vector3(0, 1.65, 0));
    const k4: Cam = {
      pos: refHead.clone().add(refFwd.clone().multiplyScalar(4.4)).add(refLeft.clone().multiplyScalar(0.4)).add(new THREE.Vector3(0, 0.2, 0)),
      look: refHead.clone().sub(refLeft.clone().multiplyScalar(1.05)).add(new THREE.Vector3(0, -0.35, 0)),
      up: new THREE.Vector3(0, 1, 0),
      fov: 38,
    };
    const k4b: Cam = { ...k4, pos: k4.pos.clone().add(refFwd.clone().multiplyScalar(-0.35)) };
    return { k0, k1, k1b, k3, k4, k4b };
  }, [refFwd, refLeft]);

  const faceCam = (): Cam => {
    const h = bHead.current ? bHead.current.getWorldPosition(tmp.head) : CONTACT;
    return {
      pos: h.clone().add(new THREE.Vector3(0, 2.75, 0)),
      look: h.clone().add(new THREE.Vector3(0, 0, 0.62)),
      up: new THREE.Vector3(1, 0, 0),
      fov: 40,
    };
  };

  const track = (p: number): [Cam, Cam, number] => {
    const f = faceCam();
    const list: [number, Cam][] = [
      [0, K.k0],
      [0.05, K.k0],
      [0.12, K.k1],
      [0.32, K.k1b],
      [0.38, f],
      [0.6, f],
      [0.65, K.k3],
      [0.8, K.k3],
      [0.85, K.k4],
      [1, K.k4b],
    ];
    for (let i = 1; i < list.length; i++) {
      if (p <= list[i][0]) {
        const u = (p - list[i - 1][0]) / (list[i][0] - list[i - 1][0] || 1);
        return [list[i - 1][1], list[i][1], ease(clamp(u))];
      }
    }
    return [K.k4b, K.k4b, 1];
  };

  useFrame(({ clock }) => {
    const p = progress.current;
    const time = clock.elapsedTime;

    // ---- incident timeline (seconds 0..4)
    const t = seg(p, STORY.incident[0] + 0.01, STORY.incident[1]) * 4;
    st.t = t;
    // attacker B (blue): runs towards goal (-x), contact at 1.6 s, falls 1.7–2.4 s
    const tb = Math.min(t, 1.6);
    const stumble = ease(seg(t, 1.6, 2.4));
    bRoot.current.position.set(lerp(B_START.x, CONTACT.x + 0.2, tb / 1.6) - stumble * 2.3, 0, lerp(B_START.z, CONTACT.z + 0.3, tb / 1.6));
    const fall = ease(seg(t, 1.7, 2.45));
    st.bPose.run = 1 - seg(t, 1.5, 1.9);
    st.bPose.phase = t * 11;
    st.bPose.fall = fall;
    st.bPose.armsUp = (seg(t, 1.8, 2.3) * 0.8 - seg(t, 2.6, 3.4) * 0.45) * (1 - seg(p, 0.32, 0.36));
    // defender A (white): slides in to meet B at the contact point
    const ta = Math.min(t, 1.6) / 1.6;
    tmp.a.copy(A_START).lerp(CONTACT, ease(ta));
    tmp.a.z -= ease(seg(t, 1.7, 3.2)) * 2.8;
    tmp.a.x += ease(seg(t, 1.7, 3.2)) * 1.2;
    aRoot.current.position.copy(tmp.a);
    aRoot.current.rotation.y = Math.atan2(CONTACT.x - A_START.x, CONTACT.z - A_START.z) * (1 - seg(t, 2.2, 3)) + seg(t, 2.2, 3) * Math.atan2(REF.x - CONTACT.x, REF.z - CONTACT.z);
    st.aPose.run = 1 - seg(t, 1.45, 1.8);
    st.aPose.phase = t * 11 + 1;
    st.aPose.armsUp = seg(t, 2.3, 2.8) * 0.45; // "I didn't touch him"

    // contact burst
    const bt = seg(t, 1.55, 2.1);
    burst.current.visible = bt > 0 && bt < 1;
    burst.current.scale.setScalar(0.3 + bt * 3);
    (burst.current.material as THREE.MeshBasicMaterial).opacity = (1 - bt) * 0.9;

    // B's face: incident keys, then the scroll-driven morph in the close-up
    const fm = seg(p, STORY.faceMorph[0], STORY.faceMorph[1]);
    if (p < STORY.face[0] - 0.03) st.bExpr = sampleExpr(INCIDENT_KEYS, t);
    else st.bExpr = sampleExpr([[0, EXPR.shock], [0.35, EXPR.delayed], [0.7, EXPR.simulation], [1, EXPR.simulation]], fm);
    const risk = p < STORY.face[0] - 0.03 ? incidentScore(t) : 0.1 + fm * 0.8;
    st.bMesh.on = seg(p, 0.34, 0.4) * (1 - seg(p, 0.6, 0.63)) + seg(t, 1.6, 2.2) * 0.5 * (1 - seg(p, 0.32, 0.34));
    st.bMesh.color = riskColor(risk);

    // ---- hero head
    const heroScale = 1 - ease(seg(p, 0.05, 0.1));
    heroG.current.visible = heroScale > 0.01;
    heroG.current.scale.setScalar(Math.max(0.001, heroScale));
    heroG.current.rotation.y = Math.sin(time * 0.35) * 0.65;
    heroG.current.position.y = HERO.y + Math.sin(time * 0.8) * 0.08 + seg(p, 0.05, 0.1) * 2;
    st.heroExpr = mixExpr(EXPR.friendly, EXPR.focus, (Math.sin(time * 0.5) + 1) / 2 * 0.6);

    // ---- camera
    const [c0, c1, u] = track(p);
    const cam = camRef.current;
    cam.position.lerpVectors(c0.pos, c1.pos, u);
    tmp.q.lerpVectors(c0.look, c1.look, u);
    tmp.r.lerpVectors(c0.up, c1.up, u).normalize();
    cam.up.copy(tmp.r);
    cam.lookAt(tmp.q);
    const fov = lerp(c0.fov, c1.fov, u);
    if (Math.abs(cam.fov - fov) > 0.01) {
      cam.fov = fov;
      cam.updateProjectionMatrix();
    }

    // ---- scenarios (clipping wipe)
    const scenOn = p > 0.58 && p < 0.87;
    scenG.current.visible = scenOn;
    if (scenOn) {
      const nx = slider.current * 2 - 1;
      cam.updateMatrixWorld();
      tmp.a.set(nx, 0, 0.5).unproject(cam);
      tmp.b.set(nx, 1, 0.5).unproject(cam);
      planeA.setFromCoplanarPoints(cam.position, tmp.a, tmp.b);
      tmp.v.set(-1, 0, 0.5).unproject(cam);
      if (planeA.distanceToPoint(tmp.v) < 0) planeA.negate();
      planeB.copy(planeA).negate();
      scenG.current.rotation.y = Math.sin(time * 0.4) * 0.12;
    }

    // ---- referee
    const rw = seg(p, 0.855, 0.885) * (1 - seg(p, 0.93, 0.95));
    const wh = seg(p, 0.925, 0.96);
    st.refPose.wrist = rw;
    st.refPose.whistle = wh;
    st.refExpr = wh > 0.4 ? mixExpr(EXPR.focus, EXPR.whistle, seg(wh, 0.4, 1)) : rw > 0.3 ? EXPR.focus : mixExpr(EXPR.neutral, EXPR.focus, 0.5);
    st.wrist = p > 0.86 ? '#FF4D4D' : '#2BD67B';

  });

  return (
    <>
      <PerspectiveCamera ref={camRef} makeDefault fov={38} near={0.1} far={400} position={[0, 20, 20]} />
      <NightLights />
      <StadiumLights />
      <Pitch />

      {/* hero head */}
      <group ref={heroG} position={HERO}>
        <Head expr={() => st.heroExpr} mesh={{ on: 0.75, color: '#2BD67B' }} skin="#D99A70" hair="#1F1611" hairStyle="curly" />
      </group>

      {/* incident */}
      <group ref={bRoot} rotation={[0, -Math.PI / 2, 0]} scale={SCALE}>
        <Athlete outfit="kit" kit="#2F6BFF" hairStyle="short" skin="#E7B08A" headRef={bHead} pose={() => st.bPose} expr={() => st.bExpr} mesh={() => st.bMesh} />
      </group>
      <group ref={aRoot} scale={SCALE}>
        <Athlete outfit="kit" kit="#F4F6FA" shorts="#1B2130" socks="#F4F6FA" skin="#B9805A" hair="#16100C" hairStyle="buzz" pose={() => st.aPose} expr={EXPR.focus} />
      </group>
      <group position={REF} rotation={[0, refYaw, 0]} scale={SCALE}>
        <Athlete outfit="referee" skin="#F0C29E" hair="#3A2A20" hairStyle="buzz" pose={() => st.refPose} expr={() => st.refExpr} wristScreen={() => st.wrist} />
      </group>
      <mesh ref={burst} position={[CONTACT.x - 0.3, 0.9, CONTACT.z + 0.2]} rotation={[-Math.PI / 2, 0, 0]}>
        <torusGeometry args={[0.6, 0.05, 8, 40]} />
        <meshBasicMaterial color="#FFC93C" transparent depthWrite={false} />
      </mesh>

      {/* two scenarios, same head, wiped with clipping planes */}
      <group ref={scenG} position={SCEN}>
        <Head expr={EXPR.genuine} mesh={{ on: 0.85, color: '#2BD67B' }} clip={clipA} skin="#E7B08A" hairStyle="short" />
        <Head expr={EXPR.simulation} mesh={{ on: 0.85, color: '#FF4D4D' }} clip={clipB} skin="#E7B08A" hairStyle="short" />
      </group>
    </>
  );
}
