import type { Metadata } from 'next';
import HowPage from '@/components/pages/HowPage';

export const metadata: Metadata = { title: 'How it works — Contact' };
export default function Page() {
  return <HowPage />;
}
