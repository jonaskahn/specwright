import { describe, expect, it } from 'vitest';
import { loadAll } from '../src/lib/data/loader';
import { featureLinks, groupSummaries, homeMetrics, percent, placeOf, stages, waitsOf } from '../src/lib/groups';
import { withRecent } from '../src/lib/recent';
import { MOVED, NAV } from '../src/components/nav';
import { serve } from './golden';

describe('groups in work order', async () => {
  const trace = await loadAll('./data/', serve('trace'));
  const program = await loadAll('./data/', serve('program'));

  it('lists each group once, in the order of the project file', () => {
    const groups = groupSummaries(trace, '*');
    expect(groups.map((g) => [g.key, g.order])).toEqual([
      ['REF/general', 1],
      ['REF/notify', 2],
    ]);
    expect(groups[0].current).toBe(true);
    expect(groups[1].current).toBe(false);
  });

  it('counts stories, confirmed tasks and built tasks per group', () => {
    const [general, notify] = groupSummaries(trace, '*');
    expect(general.features.map((f) => f.id)).toEqual(['REF:FEAT-001', 'REF:FEAT-002']);
    expect(general.stories).toEqual({ n: 0, total: 2 });
    expect(general.built).toEqual({ n: 1, total: 4 });
    expect(notify.built).toEqual({ n: 0, total: 1 });
    expect(general.round).toBe('stories');
    expect(general.next).toBe('Write and accept the stories: 2 of 2 still open.');
  });

  it('keeps the groups of two projects apart', () => {
    expect(groupSummaries(program, '*').map((g) => g.key)).toEqual(['ORD/general', 'REF/general']);
    expect(groupSummaries(program, 'ORD').map((g) => g.key)).toEqual(['ORD/general']);
  });
});

describe('what one feature is connected to', async () => {
  const trace = await loadAll('./data/', serve('trace'));

  it('links what it waits for and what waits for it', () => {
    const third = featureLinks(trace, 'REF:FEAT-003');
    expect(third?.group?.name).toBe('notify');
    expect(third?.dependsOn.map((f) => f.id)).toEqual(['REF:FEAT-002']);
    const second = featureLinks(trace, 'REF:FEAT-002');
    expect(second?.neededBy.map((f) => f.id)).toEqual(['REF:FEAT-003']);
    expect(second?.previous?.id).toBe('REF:FEAT-001');
    expect(second?.next).toBeNull();
  });

  it('answers nothing for a name no feature has', () => {
    expect(featureLinks(trace, 'REF:FEAT-999')).toBeNull();
  });
});

describe('where an item lives', async () => {
  const trace = await loadAll('./data/', serve('trace'));

  it('gives a feature and a group a page of their own', () => {
    expect(placeOf(trace, 'REF:FEAT-001')).toEqual({ route: 'features', param: 'REF:FEAT-001', part: false });
    expect(placeOf(trace, 'REF:group/notify')).toEqual({ route: 'groups', param: 'REF/notify', part: false });
  });

  it('puts a task and a criterion on the page of their feature', () => {
    const task = trace.data.tasks!.rows[0];
    expect(placeOf(trace, task.id)).toEqual({ route: 'features', param: task.feature, part: true });
    expect(placeOf(trace, 'REF:AC-001-1')).toEqual({ route: 'features', param: 'REF:FEAT-001', part: true });
  });

  it('falls back to Home for a name it does not know', () => {
    expect(placeOf(trace, 'REF:NOPE-1').route).toBe('overview');
  });
});

describe('the four stages', async () => {
  const trace = await loadAll('./data/', serve('trace'));

  it('gives one number per stage, in order', () => {
    const s = stages(trace, '*');
    expect(s.map((x) => x.id)).toEqual(['inputs', 'analysis', 'work', 'records']);
    expect(s[2].count).toBe(3);
    expect(s[2].note).toBe('1 of 5 tasks built');
  });
});

describe('the numbers on Home', async () => {
  const trace = await loadAll('./data/', serve('trace'));

  it('counts stories, plans, built tasks and covered criteria', () => {
    const k = homeMetrics(trace, '*');
    expect(k.stories).toEqual({ n: 0, total: 3 });
    expect(k.built).toEqual({ n: 1, total: 5 });
    expect(k.criteria).toEqual({ n: 4, total: 5 });
    expect(k.byStatus.map((s) => s.status)).toEqual(['done', 'in-progress', 'planned', 'blocked', 'not-started']);
    expect(k.byStatus.reduce((n, s) => n + s.count, 0)).toBe(5);
    expect(k.openQuestions).toBe(1);
    expect(k.blocked).toBe(1);
  });

  it('turns a tally into a whole percent, and nothing into zero', () => {
    expect(percent({ n: 1, total: 3 })).toBe(33);
    expect(percent({ n: 0, total: 0 })).toBe(0);
  });
});

describe('navigation', () => {
  it('has four pages and sends the removed ones somewhere', () => {
    expect(NAV.map((n) => n.route)).toEqual(['overview', 'board', 'features', 'records']);
    for (const gone of ['graph', 'quality', 'tasks']) expect(NAV.some((n) => n.route === MOVED[gone])).toBe(true);
  });

  it('keeps the last pages opened, newest first, each once', () => {
    let list = withRecent([], { path: 'features/a', label: 'A' });
    list = withRecent(list, { path: 'groups/x', label: 'X' });
    list = withRecent(list, { path: 'features/a', label: 'A' });
    expect(list.map((r) => r.path)).toEqual(['features/a', 'groups/x']);
    for (let i = 0; i < 10; i += 1) list = withRecent(list, { path: `features/${i}`, label: String(i) });
    expect(list).toHaveLength(6);
  });
});

describe('features that wait across projects', async () => {
  const program = await loadAll('./data/', serve('program'));
  // ORD:FEAT-001 is built against REF:FEAT-001's contract and waits for it; REF:FEAT-002 needs
  // ORD:FEAT-001 built. Same numbers in two projects must never be mixed up.
  const copy = structuredClone(program);
  for (const row of copy.data.features!.rows) {
    if (row.id === 'ORD:FEAT-001') Object.assign(row, { needsContract: ['REF:FEAT-001'], waitsFor: ['contract:REF:FEAT-001'] });
    if (row.id === 'REF:FEAT-002') Object.assign(row, { dependsOn: ['ORD:FEAT-001'], waitsFor: [] });
  }

  it('links the other project, never its own feature of the same number', () => {
    const near = featureLinks(copy, 'ORD:FEAT-001')!;
    expect(near.needsContract.map((f) => f.id)).toEqual(['REF:FEAT-001']);
    expect(near.waits).toEqual([{ key: 'REF:FEAT-001', kind: 'contract', foreign: true }]);
    expect(near.neededBy.map((f) => f.id)).toEqual(['REF:FEAT-002']);
    expect(featureLinks(copy, 'REF:FEAT-001')!.contractFor.map((f) => f.id)).toEqual(['ORD:FEAT-001']);
    expect(featureLinks(copy, 'REF:FEAT-002')!.dependsOn.map((f) => f.id)).toEqual(['ORD:FEAT-001']);
  });

  it('reads waits as kind and key', () => {
    const row = copy.data.features!.rows.find((f) => f.id === 'ORD:FEAT-001')!;
    expect(waitsOf(row)).toEqual([{ key: 'REF:FEAT-001', kind: 'contract', foreign: true }]);
    expect(waitsOf({ ...row, waitsFor: ['done:ORD:FEAT-002', 'odd'] })).toEqual([{ key: 'ORD:FEAT-002', kind: 'done', foreign: false }]);
  });
});
