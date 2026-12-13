import { describe, expect, it } from 'vitest';
import { createdBy, historyOf, historyWhat, personMark, type HistoryRow, type Model } from '../src/lib/model';

const line = (over: Partial<HistoryRow>): HistoryRow => ({
  scope: 'REF',
  item: 'REF:FEAT-001',
  feature: 'REF:FEAT-001',
  kind: 'feature',
  file: 'work/general/FEAT-001/FEAT-001.feature.md',
  at: '2026-12-10T03:40:00Z',
  action: 'changed',
  user: 'tuyen',
  name: 'Tuyen Nguyen',
  via: 'claude-code',
  verb: null,
  script: null,
  target: null,
  before: null,
  after: 'abc',
  from: null,
  commit: null,
  detected: false,
  backfilled: false,
  unconfirmed: false,
  ...over,
});

// Newest first, as the data file keeps them.
const rows: HistoryRow[] = [
  line({ kind: 'tasks', file: 'work/general/FEAT-001/FEAT-001.tasks.md', verb: 'set the status of', target: 'REF:TASK-001-2', at: '2026-12-10T05:00:00Z' }),
  line({ kind: 'plan', item: 'REF:FEAT-001/FEAT-001.plan.md', file: 'work/general/FEAT-001/plans/FEAT-001.plan.md', action: 'created', at: '2026-12-10T04:30:00Z' }),
  line({ kind: 'tasks', file: 'work/general/FEAT-001/FEAT-001.tasks.md', action: 'created', detected: true, user: 'anh', name: 'Anh Bui', at: '2026-12-10T04:00:00Z' }),
  line({ action: 'created', verb: 'wrote the feature of', target: 'REF:FEAT-001', at: '2026-12-10T03:00:00Z' }),
  line({ kind: 'decision', item: 'REF:DEC-004', feature: null, file: 'records/decisions/DEC-004.md', action: 'created', at: '2026-12-10T02:00:00Z' }),
];

const model = {
  history: rows,
  kindOf: new Map([
    ['REF:FEAT-001', 'feat'],
    ['REF:TASK-001-2', 'task'],
    ['REF:TASK-001-1', 'task'],
    ['REF:FEAT-001/FEAT-001.plan.md', 'plan'],
    ['REF:DEC-004', 'rec'],
  ]),
  byId: new Map([
    ['REF:TASK-001-2', { feature: 'REF:FEAT-001' }],
    ['REF:TASK-001-1', { feature: 'REF:FEAT-001' }],
  ]),
} as unknown as Model;

describe('history of an item', () => {
  it('gathers a feature from its feature, tasks and plans, never its records', () => {
    expect(historyOf(model, 'REF:FEAT-001').map((r) => r.kind)).toEqual(['tasks', 'plan', 'tasks', 'feature']);
  });

  it('gives a task the lines about it and who wrote its tasks file', () => {
    expect(historyOf(model, 'REF:TASK-001-2').map((r) => r.action)).toEqual(['changed', 'created']);
    expect(historyOf(model, 'REF:TASK-001-1').map((r) => r.user)).toEqual(['anh']);
  });

  it('gives a plan or a record its own file', () => {
    expect(historyOf(model, 'REF:FEAT-001/FEAT-001.plan.md')).toHaveLength(1);
    expect(historyOf(model, 'REF:DEC-004')[0].kind).toBe('decision');
  });

  it('names who made a file from its oldest created line', () => {
    expect(createdBy(historyOf(model, 'REF:FEAT-001'))?.kind).toBe('feature');
  });

  it('says what happened in plain words', () => {
    expect(historyWhat(rows[0])).toBe('set the status of');
    expect(historyWhat(rows[3])).toBe('created');
    expect(historyWhat(rows[2])).toBe('created outside the kit');
    expect(historyWhat(line({ verb: 'accepted the feature of', target: 'REF:FEAT-001' }))).toBe('accepted the feature');
    expect(historyWhat(line({ action: 'moved', from: 'work/general/FEAT-001/FEAT-001.feature.md' }))).toBe('moved here from work/general/FEAT-001');
    expect(historyWhat(line({ action: 'commit', commit: '3f9c2e1a7b40', backfilled: true }))).toBe('committed 3f9c2e1 (from git)');
  });

  it('marks a person with two letters', () => {
    expect(personMark('Tuyen Nguyen')).toBe('TN');
    expect(personMark('tuyen')).toBe('TU');
  });
});
