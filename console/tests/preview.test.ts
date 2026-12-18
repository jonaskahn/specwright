import { describe, expect, it } from 'vitest';
import { loadAll } from '../src/lib/data/loader';
import { decode, encode, forFile, forKey, forPlan } from '../src/lib/preview-target';
import { serve } from './golden';

describe('a program names files from the workspace root, the server from the project', async () => {
  const program = await loadAll('./data/', serve('program'));
  it('opens a project item at its path inside that project', () => {
    expect(forKey(program, 'ORD:AC-001-2')).toMatchObject({ scope: 'ORD', path: 'work/general/FEAT-001/FEAT-001.feature.md' });
    expect(forKey(program, 'REF:group/general')).toMatchObject({ scope: 'REF', path: 'work/general/INDEX.md' });
    expect(forKey(program, 'ORD:FEAT-001')?.path).toBe('work/general/FEAT-001/FEAT-001.feature.md');
  });
});

describe('what the preview opens for an item or a file', async () => {
  const trace = await loadAll('./data/', serve('trace'));

  it('opens a criterion at its line in the feature', () => {
    expect(forKey(trace, 'REF:AC-001-2')).toMatchObject({ key: 'REF:AC-001-2', kind: 'ac', scope: 'REF', path: 'work/general/FEAT-001/FEAT-001.feature.md', line: 28, title: 'Duplicate request' });
  });

  it('opens a task at its heading in the plan, and a feature at the top of its feature', () => {
    expect(forKey(trace, 'REF:TASK-001-1')).toMatchObject({ path: 'work/general/FEAT-001/FEAT-001.feature.md', line: 9 });
    expect(forKey(trace, 'REF:FEAT-001')).toMatchObject({ path: 'work/general/FEAT-001/FEAT-001.feature.md', line: 1 });
  });

  it('accepts an identifier written without its project when only one item matches', () => {
    expect(forKey(trace, 'AC-001-2')?.key).toBe('REF:AC-001-2');
    expect(forKey(trace, 'AC-999-9')).toBeNull();
  });

  it('keeps the choice in the address and reads it back', () => {
    const item = forKey(trace, 'REF:AC-001-2')!;
    expect(encode(item)).toEqual({ pk: 'REF:AC-001-2', p: null });
    expect(decode(new URLSearchParams(encode(item) as Record<string, string>), trace)).toEqual(item);
    const file = forFile('REF', 'records/changes/CR-001.md', 12);
    expect(encode(file)).toEqual({ pk: null, p: 'REF/records/changes/CR-001.md:12' });
    const query = new URLSearchParams({ p: 'REF/records/changes/CR-001.md:12' });
    expect(decode(query, trace)).toMatchObject({ scope: 'REF', path: 'records/changes/CR-001.md', line: 12, key: null });
    expect(encode(null)).toEqual({ pk: null, p: null });
  });

  it('refuses a file address that leaves the project or names an unreadable kind', () => {
    for (const p of ['REF/../x.md', 'REF/run.py', 'ref/a.md', 'REF/']) expect(decode(new URLSearchParams({ p }), trace), p).toBeNull();
    expect(decode(new URLSearchParams({ pk: 'REF:NOPE-001' }), trace)).toBeNull();
  });
});

describe('a plan is read from its file', async () => {
  const trace = await loadAll('./data/', serve('trace'));
  it('finds the plan file by scope and name', () => {
    expect(forPlan(trace, 'REF', 'FEAT-001.plan.md')).toMatchObject({ key: 'REF:plan/FEAT-001', kind: 'plan', path: 'work/general/FEAT-001/plans/FEAT-001.plan.md' });
    expect(forPlan(trace, 'REF', 'FEAT-999.plan.md')).toBeNull();
  });
});
