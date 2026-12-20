'use client';
import { useEffect, useMemo, useRef } from 'react';
import { useFrame, useLoader, useThree } from '@react-three/fiber';
import * as THREE from 'three';
import { GLTFLoader } from 'three/examples/jsm/loaders/GLTFLoader.js';
import { asset } from '@/lib/asset';
import type { Expr } from '@/lib/expressions';
import { clamp } from '@/lib/math';
import { PEOPLE, type PersonId } from '@/lib/people';
import { getDotTexture, type MeshState, type Region } from './Character';
import { mulberry } from './Stadium';

/** Site expression parameters → weights of the head's morph targets. */
function morphWeights(e: Expr, blink: number): Record<string, number> {
  const pos = (v: number) => Math.max(0, v);
  const shut = clamp((1 - e.eyeOpen) / 0.92);
  const pain = pos(e.browIn - 0.5) * 2 * shut;
  const whistle = pos(0.75 - e.mouthW) * 4 * e.cheek;
  return {
    blink: Math.max(shut, blink),
    wide: pos(e.eyeOpen - 1) / 0.3,
    squint: clamp(pos(e.smile) * 0.35 + pain * 0.6 + pos(-e.browIn) * 0.35) * (1 - Math.max(shut, blink)),
    browUp: pos(e.browY),
    browDown: clamp(pos(-e.browY) * 0.6 + pos(-e.browIn) * 0.9),
    browPain: pos(e.browIn),
    mouthOpen: e.mouthOpen * 0.85,
    mouthWide: clamp(pos(e.mouthW - 1) * 2.2),
    pucker: clamp(pos(1 - e.mouthW) * 1.7),
    smile: pos(e.smile) * 0.85,
    frown: pos(-e.smile) * 1.1,
    sneer: pain,
    puff: clamp(whistle),
  };
}

/** `_edge` holds the distance to the hem, to the collar plane, and |x| (all in dm). */
const EDGE = 'min( vEdge.x, vEdge.y + 0.5 * pow( min( vEdge.z, 1.5 ) / 0.85, 3.0 ) )';

/**
 * Skin shader additions: light bleeds a little past the shadow edge (redder than it
 * came in), and the base of the neck stays with the shoulders when the head turns.
 */
function softSkin(m: THREE.MeshStandardMaterial, undo: THREE.Matrix4) {
  m.onBeforeCompile = (s) => {
    s.uniforms.uUndo = { value: undo };
    s.vertexShader = `uniform mat4 uUndo;\nattribute vec3 _edge;\nvarying vec3 vEdge;\n${s.vertexShader}`.replace(
      '#include <project_vertex>',
      `vEdge = _edge;
       float neck = smoothstep( -0.85, -1.3, position.y );
       transformed = mix( transformed, ( uUndo * vec4( transformed, 1.0 ) ).xyz, neck );
       #include <project_vertex>`,
    );
    // skin well under the shirt is not drawn, so it can never poke through
    s.fragmentShader = `varying vec3 vEdge;\n${s.fragmentShader}`.replace('#include <color_fragment>', `#include <color_fragment>\n if ( ${EDGE} > 0.22 ) discard;`).replace(
      '#include <lights_physical_pars_fragment>',
      THREE.ShaderChunk.lights_physical_pars_fragment.replace(
        'vec3 irradiance = dotNL * directLight.color;',
        `vec3 wrapW = vec3( 0.42, 0.2, 0.12 );
         vec3 irradiance = saturate( ( dot( geometryNormal, directLight.direction ) + wrapW ) / ( 1.0 + wrapW ) ) * directLight.color;`,
      ),
    );
  };
}

/** Soft-box reflections shared by all heads: what makes eyes, skin and hair look alive. */
let studio: { gl: THREE.WebGLRenderer; map: THREE.Texture } | null = null;
export function studioMap(gl: THREE.WebGLRenderer) {
  if (studio?.gl === gl) return studio.map;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color('#141a26');
  const box = (color: string, power: number, pos: [number, number, number], w: number, h: number) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(power), side: THREE.DoubleSide }));
    m.position.set(...pos);
    m.lookAt(0, 0, 0);
    scene.add(m);
  };
  box('#fff3e2', 9, [-5, 5, 5], 4, 4);
  box('#cfe0ff', 5, [6, 2, 3], 2.5, 6);
  box('#9fc4ff', 6, [3, 4, -6], 6, 3);
  box('#ffffff', 2, [0, 8, 0], 8, 8);
  const pmrem = new THREE.PMREMGenerator(gl);
  const target = gl.getRenderTarget();
  const map = pmrem.fromScene(scene, 0.03).texture;
  gl.setRenderTarget(target);
  pmrem.dispose();
  studio = { gl, map };
  return map;
}

/** Fine skin grain, tiled over the face as a bump map. */
let pores: THREE.Texture | null = null;
function poreMap() {
  if (pores) return pores;
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d')!;
  g.fillStyle = '#909090';
  g.fillRect(0, 0, 256, 256);
  const rnd = mulberry(11);
  for (let i = 0; i < 2600; i++) {
    const x = rnd() * 256;
    const y = rnd() * 256;
    const q = 1 + rnd() * 2.2;
    g.fillStyle = rnd() < 0.6 ? 'rgba(40,40,40,0.22)' : 'rgba(235,235,235,0.16)';
    for (const dx of [-256, 0, 256]) for (const dy of [-256, 0, 256]) {
      if (x + dx < -4 || x + dx > 260 || y + dy < -4 || y + dy > 260) continue;
      g.beginPath();
      g.ellipse(x + dx, y + dy, q, q * 0.7, rnd() * 3, 0, 7);
      g.fill();
    }
  }
  pores = new THREE.CanvasTexture(c);
  pores.wrapS = pores.wrapT = THREE.RepeatWrapping;
  pores.repeat.set(11, 18);
  pores.anisotropy = 8;
  return pores;
}

/** Cuts cloth along its hems and colours a ribbed band next to them. */
export function hemmed<T extends THREE.Material>(m: T, trim: string, width = 0.2): T {
  m.onBeforeCompile = (s) => {
    s.uniforms.uTrim = { value: new THREE.Color(trim) };
    s.vertexShader = `attribute vec3 _edge;\nvarying vec3 vEdge;\n${s.vertexShader}`.replace('#include <begin_vertex>', '#include <begin_vertex>\n vEdge = _edge;');
    s.fragmentShader = `varying vec3 vEdge;\nuniform vec3 uTrim;\n${s.fragmentShader}`.replace(
      '#include <color_fragment>',
      `#include <color_fragment>
       float edge = ${EDGE};
       if ( edge < 0.0 ) discard;
       diffuseColor.rgb = mix( uTrim, diffuseColor.rgb, smoothstep( ${(width - 0.02).toFixed(3)}, ${width.toFixed(3)}, edge ) );`,
    );
  };
  m.customProgramCacheKey = () => `hem${width}`;
  return m;
}
/** A matching trim: lighter on dark shirts, darker on light ones. */
export function trimFor(color: string) {
  const c = new THREE.Color(color);
  const hsl = { h: 0, s: 0, l: 0 };
  c.getHSL(hsl);
  return `#${c.setHSL(hsl.h, hsl.s, hsl.l < 0.3 ? hsl.l + 0.1 : hsl.l * 0.55).getHexString()}`;
}

type Landmarks = { v: number[]; r: number[]; e: number[]; regions: Region[] };
const MAX_POINTS = 240;

export default function RealHead({
  person,
  expr,
  mesh,
  clip,
  bust,
  kit,
  seed = 0,
}: {
  person: PersonId;
  expr: () => Expr;
  mesh: () => MeshState;
  clip?: THREE.Plane[];
  bust?: boolean;
  kit?: string;
  seed?: number;
}) {
  const p = PEOPLE[person];
  const gl = useThree((s) => s.gl);
  const gltf = useLoader(GLTFLoader, asset(`/heads/${person}.glb`));
  const maps = useLoader(
    THREE.TextureLoader,
    [`${person}-skin`, `hair-${p.hair}`, `brow-${p.brow}`, 'lashes', 'teeth', 'tongue', `eye-${p.eye}`].map((n) => asset(`/heads/${n}.webp`)),
  );

  const { group, head, eyes, morphed, mats, undo, marks } = useMemo(() => {
    maps.forEach((t) => {
      t.flipY = false;
      t.colorSpace = THREE.SRGBColorSpace;
      t.anisotropy = 8;
      t.needsUpdate = true;
    });
    const [skinT, hairT, browT, lashT, teethT, tongueT, eyeT] = maps;
    const c = { ...(clip ? { clippingPlanes: clip } : {}), envMap: studioMap(gl), envMapIntensity: 0.55 };
    const tint = (hex: string, k: number) => new THREE.Color(hex).multiplyScalar(k);
    const card = { transparent: true, depthWrite: false, side: THREE.DoubleSide, ...c };
    const mats: Record<string, THREE.Material> = {
      skin: new THREE.MeshStandardMaterial({ map: skinT, color: tint('#ffffff', p.skinGain ?? 1), roughness: 0.5, bumpMap: poreMap(), bumpScale: 0.9, ...c }),
      hair: new THREE.MeshStandardMaterial({ map: hairT, color: tint(p.hairColor, p.hairGain ?? 2), roughness: 0.6, alphaTest: 0.5, side: THREE.DoubleSide, ...c, envMapIntensity: 0.35 }),
      // the thin strands that the solid pass cuts off, blended over skin and background
      hairSoft: new THREE.MeshStandardMaterial({ map: hairT, color: tint(p.hairColor, p.hairGain ?? 2), roughness: 0.75, ...card, envMapIntensity: 0.2 }),
      brows: new THREE.MeshStandardMaterial({ map: browT, color: tint(p.hairColor, 1.3), roughness: 1, polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -2, ...card, envMapIntensity: 0.1 }),
      lashes: new THREE.MeshStandardMaterial({ map: lashT, color: '#120d0b', roughness: 1, ...card, envMapIntensity: 0 }),
      teeth: new THREE.MeshStandardMaterial({ color: tint('#fff6ea', 1.35), map: teethT, roughness: 0.28, ...c }),
      tongue: new THREE.MeshStandardMaterial({ color: '#a8605c', map: tongueT, roughness: 0.5, ...c }),
      eye: new THREE.MeshPhysicalMaterial({ map: eyeT, alphaTest: 0.5, roughness: 0.35, clearcoat: 1, clearcoatRoughness: 0.03, color: tint('#f1ece8', 1.25), ...c, envMapIntensity: 0.9 }),
      bust: hemmed(new THREE.MeshStandardMaterial({ color: kit ?? '#16233f', roughness: 0.8, vertexColors: true, transparent: true, side: THREE.DoubleSide, ...c }), trimFor(kit ?? '#16233f')),
    };
    const undo = new THREE.Matrix4();
    softSkin(mats.skin as THREE.MeshStandardMaterial, undo);
    const group = new THREE.Group();
    const head = new THREE.Group();
    group.add(head);
    const eyes: THREE.Object3D[] = [];
    const morphed: THREE.Mesh[] = [];
    let marks: { geo: THREE.BufferGeometry; skin: THREE.Mesh; data: Landmarks } | null = null;
    gltf.scene.children.forEach((o) => {
      const src = o as THREE.Mesh;
      if (src.name === 'bust' && !bust) return;
      const m = new THREE.Mesh(src.geometry, mats[src.name] ?? mats.eye);
      m.name = src.name;
      m.position.copy(src.position);
      m.frustumCulled = false;
      if (src.name === 'brows') m.renderOrder = 1;
      if (src.name === 'lashes') m.renderOrder = 2;
      if (src.morphTargetDictionary) {
        m.morphTargetDictionary = src.morphTargetDictionary;
        m.morphTargetInfluences = src.morphTargetInfluences!.map(() => 0);
        morphed.push(m);
      }
      if (src.name.startsWith('eye')) eyes.push(m);
      if (src.name === 'skin') marks = { geo: new THREE.BufferGeometry(), skin: m, data: src.userData.landmarks ?? src.geometry.userData.landmarks };
      (src.name === 'bust' ? group : head).add(m);
      if (src.name === 'hair') {
        const soft = new THREE.Mesh(src.geometry, mats.hairSoft);
        soft.renderOrder = 3;
        soft.frustumCulled = false;
        head.add(soft);
      }
    });
    return { group, head, eyes, morphed, mats, undo, marks: marks! as { geo: THREE.BufferGeometry; skin: THREE.Mesh; data: Landmarks } };
  }, [gltf, maps, clip, bust, kit, p, gl]);

  // ---- tracking points: follow the skin, including the expression
  const dots = useMemo(() => {
    const { v, e, r, regions } = marks.data;
    const n = Math.min(v.length, MAX_POINTS);
    const position = new THREE.BufferAttribute(new Float32Array(n * 3), 3).setUsage(THREE.DynamicDrawUsage);
    const color = new THREE.BufferAttribute(new Float32Array(n * 3), 3);
    const pg = new THREE.BufferGeometry().setAttribute('position', position).setAttribute('color', color);
    const lg = new THREE.BufferGeometry().setAttribute('position', position).setAttribute('color', color);
    lg.setIndex(e);
    const common = { transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexColors: true, ...(clip ? { clippingPlanes: clip } : {}) };
    const pm = new THREE.PointsMaterial({ ...common, size: 0.042, map: getDotTexture(), sizeAttenuation: true });
    const lm = new THREE.LineBasicMaterial({ ...common });
    const points = new THREE.Points(pg, pm);
    const lines = new THREE.LineSegments(lg, lm);
    points.renderOrder = 6;
    lines.renderOrder = 5;
    points.frustumCulled = lines.frustumCulled = false;
    const g = marks.skin.geometry;
    const base = g.attributes.position;
    const nor = g.attributes.normal;
    const rest = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      rest[i * 3] = base.getX(v[i]) + nor.getX(v[i]) * 0.012;
      rest[i * 3 + 1] = base.getY(v[i]) + nor.getY(v[i]) * 0.012;
      rest[i * 3 + 2] = base.getZ(v[i]) + nor.getZ(v[i]) * 0.012;
    }
    const deltas = (g.morphAttributes.position ?? []).map((a) => {
      const d = new Float32Array(n * 3);
      for (let i = 0; i < n; i++) d.set([a.getX(v[i]), a.getY(v[i]), a.getZ(v[i])], i * 3);
      return d;
    });
    return { n, position, color, points, lines, pm, lm, rest, deltas, region: r.map((k) => regions[k]) };
  }, [marks, clip]);

  useEffect(() => {
    head.add(dots.lines, dots.points);
    return () => {
      head.remove(dots.lines, dots.points);
      dots.points.geometry.dispose();
      dots.lines.geometry.dispose();
      dots.pm.dispose();
      dots.lm.dispose();
    };
  }, [head, dots]);
  useEffect(() => () => Object.values(mats).forEach((m) => m.dispose()), [mats]);

  const last = useRef('');
  const tmp = useMemo(() => [new THREE.Color(), new THREE.Color()], []);

  useFrame(({ clock }) => {
    const e = expr();
    const m = mesh();
    const t = clock.elapsedTime + seed * 1.7;
    // a natural blink every few seconds while the eyes are open
    const b = t % 4.3;
    const blink = e.eyeOpen > 0.6 && e.eyeOpen < 1.15 && b < 0.2 ? Math.sin((b / 0.2) * Math.PI) : 0;
    const w = morphWeights(e, blink);
    morphed.forEach((o) => {
      const dict = o.morphTargetDictionary!;
      for (const k in dict) o.morphTargetInfluences![dict[k]] = w[k] ?? 0;
    });
    eyes.forEach((o) => o.rotation.set(-e.gazeY * 0.22, e.gazeX * 0.42, 0));
    // turn around the neck, not around the middle of the face
    head.rotation.set(e.nod, e.turn, e.tilt);
    head.position.set(0, -0.9, -0.25).sub(PIVOT.set(0, -0.9, -0.25).applyEuler(head.rotation));
    head.updateMatrix();
    undo.copy(head.matrix).invert();

    const on = m.on > 0.01;
    dots.points.visible = dots.lines.visible = on;
    if (!on) return;
    const arr = dots.position.array as Float32Array;
    arr.set(dots.rest);
    const infl = marks.skin.morphTargetInfluences!;
    dots.deltas.forEach((d, k) => {
      const q = infl[k];
      if (q) for (let i = 0; i < arr.length; i++) arr[i] += d[i] * q;
    });
    dots.position.needsUpdate = true;
    const key = `${m.color}|${(m.highlight ?? []).join(',')}`;
    if (key !== last.current) {
      last.current = key;
      const hl = m.highlight ?? [];
      tmp[0].set(m.color ?? '#2BD67B');
      tmp[1].set('#FFC93C');
      for (let i = 0; i < dots.n; i++) {
        const lit = hl.length > 0 && hl.includes(dots.region[i]);
        const c = lit ? tmp[1] : tmp[0];
        const f = hl.length > 0 && !lit ? 0.3 : 1;
        dots.color.setXYZ(i, c.r * f, c.g * f, c.b * f);
      }
      dots.color.needsUpdate = true;
    }
    // keep the dots in proportion when the head is drawn smaller (on a full body)
    dots.pm.size = 0.042 * head.getWorldScale(PIVOT).x;
    const pulse = 0.82 + 0.18 * Math.sin(clock.elapsedTime * 3.2);
    dots.pm.opacity = m.on * pulse;
    dots.lm.opacity = m.on * 0.32 * pulse;
  });

  return <primitive object={group} />;
}
const PIVOT = new THREE.Vector3();
