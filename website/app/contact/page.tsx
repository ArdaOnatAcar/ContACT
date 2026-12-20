import type { Metadata } from 'next';
import ContactPage from '@/components/pages/ContactPage';

export const metadata: Metadata = { title: 'Request a demo — ContACT' };
export default function Page() {
  return <ContactPage />;
}
