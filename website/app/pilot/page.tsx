import type { Metadata } from 'next';
import PilotPage from '@/components/pages/PilotPage';

export const metadata: Metadata = { title: 'Pilot programme — ContACT' };
export default function Page() {
  return <PilotPage />;
}
