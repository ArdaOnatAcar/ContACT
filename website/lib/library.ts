import { EXPR, type Expr } from './expressions';
import type { PersonId } from './people';

export type FaceRegion = 'brows' | 'eyes' | 'mouth' | 'cheeks' | 'jaw' | 'head';

/** Reaction library on the Technology page (same order as the copy in content/*). */
export const LIBRARY: { expr: Expr; regions: FaceRegion[]; person: PersonId }[] = [
  { expr: EXPR.genuine, regions: ['brows', 'eyes'], person: 'deniz' },
  { expr: EXPR.delayed, regions: ['mouth', 'head'], person: 'malik' },
  { expr: EXPR.refGlance, regions: ['eyes', 'head'], person: 'ada' },
  { expr: EXPR.shock, regions: ['eyes', 'mouth'], person: 'kenji' },
  { expr: EXPR.frustration, regions: ['brows', 'jaw'], person: 'marco' },
  { expr: EXPR.relief, regions: ['mouth', 'cheeks'], person: 'ada' },
];
