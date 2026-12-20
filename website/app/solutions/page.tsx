import type { Metadata } from 'next';
import SolutionsPage from '@/components/pages/SolutionsPage';

export const metadata: Metadata = { title: 'Solutions — ContACT' };
export default function Page() {
  return <SolutionsPage />;
}
