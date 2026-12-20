import type { Metadata } from 'next';
import TrustPage from '@/components/pages/TrustPage';

export const metadata: Metadata = { title: 'Trust & compliance — ContACT' };
export default function Page() {
  return <TrustPage />;
}
