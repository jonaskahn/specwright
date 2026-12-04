// Groups, the relations of one feature, and where each item lives: what the dashboard, the group
// page and the feature page are built from. Pure functions over the loaded data.

import type { FeaturesRow, RecordsRow, TasksRow } from '../../contract/types';
import { compareKeys } from './board';
import type { Loaded } from './data/loader';
import { inScope, rows } from './data/selectors';

const RETIRED = new Set(['superseded', 'withdrawn']);

export interface Tally {
  n: number;
  total: number;
}

export interface GroupSummary {
  /** The page address of the group: `<scope>/<name>`. */
  key: string;
  scope: string;
  name: string;
  goal: string | null;
  /** Place in the work order, 1 first. */
  order: number;
  /** `empty`, `stories`, `tasks` or `done`. */
  round: string;
  /** The group the project works on now. */
  current: boolean;
  /** Live features, by wave and then by identifier. */
  features: FeaturesRow[];
  stories: Tally;
  tasksConfirmed: Tally;
  built: Tally;
  blocked: number;
  /** Open questions and change requests on the group's features, each counted once. */
  open: number;
  /** One sentence: what happens next in this group. */
  next: string;
}

export const groupKey = (scope: string, name: string): string => `${scope}/${name}`;

/** What a round means, in the words a person uses. */
export const ROUND_WORDS: Record<string, string> = {
  empty: 'No feature yet',
  stories: 'Stories round',
  tasks: 'Feature by feature',
  done: 'Ready to plan and build',
};

function nextStep(round: string, stories: Tally, confirmed: Tally, built: Tally): string {
  if (round === 'empty') return 'Shape a split to add the first feature.';
  if (round === 'stories') return `Write and accept the stories: ${stories.total - stories.n} of ${stories.total} still open.`;
  if (round === 'tasks') {
    const ready = confirmed.n ? ` ${confirmed.n} can be planned now.` : '';
    return `Stories are accepted. Write tasks feature by feature: ${confirmed.total - confirmed.n} of ${confirmed.total} still need them.${ready}`;
  }
  if (!built.total) return 'Stories and tasks are confirmed. Plan the first feature.';
  if (built.n === built.total) return 'Every task is built.';
  return `Plan and build: ${built.total - built.n} of ${built.total} tasks still open.`;
}

/** Every group of the scope in view, in work order. A feature with no group is left out. */
export function groupSummaries(d: Loaded, scope: string): GroupSummary[] {
  const features = inScope(rows.features(d), scope).filter((f) => f.group && !RETIRED.has(f.state));
  const tasks = inScope(rows.tasks(d), scope).filter((t) => t.status === 'active');
  const current = new Map(rows.scopes(d).map((s) => [s.scope, s.currentGroup]));
  const byKey = new Map<string, FeaturesRow[]>();
  for (const f of features) {
    const key = groupKey(f.scope, f.group as string);
    byKey.set(key, [...(byKey.get(key) ?? []), f]);
  }
  const out: GroupSummary[] = [];
  for (const [key, members] of byKey) {
    const first = members[0];
    const ids = new Set(members.map((f) => f.id));
    const mine = tasks.filter((t) => ids.has(t.feature));
    const stories = { n: members.filter((f) => f.storyState === 'confirmed').length, total: members.length };
    const tasksConfirmed = { n: members.filter((f) => f.tasksState === 'confirmed').length, total: members.length };
    const built = { n: mine.filter((t) => t.progress === 'done').length, total: mine.length };
    const round = first.groupRound ?? 'empty';
    out.push({
      key,
      scope: first.scope,
      name: first.group as string,
      goal: first.groupGoal,
      order: first.groupOrder,
      round,
      current: current.get(first.scope) === first.group,
      features: [...members].sort((a, b) => a.wave - b.wave || compareKeys(a.id, b.id)),
      stories,
      tasksConfirmed,
      built,
      blocked: mine.filter((t) => t.progress === 'blocked').length + members.filter((f) => f.condition === 'blocked').length,
      open: new Set(members.flatMap((f) => [...f.openQuestions, ...f.openChanges])).size,
      next: nextStep(round, stories, tasksConfirmed, built),
    });
  }
  return out.sort((a, b) => compareKeys(a.scope, b.scope) || a.order - b.order || compareKeys(a.name, b.name));
}

/** One thing a feature waits for: built first (`done`) or only its contract (`contract`). */
export interface Wait {
  key: string;
  kind: 'done' | 'contract';
  /** In another project of the program. */
  foreign: boolean;
}

/** Still-open waits of a feature, from its `waitsFor` (`done:API:FEAT-003`). */
export function waitsOf(feature: FeaturesRow): Wait[] {
  return (feature.waitsFor ?? []).flatMap((entry) => {
    const at = entry.indexOf(':');
    const kind = entry.slice(0, at);
    const key = entry.slice(at + 1);
    if (kind !== 'done' && kind !== 'contract') return [];
    return [{ key, kind, foreign: !key.startsWith(`${feature.scope}:`) }];
  });
}

export interface FeatureLinks {
  group: GroupSummary | null;
  /** Features this one waits for. */
  dependsOn: FeaturesRow[];
  /** Features whose contract this one is built against. */
  needsContract: FeaturesRow[];
  /** What still holds it back, here or in another project. */
  waits: Wait[];
  /** Features that wait for this one, and for what. */
  neededBy: FeaturesRow[];
  /** Features that are built against this one's contract. */
  contractFor: FeaturesRow[];
  /** Identifiers named in `depends_on` that no feature has. */
  unknown: string[];
  records: RecordsRow[];
  tasks: TasksRow[];
  /** The feature before and after it in its group, in wave order. */
  previous: FeaturesRow | null;
  next: FeaturesRow | null;
}

const bare = (id: string): string => id.slice(id.indexOf(':') + 1);

/** Everything one feature is connected to, so its page can link each of them. */
export function featureLinks(d: Loaded, id: string): FeatureLinks | null {
  const all = rows.features(d);
  const feature = all.find((f) => f.id === id);
  if (!feature) return null;
  // A prefixed key is another project's feature; only a bare one falls back to this project.
  const findFrom = (home: FeaturesRow, ref: string) =>
    all.find((f) => f.id === ref) ?? (ref.includes(':') ? null : (all.find((f) => f.scope === home.scope && bare(f.id) === ref) ?? null));
  const find = (ref: string) => findFrom(feature, ref);
  const found = [...feature.dependsOn, ...(feature.needsContract ?? [])].map((ref) => [ref, find(ref)] as const);
  const names = (f: FeaturesRow, refs: string[] | undefined) => (refs ?? []).some((ref) => findFrom(f, ref)?.id === id);
  const group = feature.group ? (groupSummaries(d, feature.scope).find((g) => g.name === feature.group) ?? null) : null;
  const at = group ? group.features.findIndex((f) => f.id === id) : -1;
  return {
    group,
    dependsOn: feature.dependsOn.map(find).filter((f): f is FeaturesRow => !!f),
    needsContract: (feature.needsContract ?? []).map(find).filter((f): f is FeaturesRow => !!f),
    waits: waitsOf(feature),
    neededBy: all.filter((f) => f.id !== id && names(f, f.dependsOn)),
    contractFor: all.filter((f) => f.id !== id && names(f, f.needsContract)),
    unknown: found.filter(([, f]) => !f).map(([ref]) => ref),
    records: rows.records(d).filter((r) => r.affects.includes(id) || feature.openQuestions.includes(r.id) || feature.openChanges.includes(r.id)),
    tasks: rows.tasks(d).filter((t) => t.feature === id && t.status === 'active'),
    previous: at > 0 ? group!.features[at - 1] : null,
    next: at >= 0 && at < group!.features.length - 1 ? group!.features[at + 1] : null,
  };
}

export interface Place {
  /** Route name and parameter of the page the item lives on. */
  route: string;
  param: string | null;
  /** True when the item is a part of that page (a task, a criterion), so the preview opens too. */
  part: boolean;
}

/** The page an item lives on: a feature has its own, a task or criterion lives on its feature's. */
export function placeOf(d: Loaded, key: string): Place {
  const features = rows.features(d);
  if (features.some((f) => f.id === key)) return { route: 'features', param: key, part: false };
  const task = rows.tasks(d).find((t) => t.id === key);
  if (task) return { route: 'features', param: task.feature, part: true };
  const node = (d.data.graph?.nodes ?? []).find((n) => n.key === key);
  if (node?.kind === 'group' && node.scope) return { route: 'groups', param: groupKey(node.scope, key.slice(key.indexOf('group/') + 6)), part: false };
  if (node?.kind === 'ac') {
    const owner = (d.data.graph?.edges ?? []).find((e) => e.rel === 'has_ac' && e.to === key)?.from;
    if (owner) return { route: 'features', param: owner, part: true };
  }
  if (rows.records(d).some((r) => r.id === key)) return { route: 'records', param: null, part: true };
  return { route: 'overview', param: null, part: true };
}

export interface Stage {
  id: 'inputs' | 'analysis' | 'work' | 'records';
  title: string;
  /** The headline number and what it counts. */
  count: number;
  unit: string;
  note: string;
}

/** The four stages a specification moves through, with one honest number each. */
export function stages(d: Loaded, scope: string): Stage[] {
  const nodes = (d.data.graph?.nodes ?? []).filter((n) => scope === '*' || n.scope === scope);
  const features = inScope(rows.features(d), scope).filter((f) => !RETIRED.has(f.state));
  const tasks = inScope(rows.tasks(d), scope).filter((t) => t.status === 'active');
  const records = inScope(rows.records(d), scope);
  const sources = inScope(rows.sources(d), scope);
  const ideas = nodes.filter((n) => n.kind === 'idea').length;
  const open = records.filter((r) => r.kind === 'q' && r.status === 'open').length;
  const done = tasks.filter((t) => t.progress === 'done').length;
  return [
    { id: 'inputs', title: 'Inputs', count: sources.length, unit: sources.length === 1 ? 'source' : 'sources', note: 'What came in' },
    { id: 'analysis', title: 'Analysis', count: ideas, unit: ideas === 1 ? 'idea' : 'ideas', note: 'What we understood' },
    { id: 'work', title: 'Work', count: features.length, unit: features.length === 1 ? 'feature' : 'features', note: tasks.length ? `${done} of ${tasks.length} tasks built` : 'No task yet' },
    { id: 'records', title: 'Records', count: records.length, unit: records.length === 1 ? 'record' : 'records', note: open ? `${open} open question${open === 1 ? '' : 's'}` : 'No open question' },
  ];
}

export interface HomeMetrics {
  stories: Tally;
  /** Features whose tasks file is confirmed. */
  tasksConfirmed: Tally;
  /** Active tasks a plan covers. */
  planned: Tally;
  built: Tally;
  /** Acceptance criteria that at least one active task implements. */
  criteria: Tally;
  /** Active tasks by recorded status, in board order. */
  byStatus: { status: TasksRow['progress']; count: number }[];
  openQuestions: number;
  blocked: number;
  failingChecks: number;
}

const BOARD_ORDER: TasksRow['progress'][] = ['done', 'in-progress', 'planned', 'blocked', 'not-started'];

/** The numbers Home shows: how far the stories, tasks, plans and code are, and what stands in the way. */
export function homeMetrics(d: Loaded, scope: string): HomeMetrics {
  const features = inScope(rows.features(d), scope).filter((f) => !RETIRED.has(f.state));
  const ids = new Set(features.map((f) => f.id));
  const tasks = inScope(rows.tasks(d), scope).filter((t) => t.status === 'active' && ids.has(t.feature));
  const taskIds = new Set(tasks.map((t) => t.id));
  const edges = d.data.graph?.edges ?? [];
  const criteria = new Set(edges.filter((e) => e.rel === 'has_ac' && ids.has(e.from)).map((e) => e.to));
  const covered = new Set(edges.filter((e) => e.rel === 'implements' && taskIds.has(e.from) && criteria.has(e.to)).map((e) => e.to));
  const count = (status: TasksRow['progress']) => tasks.filter((t) => t.progress === status).length;
  return {
    stories: { n: features.filter((f) => f.storyState === 'confirmed').length, total: features.length },
    tasksConfirmed: { n: features.filter((f) => f.tasksState === 'confirmed').length, total: features.length },
    planned: { n: Math.min(tasks.length, features.reduce((sum, f) => sum + f.plannedTasks, 0)), total: tasks.length },
    built: { n: count('done'), total: tasks.length },
    criteria: { n: covered.size, total: criteria.size },
    byStatus: BOARD_ORDER.map((status) => ({ status, count: count(status) })),
    openQuestions: inScope(rows.records(d), scope).filter((r) => r.kind === 'q' && r.status === 'open').length,
    blocked: count('blocked') + features.filter((f) => f.condition === 'blocked').length,
    failingChecks: features.filter((f) => /fail/i.test(f.lint ?? '')).length,
  };
}

export const percent = (t: Tally): number => (t.total ? Math.round((t.n / t.total) * 100) : 0);
