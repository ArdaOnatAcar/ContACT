// Set by the GitHub Pages workflow when the site is served from /<repo-name>.
const basePath = process.env.NEXT_PUBLIC_BASE_PATH || '';

/** @type {import('next').NextConfig} */
const nextConfig = {
  basePath,
  // Static export: `npm run build` writes a plain static site to /out
  // (works on Vercel, Netlify, GitHub Pages, any static host).
  output: 'export',
  trailingSlash: true,
  images: { unoptimized: true },
  reactStrictMode: true,
};
export default nextConfig;
