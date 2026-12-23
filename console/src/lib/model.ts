// One model of the program for every screen: projects, their groups in work order, features with
// their stage, state, waits and missing links, criteria, tasks, plans, records, and what waits on
// a person. Built from the data files only; it decides nothing the kit has not written down.

import type { ActivityAgents, ActivityCredits, ActivityHistory, ActivityRow, FeaturesChanges, FeaturesRow, GraphEdge, RecordsRow, ScopesGroups, TasksRow } from '../../contract/types';

/** A change request nested inside a touched feature: its own accept, tasks and plan. */
export type ChangeRequest = FeaturesChanges;
export const CR_STAGE_WORD: Record<FeaturesChanges['stage'], string> = { accept: 'Accept the delta', tasks: 'Tasks', plan: 'Plan', build: 'Build', done: 'Done', withdrawn: 'Withdrawn' };
import type { Loaded } from './data/loader';
import { natural, naturalById } from './order';

/** Where a feature is on its way, as a person reads it. Derived from the kit's state and station. */
export const STAGES = [
  ['shape', 'Shape'],
  ['spec', 'Spec'],
  ['review', 'Review'],
  ['plan', 'Plan'],
  ['build', 'Build'],
  ['done', 'Done'],
] as const;
export type Stage = (typeof STAGES)[number][0];
export const STAGE_INDEX: Record<Stage, number> = Object.fromEntries(STAGES.map(([k], i) => [k, i])) as Record<Stage, number>;
export const STAGE_NAME: Record<Stage, string> = Object.fromEntries(STAGES) as Record<Stage, string>;

/** How a feature or task stands: shape and word together, never colour alone. */
export type Mood = 'done' | 'prog' | 'todo' | 'block' | 'wait';
export const MOOD_WORD: Record<Mood, string> = { done: 'Done', prog: 'In progress', todo: 'Not started', block: 'Blocked', wait: 'Needs you' };

export type Round = 'empty' | 'features' | 'tasks' | 'done';
export const ROUND_WORD: Record<Round, string> = { empty: 'Empty', features: 'Features', tasks: 'Feature by feature', done: 'Done' };

export interface Project {
  scope: string;
  name: string;
  /** 0…5: which of the six project colours it wears. */
  hue: number;
  codeRoots: string[];
  tracker: string | null;
  current: string | null;
}

export interface Group {
  key: string; // SCOPE:name
  scope: string;
  name: string;
  order: number;
  goal: string | null;
  round: Round;
  current: boolean;
  features: string[];
}

export interface Wait {
  id: string;
  kind: 'built first' | 'contract only';
  met: boolean;
  cross: boolean;
}

export interface Feature {
  id: string;
  scope: string;
  title: string;
  group: string;
  groupKey: string;
  wave: number;
  stage: Stage;
  mood: Mood;
  row: FeaturesRow;
  criteria: string[];
  tasks: string[];
  plans: string[];
  waits: Wait[];
  neededBy: { id: string; kind: Wait['kind'] }[];
  openQuestions: string[];
  blockingQuestion: string | null;
  gaps: { criteria: number; plan: number };
  updated: string | null;
}

export interface Criterion {
  id: string;
  scope: string;
  feature: string;
  title: string;
  tasks: string[];
  /** No task covers it although the feature's tasks are written. */
  gap: boolean;
}

export interface Task {
  id: string;
  scope: string;
  feature: string;
  title: string;
  layer: string | null;
  progress: TasksRow['progress'];
  mood: Mood;
  criteria: string[];
  plan: string | null;
  session: string | null;
  why: string | null;
  /** Who set the status and through which agent ("tuyen via codex, 2026-12-10T03:40:00Z"). */
  statusBy: string | null;
  path: string | null;
}

export interface Plan {
  id: string; // SCOPE:FEAT-001/FEAT-001.plan.md
  scope: string;
  feature: string;
  file: string;
  tasks: string[];
  status: string | null;
  contract: boolean;
}

export interface Rec {
  id: string;
  /** q, dec, cr, amendment, or idea (an idea brief before any feature exists). */
  kind: string;
  scope: string;
  title: string;
  status: string | null;
  affects: string[];
  blocking: boolean;
  stage: string | null;
  open: boolean;
  since: string | null;
  path: string | null;
  /** An accepted decision: the features that have not taken it in yet. */
  pendingIn: string[];
  /** An idea: whether its purpose is agreed, whether it can be, its proposed slices. */
  agreement?: 'none' | 'fresh' | 'stale';
  ready?: boolean;
  slices?: number;
}

export type DecisionKind = 'purpose' | 'shape' | 'answer' | 'accept' | 'confirm' | 'ready' | 'split' | 'apply';
export const DECISION_WORD: Record<DecisionKind, string> = {
  purpose: 'Agree the purpose',
  shape: 'Accept the split of an idea',
  answer: 'Answer a question',
  apply: 'Take in a decision',
  accept: 'Accept the feature',
  confirm: 'Confirm the tasks',
  ready: 'Mark the plan ready',
  split: 'Accept the slice',
};

/** An icon name (components/Icon.svelte) for each kind of decision. */
export const DECISION_ICON: Record<DecisionKind, string> = { purpose: 'flag', shape: 'tree', answer: 'help', apply: 'link', accept: 'check', confirm: 'tasks', ready: 'board', split: 'split' };

export interface Decision {
  kind: DecisionKind;
  /** The console action that does it (kitlib/console_act.py); null when only the agent can. */
  action: string | null;
  /** What to tell the agent when the console has no action for it. */
  ask?: string;
  verb: string;
  id: string;
  scope: string;
  group: string | null;
  title: string;
  /** How many features it holds back. */
  frees: number;
  blocking: boolean;
  /** What has to happen first, when something does. */
  first: { id: string | null; text: string } | null;
  since: string | null;
}

export interface Model {
  projects: Project[];
  groups: Group[];
  features: Feature[];
  criteria: Criterion[];
  tasks: Task[];
  plans: Plan[];
  records: Rec[];
  /** Nested change requests, by each feature they change. */
  changes: Map<string, ChangeRequest[]>;
  decisions: Decision[];
  activity: ActivityRow[];
  /** Agents seen lately and not finished, newest first; working or quiet is `agentActive`. */
  agents: ActivityAgents[];
  /** Who worked on each feature, per step: credits on its tasks, criteria and plans count too. */
  credits: Map<string, ActivityCredits[]>;
  /** Every change to every spec file, newest first (kitlib/history.py). */
  history: ActivityHistory[];
  byId: Map<string, Feature | Criterion | Task | Plan | Rec>;
  kindOf: Map<string, 'feat' | 'ac' | 'task' | 'plan' | 'rec'>;
  /** Group names across projects, in the order they first come up in work. */
  groupNames: string[];
}

const RETIRED = new Set(['superseded', 'withdrawn']);
const OPEN_Q = new Set(['open', 'proposed', 'candidate']);
const PROGRESS_MOOD: Record<TasksRow['progress'], Mood> = { done: 'done', 'in-progress': 'prog', planned: 'todo', 'not-started': 'todo', blocked: 'block' };

/** A task title without its layer tag: "[backend] Record it" → "Record it". */
export const taskTitle = (title: string): string => title.replace(/^\[[A-Za-z-]+\]\s*/, '');

/**
 * Where a feature stands, from the kit's own words (kitlib/lifecycle.py): its feature status says
 * done or in-development (sw-forge sets that once a task starts), and its station says shape,
 * review or plan; anything else is still the feature being written (spec). Publishing is sw-ship's
 * side step, not a stage: a feature being published stays where its work is.
 */
export function stageOf(row: Pick<FeaturesRow, 'state' | 'station'>): Stage {
  if (row.state === 'done') return 'done';
  if (row.state === 'in-development') return 'build';
  if (row.station === 'publish') return 'plan';
  switch (row.station) {
    case 'shape':
      return 'shape';
    case 'review':
      return 'review';
    case 'plan':
      return 'plan';
    default:
      return 'spec';
  }
}

function roundOf(value: string | null | undefined): Round {
  return value === 'features' || value === 'tasks' || value === 'done' ? value : 'empty';
}

function hues(scopes: string[]): Map<string, number> {
  return new Map(scopes.map((s, i) => [s, i % 6]));
}

export function buildModel(d: Loaded): Model {
  const scopeRows = d.data.scopes?.rows ?? [];
  const groupRows: ScopesGroups[] = d.data.scopes?.groups ?? [];
  const featureRows = (d.data.features?.rows ?? []).filter((f) => !RETIRED.has(f.state));
  const taskRows = (d.data.tasks?.rows ?? []).filter((t) => t.status === 'active');
  const recordRows: RecordsRow[] = d.data.records?.rows ?? [];
  const edges: GraphEdge[] = d.data.graph?.edges ?? [];
  const nodes = d.data.graph?.nodes ?? [];
  const hue = hues(scopeRows.map((s) => s.scope));

  const projects: Project[] = scopeRows.map((s) => ({
    scope: s.scope,
    name: s.name,
    hue: hue.get(s.scope) ?? 0,
    codeRoots: s.codeRoots ?? [],
    tracker: s.trackerPlace ? `${s.trackerKind} · ${s.trackerPlace}` : s.trackerKind && s.trackerKind !== 'none' ? s.trackerKind : null,
    current: s.currentGroup,
  }));

  // Groups: the project's own list, plus any group a feature names that the list lacks.
  const groups: Group[] = groupRows.map((g) => ({
    key: `${g.scope}:${g.name}`,
    scope: g.scope,
    name: g.name,
    order: g.order,
    goal: g.goal,
    round: roundOf(g.round),
    current: g.current,
    features: [],
  }));
  const groupBy = new Map(groups.map((g) => [g.key, g]));
  for (const f of featureRows) {
    const key = `${f.scope}:${f.group ?? 'general'}`;
    if (!groupBy.has(key)) {
      const g: Group = { key, scope: f.scope, name: f.group ?? 'general', order: f.groupOrder || 99, goal: f.groupGoal, round: roundOf(f.groupRound), current: false, features: [] };
      groups.push(g);
      groupBy.set(key, g);
    }
  }

  // Criteria from the graph: the feature that has them, the tasks that implement them.
  const titleOf = new Map(nodes.map((n) => [n.key, n.title]));
  const criteria: Criterion[] = [];
  const critBy = new Map<string, Criterion>();
  const featCriteria = new Map<string, string[]>();
  for (const e of edges) {
    if (e.rel !== 'has_ac') continue;
    if (critBy.has(e.to)) continue;
    const c: Criterion = { id: e.to, scope: e.to.split(':')[0], feature: e.from, title: titleOf.get(e.to) ?? e.to, tasks: [], gap: false };
    criteria.push(c);
    critBy.set(e.to, c);
    featCriteria.set(e.from, [...(featCriteria.get(e.from) ?? []), e.to]);
  }

  const tasks: Task[] = taskRows.map((t) => ({
    id: t.id,
    scope: t.scope,
    feature: t.feature,
    title: taskTitle(t.title),
    layer: t.layer,
    progress: t.progress,
    mood: PROGRESS_MOOD[t.progress] ?? 'todo',
    criteria: t.traces.filter((x) => critBy.has(x)),
    plan: t.plan ? `${t.feature}/${t.plan}` : null,
    session: t.session ?? null,
    why: t.blockedBecause ?? null,
    statusBy: t.statusBy ?? null,
    path: t.path,
  }));
  tasks.sort(naturalById);
  criteria.sort(naturalById);
  for (const list of featCriteria.values()) list.sort(natural);
  const taskBy = new Map(tasks.map((t) => [t.id, t]));
  for (const t of tasks) for (const c of t.criteria) critBy.get(c)?.tasks.push(t.id);
  for (const e of edges) {
    if (e.rel !== 'implements') continue;
    const c = critBy.get(e.to);
    if (c && !c.tasks.includes(e.from) && taskBy.has(e.from)) c.tasks.push(e.from);
  }
  for (const c of criteria) c.tasks.sort(natural);
  const tasksOf = new Map<string, string[]>();
  for (const t of tasks) tasksOf.set(t.feature, [...(tasksOf.get(t.feature) ?? []), t.id]);

  const plans: Plan[] = [];
  const planBy = new Map<string, Plan>();
  for (const t of tasks) {
    if (!t.plan) continue;
    let p = planBy.get(t.plan);
    if (!p) {
      const row = featureRows.find((f) => f.id === t.feature);
      p = { id: t.plan, scope: t.scope, feature: t.feature, file: t.plan.split('/').pop() ?? t.plan, tasks: [], status: row?.planStatus ?? null, contract: !!row?.hasContract };
      plans.push(p);
      planBy.set(p.id, p);
    }
    p.tasks.push(t.id);
  }
  plans.sort(naturalById);

  const records: Rec[] = recordRows.map((r) => ({
    id: r.id,
    kind: r.kind,
    scope: r.scope,
    title: r.title,
    status: r.status,
    affects: r.affects,
    blocking: r.kind === 'q' && !!r.blocking,
    stage: r.stage ?? null,
    open: r.kind === 'q' ? OPEN_Q.has(r.status ?? '') : r.kind === 'cr' ? r.status === 'proposed' || r.status === 'open' : false,
    since: r.created ?? r.updated,
    path: r.path,
    pendingIn: r.pendingIn ?? [],
  }));
  for (const i of d.data.features?.ideas ?? []) {
    records.push({
      id: i.id,
      kind: 'idea',
      scope: i.scope,
      title: i.title,
      status: i.agreement === 'fresh' ? 'agreed' : i.agreement === 'stale' ? 'changed since agreed' : 'not agreed',
      affects: i.features,
      blocking: false,
      stage: null,
      open: i.agreement !== 'fresh' || (i.slices > 0 && !i.features.length),
      since: i.updated,
      path: i.path,
      pendingIn: [],
      agreement: i.agreement,
      ready: i.ready,
      slices: i.slices,
    });
  }
  records.sort(naturalById);
  const openQs = new Map<string, Rec[]>();
  for (const r of records) if (r.kind === 'q' && r.open) for (const a of r.affects) openQs.set(a, [...(openQs.get(a) ?? []), r]);

  const known = new Set(featureRows.map((f) => f.id));
  const unmet = (row: FeaturesRow) => new Set(row.waitsFor.map((w) => w.split(':').slice(1).join(':')));
  const features: Feature[] = featureRows.map((row) => {
    const missing = unmet(row);
    const waits: Wait[] = [
      ...row.dependsOn.map((id) => ({ id, kind: 'built first' as const, met: !missing.has(id), cross: id.split(':')[0] !== row.scope })),
      ...row.needsContract.map((id) => ({ id, kind: 'contract only' as const, met: !missing.has(id), cross: id.split(':')[0] !== row.scope })),
    ];
    const mine = tasksOf.get(row.id) ?? [];
    const crit = featCriteria.get(row.id) ?? [];
    const written = mine.length > 0 || row.tasksState === 'confirmed' || row.tasksState === 'unconfirmed';
    for (const c of crit) {
      const item = critBy.get(c);
      if (item && written && !item.tasks.length) item.gap = true;
    }
    const stage = stageOf(row);
    const qs = openQs.get(row.id) ?? [];
    const planned = new Set(mine.map((t) => taskBy.get(t)?.plan).filter((p): p is string => !!p));
    return {
      id: row.id,
      scope: row.scope,
      title: row.title,
      group: row.group ?? 'general',
      groupKey: `${row.scope}:${row.group ?? 'general'}`,
      wave: Math.max(1, row.wave || 1),
      stage,
      mood: 'todo' as Mood,
      row,
      criteria: crit,
      tasks: mine,
      plans: [...planned].sort(natural),
      waits,
      neededBy: [],
      openQuestions: qs.map((q) => q.id),
      blockingQuestion: qs.find((q) => q.blocking && (q.stage !== 'dev' || stage === 'plan' || stage === 'build'))?.id ?? null,
      gaps: {
        criteria: crit.filter((c) => critBy.get(c)?.gap).length,
        plan: stage === 'plan' || stage === 'build' ? mine.filter((t) => !taskBy.get(t)?.plan).length : 0,
      },
      updated: row.updated,
    };
  });
  const featBy = new Map(features.map((f) => [f.id, f]));
  for (const f of features) {
    for (const w of f.waits) featBy.get(w.id)?.neededBy.push({ id: f.id, kind: w.kind });
    groupBy.get(f.groupKey)?.features.push(f.id);
  }
  for (const g of groups) g.features.sort((a, b) => (featBy.get(a)!.wave - featBy.get(b)!.wave) || natural(a, b));
  groups.sort((a, b) => a.scope.localeCompare(b.scope) || a.order - b.order);

  // What waits on a person, in the order a person should take it.
  const decisions: Decision[] = [];
  for (const r of records) {
    if (r.kind === 'idea' && r.agreement !== 'fresh' && r.ready)
      decisions.push({ kind: 'purpose', action: 'purpose-agree', verb: 'Agree the purpose', id: r.id, scope: r.scope, group: null, title: r.title, frees: Math.max(1, r.slices ?? 0), blocking: true, first: null, since: r.since });
    else if (r.kind === 'idea' && r.agreement === 'fresh' && (r.slices ?? 0) > 0 && !r.affects.length)
      decisions.push({ kind: 'shape', action: null, ask: `accept the split of ${r.id}`, verb: 'Accept the split', id: r.id, scope: r.scope, group: null, title: r.title, frees: r.slices ?? 1, blocking: true, first: null, since: r.since });
    if (r.kind === 'dec' && r.pendingIn.length) {
      const first = featureRows.find((f) => f.id === r.pendingIn[0]);
      decisions.push({ kind: 'apply', action: 'dec-apply', verb: 'Mark as taken in', id: r.id, scope: r.scope, group: first?.group ?? null, title: r.title, frees: r.pendingIn.length, blocking: false, first: null, since: r.since });
    }
    if (r.kind !== 'q' || !r.open) continue;
    const first = r.affects.map((a) => featBy.get(a)).find(Boolean);
    decisions.push({ kind: 'answer', action: 'q-answer', verb: 'Answer', id: r.id, scope: r.scope, group: first?.group ?? null, title: r.title, frees: r.affects.filter((a) => known.has(a)).length || r.affects.length, blocking: r.blocking, first: null, since: r.since });
  }
  for (const f of features) {
    const common = { id: f.id, scope: f.scope, group: f.group, title: f.title, blocking: false, since: f.updated, frees: f.neededBy.length + 1 };
    const bq = f.blockingQuestion ? { id: f.blockingQuestion, text: 'a blocking question is still open' } : null;
    if (f.stage === 'review' && f.row.featureState !== 'confirmed') decisions.push({ ...common, kind: 'accept', action: 'feature-accept', verb: 'Accept feature', first: bq });
    else if (f.stage === 'shape') decisions.push({ ...common, kind: 'split', action: 'accept-slice', verb: 'Accept slice', first: null });
    else if (f.row.featureState === 'confirmed' && f.row.tasksState === 'unconfirmed') decisions.push({ ...common, kind: 'confirm', action: 'tasks-confirm', verb: 'Confirm tasks', first: f.gaps.criteria ? { id: null, text: `${f.gaps.criteria} criteria have no task` } : null });
    else if (f.stage === 'plan' && f.row.planStatus === 'draft' && f.tasks.length)
      decisions.push({ ...common, kind: 'ready', action: 'plan-ready', verb: 'Mark plan ready', first: f.gaps.plan ? { id: null, text: `${f.gaps.plan} task${f.gaps.plan > 1 ? 's are' : ' is'} in no plan` } : null });
  }
  // Blocking first; among those, the earliest stops on the rail (a purpose, then an idea's split).
  const rail = (d: Decision) => (d.kind === 'purpose' ? 0 : d.kind === 'shape' ? 1 : 2);
  decisions.sort((a, b) => Number(b.blocking) - Number(a.blocking) || rail(a) - rail(b) || Number(!!a.first) - Number(!!b.first) || b.frees - a.frees || natural(a.id, b.id));

  const waiting = new Set(decisions.filter((x) => x.kind !== 'answer').map((x) => x.id));
  for (const f of features) {
    const blockedTask = f.tasks.some((t) => taskBy.get(t)?.progress === 'blocked');
    if (f.stage === 'done') f.mood = 'done';
    else if (f.row.condition === 'blocked' || f.blockingQuestion || blockedTask) f.mood = 'block';
    else if (waiting.has(f.id)) f.mood = 'wait';
    else if (f.row.condition === 'not-started') f.mood = 'todo';
    else f.mood = 'prog';
  }

  const byId = new Map<string, Feature | Criterion | Task | Plan | Rec>();
  const kindOf = new Map<string, 'feat' | 'ac' | 'task' | 'plan' | 'rec'>();
  for (const [list, kind] of [[features, 'feat'], [criteria, 'ac'], [tasks, 'task'], [plans, 'plan'], [records, 'rec']] as const) {
    for (const item of list) {
      byId.set(item.id, item);
      kindOf.set(item.id, kind);
    }
  }

  // Group names in the order work meets them: by the lowest position any project gives it.
  const first = new Map<string, number>();
  for (const g of groups) first.set(g.name, Math.min(first.get(g.name) ?? Infinity, g.order));
  const groupNames = [...first.keys()].sort((a, b) => first.get(a)! - first.get(b)! || natural(a, b));

  const credits = new Map<string, ActivityCredits[]>();
  for (const c of d.data.activity?.credits ?? []) {
    const kind = kindOf.get(c.item);
    const owner = kind === 'feat' ? c.item : kind ? (byId.get(c.item) as { feature?: string }).feature : undefined;
    if (owner) credits.set(owner, [...(credits.get(owner) ?? []), c]);
  }

  const changes = new Map<string, ChangeRequest[]>();
  for (const c of d.data.features?.changes ?? []) {
    // One request can change several features; it shows under each of them.
    for (const f of new Set([c.feature, ...(c.features ?? [])])) changes.set(f, [...(changes.get(f) ?? []), c]);
  }
  for (const list of changes.values()) list.sort(naturalById);
  return { projects, groups, features, criteria, tasks, plans, records, changes, decisions, activity: d.data.activity?.rows ?? [], agents: d.data.activity?.agents ?? [], credits, history: d.data.activity?.history ?? [], byId, kindOf, groupNames };
}

/** What one group name holds across the projects in view. */
export interface GroupSummary {
  name: string;
  groups: Group[];
  features: Feature[];
  tasks: Task[];
  blocked: number;
  crossWaits: number;
  needYou: number;
  order: number;
  current: boolean;
  round: Round;
  goal: string | null;
}

export function summarize(m: Model, name: string, inView: (scope: string) => boolean): GroupSummary {
  const gs = m.groups.filter((g) => g.name === name && inView(g.scope));
  const fs = gs.flatMap((g) => g.features.map((id) => m.byId.get(id) as Feature));
  const ts = fs.flatMap((f) => f.tasks.map((id) => m.byId.get(id) as Task));
  const rounds = gs.map((g) => g.round);
  return {
    name,
    groups: gs,
    features: fs,
    tasks: ts,
    blocked: fs.filter((f) => f.mood === 'block').length,
    crossWaits: fs.reduce((n, f) => n + f.waits.filter((w) => w.cross && !w.met).length, 0),
    needYou: fs.filter((f) => f.mood === 'wait').length,
    order: Math.min(...gs.map((g) => g.order), 99),
    current: gs.some((g) => g.current),
    round: rounds.find((r) => r !== 'done' && r !== 'empty') ?? (rounds.includes('done') ? 'done' : 'empty'),
    goal: gs.find((g) => g.goal)?.goal ?? null,
  };
}

/** The ID as a person reads it here: bare inside its own project, prefixed anywhere else. */
export function splitId(id: string, scope: string): { prefix: string | null; rest: string } {
  const at = id.indexOf(':');
  if (at < 0) return { prefix: null, rest: id };
  const prefix = id.slice(0, at);
  let rest = id.slice(at + 1);
  if (rest.includes('/')) rest = rest.split('/').pop() ?? rest;
  return { prefix: prefix === scope ? null : prefix, rest };
}

/** "3 days ago", "today", from an ISO date and today's date. */
export function age(iso: string | null, today: Date): string {
  if (!iso) return '';
  const then = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  if (Number.isNaN(then.getTime())) return '';
  const days = Math.floor((today.getTime() - then.getTime()) / 86_400_000);
  if (days <= 0) return 'today';
  if (days === 1) return 'yesterday';
  if (days < 45) return `${days} days ago`;
  return then.toISOString().slice(0, 10);
}

// ---------------------------------------------------------------- agents and who did what

/** An agent with a note this recent is working; older, it went quiet (kitlib/activity.py). */
export const ACTIVE_MINUTES = 60;
export const agentActive = (last: string, now: number): boolean => now - Date.parse(last) <= ACTIVE_MINUTES * 60_000;

/** Two letters for an agent's mark: "claude-code" → "CC", "codex" → "CO", "you" → "YOU". */
export function agentMark(who: string): string {
  if (who === 'you') return 'YOU';
  const parts = who.split(/[-._\s]+/).filter(Boolean);
  const text = parts.length > 1 ? parts[0][0] + parts[1][0] : (parts[0] ?? '?').slice(0, 2);
  return text.toUpperCase();
}

/** A stable colour slot (0–3) per agent name, so one agent keeps its colour everywhere. */
export function agentHue(who: string): number {
  let n = 0;
  for (const ch of who) n = (n * 31 + ch.charCodeAt(0)) >>> 0;
  return n % 4;
}

/** Steps of the work, in order, as the activity log names them. */
export const STEPS: [string, string][] = [
  ['purpose', 'Purpose'],
  ['split', 'Split'],
  ['feature', 'Feature'],
  ['tasks', 'Tasks'],
  ['plan', 'Plan'],
  ['build', 'Build'],
  ['tests', 'Manual tests'],
  ['publish', 'Publish'],
];
/** The step a station's "done" note stands for. */
export const SKILL_STEP: Record<string, string> = { 'sw-craft': 'feature', 'sw-forge': 'plan', 'sw-proof': 'tests', 'sw-ship': 'publish' };

/** "wrote the feature of" → "wrote": the short word shown beside a name. */
export function shortVerb(verb: string): string {
  const v = verb.toLowerCase();
  if (v.startsWith('marked the plan ready')) return 'marked ready';
  if (v.startsWith('wrote the sessions')) return 'wrote sessions';
  if (v.startsWith('set the status')) return 'updated';
  if (v.startsWith('drew')) return 'drew';
  return v.split(' ')[0];
}

export interface Person {
  who: string;
  /** What they did: verbs, or the short task ids they planned. */
  what: string;
}

/** One line per step someone worked on: who, and what they did there. */
export function whoWorked(m: Model, feature: string): { step: string; label: string; people: Person[] }[] {
  const rows = m.credits.get(feature) ?? [];
  const out: { step: string; label: string; people: Person[] }[] = [];
  for (const [step, label] of STEPS) {
    const here = rows.filter((c) => c.step === step);
    if (!here.length) continue;
    const people: Person[] = [];
    for (const who of [...new Set(here.map((c) => c.who))]) {
      const mine = here.filter((c) => c.who === who);
      const tasks = [...new Set(mine.filter((c) => m.kindOf.get(c.item) === 'task').map((c) => c.item.split(':').pop()!))].sort(natural);
      const verbs = [...new Set(mine.filter((c) => m.kindOf.get(c.item) !== 'task').map((c) => shortVerb(c.verb)))];
      people.push({ who, what: [...verbs, ...(tasks.length ? [tasks.join(', ')] : [])].join(' · ') });
    }
    out.push({ step, label, people });
  }
  return out;
}

/** The feature an item belongs to, when it is a feature or one of its parts. */
export function featureOf(m: Model, item: string | null): string | null {
  if (!item) return null;
  const kind = m.kindOf.get(item);
  if (kind === 'feat') return item;
  if (kind) return (m.byId.get(item) as { feature?: string }).feature ?? null;
  return null;
}

/** Milestones a person reads as "finished": a station's done note or an accepting step. */
const MILESTONE = /^(accepted|confirmed the tasks|marked the plan ready|published|agreed the purpose)/;

export interface Finished {
  row: ActivityRow;
  /** What was finished, in a few words. */
  what: string;
  feature: string | null;
  people: Person[];
}

/** What was finished lately and who did it, newest first. */
export function recentlyFinished(m: Model, inView: (scope: string) => boolean, limit = 5): Finished[] {
  const out: Finished[] = [];
  for (const row of m.activity) {
    if (!inView(row.scope) || row.outcome !== 'ok') continue;
    const done = row.mark === 'done';
    if (!done && !MILESTONE.test(row.verb)) continue;
    const feature = featureOf(m, row.item);
    const step = done ? (row.skill ? SKILL_STEP[row.skill] : undefined) : row.step ?? undefined;
    const line = feature && step ? whoWorked(m, feature).find((l) => l.step === step) : undefined;
    const people = line?.people.length ? [...line.people] : [];
    if (!people.some((p) => p.who === row.who)) people.push({ who: row.who, what: done ? '' : shortVerb(row.verb) });
    const what = done ? (row.doing ?? `${row.skill ?? 'step'} finished`) : `${row.verb[0].toUpperCase()}${row.verb.slice(1)}`.replace(/ (of|for)$/, '');
    out.push({ row, what, feature, people });
    if (out.length >= limit) break;
  }
  return out;
}

// ---------------------------------------------------------------- history of the spec files

export type HistoryRow = ActivityHistory;

/** What each kind of spec file is called beside a history line. */
export const HISTORY_KIND_WORD: Record<HistoryRow['kind'], string> = {
  idea: 'Idea brief',
  objective: 'Objective',
  feature: 'Feature',
  tasks: 'Tasks',
  plan: 'Plan',
  proof: 'Manual tests',
  question: 'Question',
  decision: 'Decision',
  change: 'Change',
  concern: 'Concern',
};

/**
 * The history lines that belong to one item, newest first. A feature gathers its feature, tasks,
 * plans and manual tests; a task, the lines of its tasks file that were about it (its status, its
 * plan) and the line that wrote the file; a criterion, its feature's lines; a plan or a record, its
 * own file.
 */
export function historyOf(m: Model, key: string): HistoryRow[] {
  const kind = m.kindOf.get(key);
  if (kind === 'feat') return m.history.filter((h) => h.feature === key);
  if (kind === 'task') {
    const feature = (m.byId.get(key) as Task | undefined)?.feature;
    return m.history.filter((h) => h.kind === 'tasks' && h.feature === feature && (h.target === key || h.action === 'created'));
  }
  if (kind === 'ac') {
    const feature = (m.byId.get(key) as Criterion | undefined)?.feature;
    return m.history.filter((h) => h.kind === 'feature' && h.feature === feature);
  }
  return m.history.filter((h) => h.item === key);
}

/** The person on a history line as a person reads it: the name, else the username. */
export const historyWho = (h: Pick<HistoryRow, 'name' | 'user'>): string => h.name || h.user || 'unknown';

/** Two letters for a person: "Tuyen Nguyen" → "TN", "tuyen" → "TU". */
export function personMark(name: string): string {
  const parts = name.split(/[\s._-]+/).filter(Boolean);
  const text = parts.length > 1 ? parts[0][0] + parts[parts.length - 1][0] : (parts[0] ?? '?').slice(0, 2);
  return text.toUpperCase();
}

/** What happened on one line, in a few words; a line that names a target ends "…of". */
export function historyWhat(h: HistoryRow): string {
  if (h.action === 'commit') return `committed${h.commit ? ` ${h.commit.slice(0, 7)}` : ''} (from git)`;
  if (h.action === 'moved') return `moved here${h.from ? ` from ${h.from.split('/').slice(0, -1).join('/')}` : ''}`;
  if (h.action === 'edited') return 'edited outside the kit';
  if (h.action === 'removed') return h.detected ? 'removed outside the kit' : 'removed';
  if (h.action === 'created') return h.detected ? 'created outside the kit' : h.backfilled ? 'created (from git)' : 'created';
  const verb = h.verb || 'changed';
  return h.target && h.target !== h.item ? verb : verb.replace(/ (of|for|on)$/, '');
}

/** Who made a file: its first "created" line (or, seeded from git, its first commit). */
export function createdBy(rows: HistoryRow[]): HistoryRow | null {
  for (let i = rows.length - 1; i >= 0; i--) if (rows[i].action === 'created') return rows[i];
  return null;
}
