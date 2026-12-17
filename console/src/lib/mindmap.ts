// Mind maps: one feature with everything linked to it, and a project with its groups and features.
// Built from the same model the pages read (model.ts) and the link graph; it decides nothing.
// Layout is plain arithmetic, so the canvas only draws what this file places.

import type { Loaded } from './data/loader';
import { MOOD_WORD, STAGE_NAME, type Feature, type Model, type Mood, type Task } from './model';
import { natural } from './order';
import { kindWords } from './vocabulary';

/** What pressing a node opens: the details drawer, the file preview, or the group's work page. */
export type Open = { to: 'item'; key: string } | { to: 'file'; key: string } | { to: 'path'; scope: string; path: string; title: string } | { to: 'group'; name: string; scope: string };

export interface MapNode {
  id: string;
  label: string;
  /** A second line, in words. */
  sub: string | null;
  /** A short tag beside the second line: "Working now", "Milestone M1". */
  tag: string | null;
  mood: Mood | null;
  open: Open | null;
  children: MapNode[];
}

const short = (id: string) => id.split(':').pop() ?? id;
const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

function node(id: string, label: string, extra: Partial<MapNode> = {}): MapNode {
  return { id, label, sub: null, tag: null, mood: null, open: null, children: [], ...extra };
}

function branch(id: string, label: string, children: MapNode[], always = false): MapNode | null {
  if (!children.length && !always) return null;
  return node(id, label, { sub: children.length ? plural(children.length, 'item') : 'None yet', children });
}

/** A feature's tag: its milestone, or that it has none. */
export const milestoneTag = (milestone: string | null | undefined): string => (milestone ? `Milestone ${milestone}` : 'No milestone');

const STATUS_MOOD: Record<string, Mood> = { open: 'wait', proposed: 'wait', candidate: 'wait', accepted: 'done', answered: 'done', resolved: 'done', closed: 'done', done: 'done', withdrawn: 'done', superseded: 'done' };

/**
 * One feature at the centre, with a branch for each kind of thing linked to it. Sources, criteria,
 * tasks, questions, decisions and change requests always show; dependencies, diagrams, assets, the
 * tracker issue, manual test cases and code links show when the feature has them.
 */
export function featureMap(m: Model, d: Loaded, id: string): MapNode | null {
  if (m.kindOf.get(id) !== 'feat') return null;
  const f = m.byId.get(id) as Feature;
  const edges = d.data.graph?.edges ?? [];
  const nodes = new Map((d.data.graph?.nodes ?? []).map((n) => [n.key, n]));
  const titleOf = (key: string) => nodes.get(key)?.title || short(key);
  const parts = new Set([id, ...f.criteria, ...f.tasks]);
  const out = (rels: string[], from: Set<string>) => [...new Set(edges.filter((e) => from.has(e.from) && rels.includes(e.rel)).map((e) => e.to))].sort(natural);
  const into = (rels: string[], to: Set<string>) => [...new Set(edges.filter((e) => to.has(e.to) && rels.includes(e.rel)).map((e) => e.from))].sort(natural);
  const linked = (prefix: string, key: string, extra: Partial<MapNode> = {}) => node(`${prefix}/${key}`, titleOf(key), { sub: kindWords(nodes.get(key)?.kind ?? 'file'), open: { to: 'file', key }, ...extra });

  const sources = out(['sourced_from', 'shaped_from'], new Set([id])).map((k) => linked('src', k));

  const criteria = f.criteria.map((c) => {
    const ac = m.byId.get(c) as { title: string; tasks: string[]; gap: boolean } | undefined;
    const covered = (ac?.tasks ?? []).map((t) => {
      const task = m.byId.get(t) as Task | undefined;
      return node(`ac/${c}/${t}`, task?.title ?? short(t), { sub: `${short(t)} · ${task ? MOOD_WORD[task.mood] : 'Task'}`, mood: task?.mood ?? null, open: { to: 'item', key: t } });
    });
    return node(`ac/${c}`, ac?.title ?? short(c), { sub: ac?.gap ? `${short(c)} · No task covers it` : short(c), mood: ac?.gap ? 'block' : null, open: { to: 'item', key: c }, children: covered });
  });

  const tasks = f.tasks.map((t) => {
    const task = m.byId.get(t) as Task;
    const code = out(['touches'], new Set([t])).map((k) => linked(`task/${t}`, k, { sub: 'Code' }));
    return node(`task/${t}`, task.title, { sub: `${short(t)} · ${MOOD_WORD[task.mood]}`, mood: task.mood, open: { to: 'item', key: t }, children: code });
  });

  const records = m.records.filter((r) => r.affects.includes(id));
  const record = (prefix: string, kind: string) =>
    records
      .filter((r) => r.kind === kind)
      .map((r) => node(`${prefix}/${r.id}`, r.title, { sub: `${short(r.id)} · ${r.status ?? 'no status'}${r.blocking ? ' · blocking' : ''}`, mood: r.blocking && r.open ? 'block' : (STATUS_MOOD[r.status ?? ''] ?? null), open: { to: 'item', key: r.id } }));
  const nested = (m.changes.get(id) ?? []).map((c) =>
    node(`cr/${c.id}`, c.title, { sub: `${short(c.id)} · ${c.status ?? c.stage}`, mood: c.stage === 'done' || c.stage === 'withdrawn' ? 'done' : 'prog', open: c.path ? { to: 'path', scope: c.scope, path: c.path, title: c.title } : null }),
  );
  const changes = [...nested, ...record('cr', 'cr').filter((r) => !nested.some((n) => n.id === r.id))];

  const dependencies = [
    ...f.waits.map((w) => node(`dep/${w.id}`, (m.byId.get(w.id) as Feature | undefined)?.title ?? short(w.id), { sub: `${short(w.id)} · ${w.kind === 'built first' ? 'Built first' : 'Contract only'}${w.met ? '' : ' · not ready yet'}`, mood: w.met ? 'done' : 'wait', open: { to: 'item', key: w.id } })),
    ...f.neededBy.map((n) => node(`need/${n.id}`, (m.byId.get(n.id) as Feature | undefined)?.title ?? short(n.id), { sub: `${short(n.id)} · Waits for this feature`, open: { to: 'item', key: n.id } })),
  ];

  const diagrams = into(['illustrates'], parts).map((k) => linked('dia', k, { sub: 'Diagram' }));
  const assets = out(['uses_asset'], parts).map((k) => linked('asset', k, { sub: 'Asset' }));
  const trackerKey = f.row.tracker;
  const tracker = trackerKey ? [node(`tracker/${trackerKey}`, trackerKey, { sub: 'Tracker issue', open: nodes.has(`tracker:${trackerKey}`) ? { to: 'file', key: `tracker:${trackerKey}` } : null })] : [];

  const cases = (d.data.proofs?.rows ?? [])
    .filter((p) => p.feature === id)
    .sort((a, b) => natural(a.id, b.id))
    .map((p) => node(`case/${p.id}`, p.title, { sub: `${short(p.id)} · ${p.priority} priority · ${plural(p.steps, 'step')}`, open: { to: 'path', scope: p.scope, path: p.path, title: p.title } }));
  const code = out(['touches'], parts).map((k) => linked('code', k, { sub: 'Code' }));

  const branches = [
    branch('sources', 'Sources', sources, true),
    branch('criteria', 'Acceptance criteria', criteria, true),
    branch('tasks', 'Tasks', tasks, true),
    branch('questions', 'Questions', record('q', 'q'), true),
    branch('decisions', 'Decisions', record('dec', 'dec'), true),
    branch('changes', 'Change requests', changes, true),
    branch('dependencies', 'Dependencies', dependencies),
    branch('diagrams', 'Diagrams', diagrams),
    branch('assets', 'Assets', assets),
    branch('tracker', 'Tracker issue', tracker),
    branch('cases', 'Manual test cases', cases),
    branch('code', 'Code links', code),
  ].filter((b): b is MapNode => !!b);

  return node(id, f.title, { sub: `${short(id)} · ${STAGE_NAME[f.stage]} · ${MOOD_WORD[f.mood]}`, tag: milestoneTag(f.row.milestone), mood: f.mood, open: { to: 'item', key: id }, children: branches });
}

/**
 * The project at the centre, then its groups in work order, then each group's features: those
 * with a milestone first (in the milestones' own order), then the rest in work order.
 */
export function projectMap(m: Model, d: Loaded, name: string, inView: (scope: string) => boolean): MapNode {
  const groups = m.groups.filter((g) => inView(g.scope)).sort((a, b) => a.order - b.order || natural(a.scope, b.scope));
  const many = new Set(groups.map((g) => g.scope)).size > 1;
  const rank = new Map((d.data.scopes?.milestones ?? []).map((x) => [`${x.scope}:${x.name}`, x.order]));
  const msOrder = (f: Feature) => (f.row.milestone ? (rank.get(`${f.scope}:${f.row.milestone}`) ?? 999) : Infinity);
  let count = 0;
  const children = groups.map((g) => {
    const feats = g.features.map((id) => m.byId.get(id) as Feature).filter(Boolean);
    count += feats.length;
    feats.sort((a, b) => {
      const ma = msOrder(a);
      const mb = msOrder(b);
      if (ma !== mb) return ma - mb;
      if (a.row.milestone !== b.row.milestone) return natural(a.row.milestone ?? '', b.row.milestone ?? '');
      return a.wave - b.wave || natural(a.id, b.id);
    });
    const kids = feats.map((f) =>
      node(`feat/${f.id}`, f.title, { sub: `${short(f.id)} · ${STAGE_NAME[f.stage]} · ${MOOD_WORD[f.mood]}`, tag: milestoneTag(f.row.milestone), mood: f.mood, open: { to: 'item', key: f.id } }),
    );
    return node(`group/${g.key}`, many ? `${g.scope} · ${g.name}` : g.name, { sub: plural(feats.length, 'feature'), tag: g.current ? 'Working now' : null, open: { to: 'group', name: g.name, scope: g.scope }, children: kids });
  });
  return node('project', name, { sub: `${plural(count, 'feature')} · ${plural(groups.length, 'group')}`, children });
}

// ---------------------------------------------------------------- collapse state

/** Nodes that start folded: every item below a branch that has items of its own. */
export function defaultCollapsed(root: MapNode): Set<string> {
  const out = new Set<string>();
  const walk = (n: MapNode, depth: number) => {
    if (depth >= 2 && n.children.length) out.add(n.id);
    for (const c of n.children) walk(c, depth + 1);
  };
  walk(root, 0);
  return out;
}

/** A new set with one node folded or opened. */
export function toggle(collapsed: Set<string>, id: string): Set<string> {
  const next = new Set(collapsed);
  if (next.has(id)) next.delete(id);
  else next.add(id);
  return next;
}

/** Everything below a node, at any depth: what a fold hides. */
export function descendants(n: MapNode): number {
  return n.children.reduce((sum, c) => sum + 1 + descendants(c), 0);
}

// ---------------------------------------------------------------- layout

export type Side = 'left' | 'right';

export interface Placed {
  node: MapNode;
  depth: number;
  side: Side | null;
  /** Top-left corner and size, in map units (pixels at zoom 1). */
  x: number;
  y: number;
  w: number;
  h: number;
  folded: boolean;
  hidden: number;
}

export interface Link {
  from: string;
  to: string;
  d: string;
}

export interface Layout {
  placed: Placed[];
  links: Link[];
  width: number;
  height: number;
}

export const GAP = { x: 48, y: 10, pad: 32 };

/** A node's box: wide enough for its words up to a limit, taller when it has a second line. */
export function sizeOf(n: MapNode, depth: number): { w: number; h: number } {
  const second = (n.sub?.length ?? 0) + (n.tag ? n.tag.length + 4 : 0);
  const text = Math.max(n.label.length * 7.4, second * 6.4) + (n.children.length ? 56 : 32);
  const [min, max] = depth === 0 ? [180, 340] : depth === 1 ? [140, 260] : [150, 280];
  return { w: Math.round(Math.min(max, Math.max(min, text))), h: depth === 0 ? 64 : n.sub || n.tag ? 48 : 34 };
}

/**
 * Which side each top-level child takes: in order, the first ones on the right until they hold
 * half of what shows, the rest on the left. Order is kept, so work order reads down the right
 * side, then down the left.
 */
export function sides(children: MapNode[], collapsed: Set<string>): Side[] {
  if (children.length < 2) return children.map(() => 'right');
  const weight = (n: MapNode): number => 1 + (collapsed.has(n.id) ? 0 : n.children.reduce((sum, c) => sum + weight(c), 0));
  const weights = children.map(weight);
  const half = weights.reduce((a, b) => a + b, 0) / 2;
  let right = 0;
  let cut = children.length - 1;
  for (let i = 0; i < children.length; i++) {
    if (i > 0 && right + weights[i] / 2 > half) {
      cut = Math.min(i, cut);
      break;
    }
    right += weights[i];
  }
  return children.map((_, i) => (i < cut ? 'right' : 'left'));
}

/** Places every shown node: the root in the middle, each side a column per depth. */
export function layout(root: MapNode, collapsed: Set<string>): Layout {
  const shown = (n: MapNode) => (collapsed.has(n.id) ? [] : n.children);
  const size = new Map<string, { w: number; h: number }>();
  const widest: Record<Side, number[]> = { left: [], right: [] };
  const measure = (n: MapNode, depth: number, side: Side | null) => {
    const s = sizeOf(n, depth);
    size.set(n.id, s);
    if (side) widest[side][depth] = Math.max(widest[side][depth] ?? 0, s.w);
    for (const c of shown(n)) measure(c, depth + 1, side);
  };
  const top = shown(root);
  const side = sides(top, collapsed);
  measure(root, 0, null);
  top.forEach((c, i) => measure(c, 1, side[i]));

  const span = new Map<string, number>();
  const height = (n: MapNode): number => {
    const kids = shown(n);
    const own = size.get(n.id)!.h;
    const sum = kids.reduce((s, c) => s + height(c), 0) + GAP.y * Math.max(0, kids.length - 1);
    const h = Math.max(own, sum);
    span.set(n.id, h);
    return h;
  };
  height(root);

  // Where each depth's column starts on each side, from the root's edge outwards.
  const rootSize = size.get(root.id)!;
  const column = (s: Side, depth: number) => {
    let at = rootSize.w / 2 + GAP.x;
    for (let d = 1; d < depth; d++) at += (widest[s][d] ?? 0) + GAP.x;
    return at;
  };

  const placed: Placed[] = [];
  const links: Link[] = [];
  const put = (n: MapNode, depth: number, s: Side, from: number) => {
    const box = size.get(n.id)!;
    const cy = from + span.get(n.id)! / 2;
    const edge = column(s, depth);
    const x = s === 'right' ? edge : -edge - box.w;
    placed.push({ node: n, depth, side: s, x, y: cy - box.h / 2, w: box.w, h: box.h, folded: collapsed.has(n.id) && n.children.length > 0, hidden: collapsed.has(n.id) ? descendants(n) : 0 });
    let y = from + (span.get(n.id)! - (shown(n).reduce((sum, c) => sum + span.get(c.id)!, 0) + GAP.y * Math.max(0, shown(n).length - 1))) / 2;
    for (const c of shown(n)) {
      put(c, depth + 1, s, y);
      y += span.get(c.id)! + GAP.y;
    }
  };
  placed.push({ node: root, depth: 0, side: null, x: -rootSize.w / 2, y: -rootSize.h / 2, w: rootSize.w, h: rootSize.h, folded: collapsed.has(root.id) && root.children.length > 0, hidden: collapsed.has(root.id) ? descendants(root) : 0 });
  for (const s of ['right', 'left'] as Side[]) {
    const mine = top.filter((_, i) => side[i] === s);
    const total = mine.reduce((sum, c) => sum + span.get(c.id)!, 0) + GAP.y * Math.max(0, mine.length - 1);
    let y = -total / 2;
    for (const c of mine) {
      put(c, 1, s, y);
      y += span.get(c.id)! + GAP.y;
    }
  }

  // Links: a curve from the parent's outer edge to the child's inner edge.
  const parentOf = new Map<string, MapNode>();
  const walk = (n: MapNode) => {
    for (const c of shown(n)) {
      parentOf.set(c.id, n);
      walk(c);
    }
  };
  walk(root);

  const minX = Math.min(...placed.map((p) => p.x)) - GAP.pad;
  const minY = Math.min(...placed.map((p) => p.y)) - GAP.pad;
  const maxX = Math.max(...placed.map((p) => p.x + p.w)) + GAP.pad;
  const maxY = Math.max(...placed.map((p) => p.y + p.h)) + GAP.pad;
  for (const p of placed) {
    p.x = Math.round(p.x - minX);
    p.y = Math.round(p.y - minY);
  }
  const at = new Map(placed.map((p) => [p.node.id, p]));
  for (const p of placed) {
    const parent = parentOf.get(p.node.id);
    if (!parent) continue;
    const a = at.get(parent.id)!;
    const right = p.side === 'right';
    const x1 = right ? a.x + a.w : a.x;
    const y1 = a.y + a.h / 2;
    const x2 = right ? p.x : p.x + p.w;
    const y2 = p.y + p.h / 2;
    const mid = (x1 + x2) / 2;
    links.push({ from: parent.id, to: p.node.id, d: `M${x1} ${y1}C${mid} ${y1} ${mid} ${y2} ${x2} ${y2}` });
  }
  return { placed, links, width: Math.round(maxX - minX), height: Math.round(maxY - minY) };
}
