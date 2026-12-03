import { describe, expect, it } from 'vitest';
import { loadAll } from '../src/lib/data/loader';
import { acrossProjects, buildTree, crossLinks, filterTree, pathTo, projectGraph, type TreeNode } from '../src/lib/data/selectors';
import { buildTrace, traceCoverage } from '../src/lib/graph/trace';
import { serve } from './golden';

const walk = (n: TreeNode): TreeNode[] => [n, ...n.children.flatMap(walk)];

describe('a graph for one project', async () => {
  const program = await loadAll('./data/', serve('program'));

  it('holds that project\'s own items and nothing else of the other project', () => {
    const ord = projectGraph(program, 'ORD');
    const own = ord.nodes.filter((n) => !ord.foreign.has(n.key));
    expect(own.every((n) => n.scope === 'ORD' || n.scope === null)).toBe(true);
    expect(own.some((n) => n.key === 'ORD:FEAT-001')).toBe(true);
    expect(ord.nodes.some((n) => n.key === 'REF:FEAT-001')).toBe(false);
  });

  it('counts only the project\'s own items in its coverage', () => {
    const ord = projectGraph(program, 'ORD');
    const cover = Object.fromEntries(traceCoverage(ord.nodes, ord.edges, ord.foreign).map((c) => [c.id, [c.have, c.total]]));
    expect(cover.group).toEqual([2, 2]);
  });

  it('keeps a feature without a link to another project missing it, as before', async () => {
    const flat = await loadAll('./data/', serve('flat'));
    const only = projectGraph(flat, 'REF');
    expect(only.foreign.size).toBe(0);
    expect(only.nodes.length).toBe(flat.data.graph!.nodes.length);
  });
});

describe('the links between projects', async () => {
  const program = await loadAll('./data/', serve('program'));

  it('counts links that join two projects', () => {
    expect(crossLinks(program)).toBe(1);
    return loadAll('./data/', serve('flat')).then((flat) => expect(crossLinks(flat)).toBe(0));
  });

  it('keeps only those links and the objective, group and feature they join', () => {
    const across = acrossProjects(program);
    expect(across.nodes.map((n) => n.key).sort()).toEqual(['ORD:BO-001', 'ORD:FEAT-001', 'ORD:group/general', 'REF:BO-001']);
    expect(across.edges.map((e) => `${e.from} ${e.rel} ${e.to}`).sort()).toEqual([
      'ORD:FEAT-001 member_of ORD:group/general',
      'ORD:FEAT-001 realizes ORD:BO-001',
      'ORD:FEAT-001 realizes REF:BO-001',
    ]);
  });

  it('shows the project on every card of that map', () => {
    const across = acrossProjects(program);
    const model = buildTrace(across.nodes, across.edges, { gaps: false });
    expect(new Set(model.nodes.map((n) => n.scope))).toEqual(new Set(['ORD', 'REF']));
    expect(model.nodes.every((n) => !n.foreign)).toBe(true);
  });
});

describe('the outline follows the project graph', async () => {
  const program = await loadAll('./data/', serve('program'));

  it('gives every feature a count of its criteria and tasks', () => {
    const [, ref] = buildTree(program, '*');
    const feature = walk(ref).find((n) => n.key === 'REF:FEAT-001' && n.kind === 'feat')!;
    expect(feature.counts).toEqual({ ac: 2, task: 0 });
  });

  it('filters to the matches and the parents above them', () => {
    const [ord] = buildTree(program, 'ORD');
    const hit = filterTree(ord, 'duplicate')!;
    const keys = walk(hit).map((n) => n.key);
    expect(keys).toContain('ORD:AC-001-2');
    expect(keys).toContain('ORD:FEAT-001');
    expect(keys).not.toContain('ORD:AC-001-1');
    expect(filterTree(ord, 'zzzz-no-such')).toBeNull();
    expect(filterTree(ord, '  ')).toBe(ord);
  });

  it('lists the items above a key, so the path to it can be opened', () => {
    const [ord] = buildTree(program, 'ORD');
    expect(pathTo(ord, 'ORD:AC-001-2')).toEqual(['ORD', 'ORD:group/general', 'ORD:FEAT-001']);
    expect(pathTo(ord, 'nope')).toBeNull();
  });
});
