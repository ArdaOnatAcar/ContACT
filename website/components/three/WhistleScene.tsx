'use client';
import { useRef } from 'react';
import { View, PerspectiveCamera } from '@react-three/drei';
import { useFrame } from '@react-three/fiber';
import { Athlete, type Pose } from './Character';
import { NightLights } from './Stadium';
import { EXPR, mixExpr, type Expr } from '@/lib/expressions';
import { seg } from '@/lib/math';

/** Form success: a referee blows the whistle and shows a green card. */
export default function WhistleScene({ className = '' }: { className?: string }) {
  return (
    <View className={className}>
      <Inner />
    </View>
  );
}

function Inner() {
  const start = useRef<number | null>(null);
  const st = useRef({ pose: {} as Pose, expr: EXPR.friendly as Expr }).current;
  useFrame(({ clock }) => {
    if (start.current === null) start.current = clock.elapsedTime;
    const t = clock.elapsedTime - start.current;
    const wh = seg(t, 0.2, 0.6) * (1 - seg(t, 1.6, 2.0));
    st.pose.whistle = wh;
    st.pose.wave = seg(t, 1.7, 2.3);
    st.expr = wh > 0.3 ? EXPR.whistle : mixExpr(EXPR.focus, EXPR.friendly, seg(t, 1.8, 2.4));
  });
  return (
    <>
      <PerspectiveCamera makeDefault position={[0, 2.0, 5.4]} fov={34} onUpdate={(c) => c.lookAt(0, 1.65, 0)} />
      <NightLights intensity={1.6} />
      <group rotation={[0, -0.25, 0]}>
        <Athlete outfit="referee" skin="#E7B08A" hairStyle="buzz" pose={() => st.pose} expr={() => st.expr} card="#2BD67B" />
      </group>
    </>
  );
}
