import type { Metadata } from 'next';
import TechPage from '@/components/pages/TechPage';

export const metadata: Metadata = { title: 'Technology — ContACT' };
export default function Page() {
  return <TechPage />;
}
