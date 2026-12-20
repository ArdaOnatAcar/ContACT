import type { Metadata } from 'next';
import PilotPage from '@/components/pages/PilotPage';

export const metadata: Metadata = { title: 'Pilot programme — Contact' };
export default function Page() {
  return <PilotPage />;
}
