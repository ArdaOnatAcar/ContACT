import type { Metadata } from 'next';
import HowPage from '@/components/pages/HowPage';

export const metadata: Metadata = { title: 'How it works — ContACT' };
export default function Page() {
  return <HowPage />;
}
