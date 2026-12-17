import { describe, expect, it } from 'vitest';
import { loadAll } from '../src/lib/data/loader';
import { defaultCollapsed, descendants, featureMap, layout, milestoneTag, projectMap, sides, toggle, type MapNode } from '../src/lib/mindmap';
import { buildModel, type Feature } from '../src/lib/model';
import { serve, serveDemo } from './golden';

const leaf = (id: string, children: MapNode[] = []): MapNode => ({ id, label: id, sub: null, tag: null, mood: null, open: null, children });

describe('the feature map', async () => {
  const d = await loadAll('./data/', serve('trace'));
  const m = buildModel(d);
  const root = featureMap(m, d, 'REF:FEAT-001')!;
  const branch = (id: string) => root.children.find((b) => b.id === id);

  it('puts the feature at the centre with its stage, state and milestone', () => {
    expect(root.id).toBe('REF:FEAT-001');
    expect(root.sub).toBe('FEAT-001 · Review · Blocked');
    expect(root.tag).toBe('No milestone');
    expect(root.open).toEqual({ to: 'item', key: 'REF:FEAT-001' });
  });

  it('always shows the six core branches, and the others only when the feature has them', () => {
    const ids = root.children.map((b) => b.id);
    expect(ids.slice(0, 6)).toEqual(['sources', 'criteria', 'tasks', 'questions', 'decisions', 'changes']);
    expect(ids).toContain('tracker');
    expect(ids).toContain('code');
    expect(ids).not.toContain('diagrams');
    expect(ids).not.toContain('assets');
    expect(branch('sources')!.sub).toBe('None yet');
  });

  it('builds items from the model and the link graph', () => {
    expect(branch('criteria')!.children.map((c) => c.id)).toEqual(['ac/REF:AC-001-1', 'ac/REF:AC-001-2']);
    const tasks = branch('tasks')!.children;
    expect(tasks.map((t) => t.open)).toEqual((m.byId.get('REF:FEAT-001') as Feature).tasks.map((key) => ({ to: 'item', key })));
    expect(tasks.find((t) => t.id === 'task/REF:TASK-001-3')!.sub).toMatch(/Blocked/);
    expect(tasks.find((t) => t.id === 'task/REF:TASK-001-2')!.children.map((c) => c.label)).toEqual(['src/notify.py', 'src/refund.py']);
    expect(branch('tracker')!.children[0]).toMatchObject({ label: 'PROJ-101', open: { to: 'file', key: 'tracker:PROJ-101' } });
    expect(branch('questions')!.children.length).toBe(1);
    expect(branch('changes')!.children.length).toBe(0);
    expect(featureMap(m, d, 'REF:FEAT-002')!.children.find((b) => b.id === 'changes')!.children.map((c) => c.open)).toEqual([{ to: 'item', key: 'REF:CR-001' }]);
    expect(featureMap(m, d, 'REF:TASK-001-1')).toBeNull();
  });

  it('lists what it waits for and what waits for it as dependencies', () => {
    const edge = d.data.graph!.edges.find((e) => e.rel === 'depends_on')!;
    const waits = featureMap(m, d, edge.from)!.children.find((b) => b.id === 'dependencies')!;
    const needed = featureMap(m, d, edge.to)!.children.find((b) => b.id === 'dependencies')!;
    expect(waits.children.map((c) => c.id)).toContain(`dep/${edge.to}`);
    expect(waits.children.find((c) => c.id === `dep/${edge.to}`)!.sub).toMatch(/Built first/);
    expect(needed.children.find((c) => c.id === `need/${edge.from}`)!.sub).toMatch(/Waits for this feature/);
  });
});

describe('the project map', async () => {
  const d = await loadAll('./data/', serveDemo());
  const m = buildModel(d);
  const api = projectMap(m, d, 'API', (s) => s === 'API');

  it('counts features and groups at the centre', () => {
    const groups = m.groups.filter((g) => g.scope === 'API');
    const features = m.features.filter((f) => f.scope === 'API').length;
    expect(api.label).toBe('API');
    expect(api.sub).toBe(`${features} features · ${groups.length} groups`);
  });

  it('keeps groups in work order with their feature counts, and tags the group being worked on', () => {
    const groups = m.groups.filter((g) => g.scope === 'API').sort((a, b) => a.order - b.order);
    expect(api.children.map((g) => g.label)).toEqual(groups.map((g) => g.name));
    expect(api.children.map((g) => g.sub)).toEqual(groups.map((g) => `${g.features.length} ${g.features.length === 1 ? 'feature' : 'features'}`));
    const now = api.children.filter((g) => g.tag === 'Working now').map((g) => g.label);
    expect(now).toEqual(groups.filter((g) => g.current).map((g) => g.name));
    expect(now.length).toBe(1);
  });

  it('names stage and status in words and tags each feature with its milestone', () => {
    const first = api.children[0].children[0];
    expect(first.sub).toMatch(/^FEAT-\d+ · (Shape|Spec|Review|Plan|Build|Done) · (Done|In progress|Not started|Blocked|Needs you)$/);
    expect(first.tag).toBe('No milestone');
    expect(milestoneTag('M1')).toBe('Milestone M1');
  });

  it('puts features with a milestone first in each group, in the milestones’ order', () => {
    const group = m.groups.find((g) => g.scope === 'API' && g.features.length >= 3)!;
    const [a, b, c] = group.features;
    const rows = { ...d.data.features! };
    rows.rows = d.data.features!.rows.map((r) => (r.id === c ? { ...r, milestone: 'M1' } : r.id === b ? { ...r, milestone: 'M2' } : r));
    const scopes = { ...d.data.scopes!, milestones: [
      { scope: 'API', name: 'M2', order: 2, goal: null, due: null, current: false, features: 1, done: 0 },
      { scope: 'API', name: 'M1', order: 1, goal: null, due: null, current: true, features: 1, done: 0 },
    ] };
    const d2 = { ...d, data: { ...d.data, features: rows, scopes } };
    const map = projectMap(buildModel(d2), d2, 'API', (s) => s === 'API');
    const kids = map.children.find((g) => g.id === `group/${group.key}`)!.children;
    expect(kids.slice(0, 3).map((k) => k.id)).toEqual([`feat/${c}`, `feat/${b}`, `feat/${a}`]);
    expect(kids.slice(0, 3).map((k) => k.tag)).toEqual(['Milestone M1', 'Milestone M2', 'No milestone']);
  });

  it('prefixes each group with its project when several are in view', () => {
    const all = projectMap(m, d, 'Program', () => true);
    expect(all.children[0].label).toMatch(/^[A-Z]+ · /);
  });
});

describe('collapse state', () => {
  const root = leaf('root', [leaf('a', [leaf('a1', [leaf('a1x'), leaf('a1y')]), leaf('a2')]), leaf('b', [leaf('b1')])]);

  it('starts with items that have items of their own folded', () => {
    expect([...defaultCollapsed(root)]).toEqual(['a1']);
  });

  it('folds and opens one node at a time, without changing the old set', () => {
    const start = new Set<string>();
    const folded = toggle(start, 'a');
    expect([...folded]).toEqual(['a']);
    expect(start.size).toBe(0);
    expect([...toggle(folded, 'a')]).toEqual([]);
  });

  it('hides what is under a folded node and counts it', () => {
    expect(descendants(root.children[0])).toBe(4);
    const open = layout(root, new Set());
    const shut = layout(root, new Set(['a']));
    expect(open.placed.map((p) => p.node.id)).toContain('a1x');
    expect(shut.placed.map((p) => p.node.id)).not.toContain('a1');
    expect(shut.placed.find((p) => p.node.id === 'a')).toMatchObject({ folded: true, hidden: 4 });
  });
});

describe('layout', () => {
  const root = leaf('root', [leaf('a', [leaf('a1'), leaf('a2')]), leaf('b'), leaf('c'), leaf('d')]);

  it('splits the top branches across both sides, keeping their order', () => {
    expect(sides(root.children, new Set())).toEqual(['right', 'left', 'left', 'left']);
    expect(sides([leaf('a'), leaf('b'), leaf('c'), leaf('d')], new Set())).toEqual(['right', 'right', 'left', 'left']);
    expect(sides([leaf('only')], new Set())).toEqual(['right']);
  });

  it('places right branches right of the root and left branches left of it, with no overlap', () => {
    const l = layout(root, new Set());
    const at = (id: string) => l.placed.find((p) => p.node.id === id)!;
    const r = at('root');
    expect(at('a').x).toBeGreaterThan(r.x + r.w);
    expect(at('b').x + at('b').w).toBeLessThan(r.x);
    expect(at('a1').x).toBeGreaterThan(at('a').x + at('a').w);
    for (const p of l.placed) {
      expect(p.x).toBeGreaterThanOrEqual(0);
      expect(p.y).toBeGreaterThanOrEqual(0);
      expect(p.x + p.w).toBeLessThanOrEqual(l.width);
      expect(p.y + p.h).toBeLessThanOrEqual(l.height);
    }
    const left = ['b', 'c', 'd'].map(at);
    for (let i = 1; i < left.length; i++) expect(left[i].y).toBeGreaterThanOrEqual(left[i - 1].y + left[i - 1].h);
  });

  it('draws one link per shown child', () => {
    const l = layout(root, new Set());
    expect(l.links.map((x) => x.to).sort()).toEqual(['a', 'a1', 'a2', 'b', 'c', 'd']);
    expect(l.links[0].d).toMatch(/^M[\d.-]+ [\d.-]+C/);
  });
});
