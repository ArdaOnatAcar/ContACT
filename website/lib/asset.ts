/** Prefix a file in /public with the base path (next/link does this itself, plain URLs do not). */
export const asset = (path: string) => `${process.env.NEXT_PUBLIC_BASE_PATH || ''}${path}`;
