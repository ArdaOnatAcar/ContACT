import { EXPR, type Expr } from './expressions';

export type FaceRegion = 'brows' | 'eyes' | 'mouth' | 'cheeks' | 'jaw' | 'head';

/** Reaction library on the Technology page (same order as the copy in content/*). */
export const LIBRARY: { expr: Expr; regions: FaceRegion[]; skin: string; hair: string; style: 'short' | 'curly' | 'bun' | 'buzz' }[] = [
  { expr: EXPR.genuine, regions: ['brows', 'eyes'], skin: '#E7B08A', hair: '#2B1D16', style: 'short' },
  { expr: EXPR.delayed, regions: ['mouth', 'head'], skin: '#B9805A', hair: '#16100C', style: 'buzz' },
  { expr: EXPR.refGlance, regions: ['eyes', 'head'], skin: '#F0C29E', hair: '#7A4B2A', style: 'bun' },
  { expr: EXPR.shock, regions: ['eyes', 'mouth'], skin: '#8C5A3C', hair: '#0F0B08', style: 'curly' },
  { expr: EXPR.frustration, regions: ['brows', 'jaw'], skin: '#D99A70', hair: '#3A2A20', style: 'short' },
  { expr: EXPR.relief, regions: ['mouth', 'cheeks'], skin: '#F3CBA8', hair: '#C9A26B', style: 'bun' },
];
