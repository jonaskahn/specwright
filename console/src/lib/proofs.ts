// Manual test cases (sw-proof, optional): per feature, how many cases and what they cover.

import type { ProofsCoverage, ProofsRow } from '../../contract/types';
import type { Loaded } from './data/loader';
import type { Look } from './status';

export const proofRows = (d: Loaded): ProofsRow[] => d.data.proofs?.rows ?? [];
export const proofCoverage = (d: Loaded): ProofsCoverage[] => d.data.proofs?.coverage ?? [];

export function coverageOf(d: Loaded, feature: string): ProofsCoverage | null {
  return proofCoverage(d).find((c) => c.feature === feature) ?? null;
}

export function casesOf(d: Loaded, feature: string): ProofsRow[] {
  return proofRows(d).filter((r) => r.feature === feature);
}

/** "6 cases · 2/2 criteria". */
export function proofWords(c: ProofsCoverage): string {
  return `${c.cases} ${c.cases === 1 ? 'case' : 'cases'} · ${c.criteriaCovered}/${c.criteriaTotal} criteria`;
}

/** Ready for a tester, out of date, or with gaps; never colour alone. */
export function proofLook(c: ProofsCoverage): Look {
  if (c.stale) return { shape: 'diamond', tone: 'warn', label: 'Story changed' };
  if (c.uncovered.length || c.findings) return { shape: 'triangle', tone: 'danger', label: 'Gaps' };
  return { shape: 'check', tone: 'ok', label: 'Ready to test' };
}

const TYPE_WORDS: Record<string, string> = {
  positive: 'Main path',
  negative: 'Refusal or error',
  boundary: 'Boundary',
  ui: 'Screen state',
  state: 'State change',
  nfr: 'Quality',
};

export function typeWords(type: string): string {
  return TYPE_WORDS[type] ?? type;
}
