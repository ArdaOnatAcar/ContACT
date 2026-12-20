import type { Metadata } from 'next';
import SolutionsPage from '@/components/pages/SolutionsPage';

export const metadata: Metadata = { title: 'Solutions — Contact' };
export default function Page() {
  return <SolutionsPage />;
}
