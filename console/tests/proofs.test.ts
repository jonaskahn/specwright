import { describe, expect, it } from 'vitest';
import { empty } from '../src/lib/data/loader';
import { casesOf, coverageOf, proofLook, proofWords, typeWords } from '../src/lib/proofs';

const cover = { feature: 'REF:FEAT-001', scope: 'REF', cases: 6, criteriaCovered: 2, criteriaTotal: 2, uncovered: [], stale: false, findings: 0, path: 'work/general/FEAT-001/tests/FEAT-001.proof.json' };
const row = { id: 'REF:TC-001-01', feature: 'REF:FEAT-001', scope: 'REF', title: 'Accept a refund request on day 5', type: 'positive', priority: 'high', traces: ['REF:AC-001-1'], steps: 2, path: cover.path };

describe('manual tests in the console', () => {
  const loaded = { ...empty('ready'), data: { proofs: { rows: [row], coverage: [cover] } } } as never;

  it('finds the cases and coverage of one feature', () => {
    expect(coverageOf(loaded, 'REF:FEAT-001')?.cases).toBe(6);
    expect(casesOf(loaded, 'REF:FEAT-001').map((r) => r.id)).toEqual(['REF:TC-001-01']);
    expect(coverageOf(loaded, 'REF:FEAT-002')).toBeNull();
    expect(coverageOf(empty('ready'), 'REF:FEAT-001')).toBeNull();
  });

  it('says how ready they are in words and shapes, not colour alone', () => {
    expect(proofWords(cover)).toBe('6 cases · 2/2 criteria');
    expect(proofLook(cover).label).toBe('Ready to test');
    expect(proofLook({ ...cover, stale: true }).label).toBe('Story changed');
    expect(proofLook({ ...cover, uncovered: ['REF:AC-001-2'] }).shape).toBe('triangle');
    expect(typeWords('boundary')).toBe('Boundary');
    expect(typeWords('odd')).toBe('odd');
  });
});
