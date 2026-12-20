import type { Metadata, Viewport } from 'next';
import '@fontsource-variable/space-grotesk';
import '@fontsource-variable/jetbrains-mono';
import '@fontsource-variable/inter';
import './globals.css';
import { I18nProvider } from '@/lib/i18n';
import Header from '@/components/ui/Header';
import Footer from '@/components/ui/Footer';
import ThreeRoot from '@/components/three/ThreeRoot';
import { en } from '@/content/en';
import { asset } from '@/lib/asset';

export const metadata: Metadata = {
  title: en.meta.title,
  description: en.meta.description,
  icons: { icon: asset('/favicon.svg') },
};
export const viewport: Viewport = { themeColor: '#0B1220' };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body>
        <I18nProvider>
          <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-4 focus:top-4 focus:z-[60] focus:rounded focus:bg-pitch focus:px-3 focus:py-2 focus:text-night">
            Skip to content
          </a>
          <ThreeRoot />
          <Header />
          <main id="main" className="relative z-10">{children}</main>
          <Footer />
        </I18nProvider>
      </body>
    </html>
  );
}
