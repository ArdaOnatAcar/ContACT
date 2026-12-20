import type { Metadata } from 'next';
import AboutPage from '@/components/pages/AboutPage';

export const metadata: Metadata = { title: 'About — Contact' };
export default function Page() {
  return <AboutPage />;
}
