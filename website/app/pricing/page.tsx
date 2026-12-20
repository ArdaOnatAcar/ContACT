import type { Metadata } from 'next';
import PricingPage from '@/components/pages/PricingPage';

export const metadata: Metadata = { title: 'Pricing — ContACT' };
export default function Page() {
  return <PricingPage />;
}
