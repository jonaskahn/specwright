// Live status: what the server's /live answer says is being worked on right now.
// Heartbeats are unchecked (a worker says it is busy); the data files are the checked state.
// The two are shown apart so nobody reads "working" as "done".

import type { Look } from './status';

export type LiveState = 'working' | 'settled' | 'failed';

export interface LiveItem {
  item: string;
  state: LiveState;
  round?: string;
  note?: string;
  why?: string;
  attempt?: number;
  started?: string;
  updated?: string;
}

export interface LiveRun {
  round: string;
  group: string | null;
  items: string[];
  started?: string;
  updated?: string;
}

export interface LiveProject {
  scope: string;
  run: LiveRun | null;
  items: LiveItem[];
}

export interface LiveSnapshot {
  stamp: string;
  projects: LiveProject[];
}

const STATES: readonly LiveState[] = ['working', 'settled', 'failed'];
const text = (v: unknown): string | undefined => (typeof v === 'string' && v ? v : undefined);

/** Read a /live answer; anything that does not have its shape reads as null. */
export function parseLive(body: string): LiveSnapshot | null {
  let raw: unknown;
  try {
    raw = JSON.parse(body);
  } catch {
    return null;
  }
  if (!raw || typeof raw !== 'object') return null;
  const doc = raw as { stamp?: unknown; projects?: unknown };
  if (typeof doc.stamp !== 'string' || !Array.isArray(doc.projects)) return null;
  const projects: LiveProject[] = [];
  for (const p of doc.projects as Record<string, unknown>[]) {
    if (!p || typeof p.scope !== 'string') continue;
    const r = p.run as Record<string, unknown> | null | undefined;
    const run: LiveRun | null =
      r && typeof r === 'object' && typeof r.round === 'string'
        ? {
            round: r.round,
            group: text(r.group) ?? null,
            items: Array.isArray(r.items) ? r.items.filter((i): i is string => typeof i === 'string') : [],
            started: text(r.started),
            updated: text(r.updated),
          }
        : null;
    const items: LiveItem[] = [];
    for (const b of Array.isArray(p.items) ? (p.items as Record<string, unknown>[]) : []) {
      if (!b || typeof b.item !== 'string' || !STATES.includes(b.state as LiveState)) continue;
      items.push({
        item: b.item,
        state: b.state as LiveState,
        round: text(b.round),
        note: text(b.note),
        why: text(b.why),
        attempt: typeof b.attempt === 'number' ? b.attempt : undefined,
        started: text(b.started),
        updated: text(b.updated),
      });
    }
    projects.push({ scope: p.scope, run, items });
  }
  return { stamp: doc.stamp, projects };
}

/** Each heartbeat by the key the data uses for a feature: `SCOPE:FEAT-NNN`. */
export function liveByKey(snap: LiveSnapshot | null): Map<string, LiveItem> {
  const out = new Map<string, LiveItem>();
  for (const p of snap?.projects ?? []) for (const b of p.items) out.set(`${p.scope}:${b.item}`, b);
  return out;
}

const ROUND_WORDS: Record<string, string> = {
  features: 'Writing features',
  tasks: 'Writing tasks',
  plans: 'Planning',
  review: 'Reviewing',
};

export function roundWords(round: string): string {
  return ROUND_WORDS[round] ?? round.charAt(0).toUpperCase() + round.slice(1);
}

/** The pill beside a feature while its run is open. */
export function liveLook(b: LiveItem): Look {
  if (b.state === 'working') return { shape: 'diamond', tone: 'live', label: 'Working' };
  if (b.state === 'failed') return { shape: 'triangle', tone: 'danger', label: 'Check failed' };
  return { shape: 'check', tone: 'ok', label: 'Just updated' };
}

/** A pill's hover text: what the worker said, or why the check failed. */
export function liveTitle(b: LiveItem): string {
  const round = b.round ? `${roundWords(b.round)}. ` : '';
  if (b.state === 'failed') return `${round}${b.why ?? 'Its check failed.'}`;
  if (b.state === 'working') return `${round}${b.note ?? 'Started'}${b.attempt && b.attempt > 1 ? ` (try ${b.attempt})` : ''}. Not checked yet.`;
  return `${round}Checked and saved; the page shows the new state.`;
}

export interface RunSummary {
  scope: string;
  round: string;
  group: string | null;
  working: number;
  settled: number;
  failed: number;
  queued: number;
  total: number;
}

/** One line per open run in the scopes on screen (`*` is every project). */
export function runSummaries(snap: LiveSnapshot | null, scope: string): RunSummary[] {
  const out: RunSummary[] = [];
  for (const p of snap?.projects ?? []) {
    if (!p.run || (scope !== '*' && p.scope !== scope)) continue;
    const mine = p.items.filter((b) => p.run!.items.includes(b.item));
    const count = (s: LiveState) => mine.filter((b) => b.state === s).length;
    out.push({
      scope: p.scope,
      round: p.run.round,
      group: p.run.group,
      working: count('working'),
      settled: count('settled'),
      failed: count('failed'),
      queued: p.run.items.length - mine.length,
      total: p.run.items.length,
    });
  }
  return out;
}

/** The run in words: "Writing features · general · 2 working · 1 done · 3 to go". */
export function runWords(r: RunSummary, several: boolean): string {
  const parts = [roundWords(r.round)];
  if (several) parts.push(r.scope);
  if (r.group) parts.push(r.group);
  if (r.working) parts.push(`${r.working} working`);
  parts.push(`${r.settled} of ${r.total} done`);
  if (r.failed) parts.push(`${r.failed} failed`);
  return parts.join(' · ');
}
