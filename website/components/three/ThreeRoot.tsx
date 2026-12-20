'use client';
import dynamic from 'next/dynamic';
import { useLite } from '@/lib/lite';

const GlobalCanvas = dynamic(() => import('./GlobalCanvas'), { ssr: false });

export default function ThreeRoot() {
  const lite = useLite();
  if (lite !== false) return null;
  return <GlobalCanvas />;
}
