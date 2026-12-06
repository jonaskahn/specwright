// Every list on the console works the same way: search, filters, toggles, a sort and pages.
// This is the logic; components/ListKit.svelte draws it.

import type { ListState } from './data/store.svelte';

export interface ListFilter<T> {
  key: string;
  label: string;
  options: () => [string, string][];
  get: (row: T) => string;
}

export interface ListToggle<T> {
  key: string;
  label: string;
  test: (row: T) => boolean;
}

export interface ListSort<T> {
  key: string;
  label: string;
  compare: (a: T, b: T) => number;
}

export interface ListConfig<T> {
  noun: string;
  search: (row: T) => string;
  filters: ListFilter<T>[];
  toggles: ListToggle<T>[];
  sorts: ListSort<T>[];
}

export interface ListResult<T> {
  rows: T[];
  shown: T[];
  pages: number;
  page: number;
  /** What narrows the list now, as [key, words], so a chip can clear each one. */
  active: [string, string][];
  /** Page numbers with gaps: [1, '…', 4, 5, 6, '…', 12]. */
  pageList: (number | '…')[];
}

export const PAGE_SIZES = [12, 24, 48, 96];

export function applyList<T>(all: T[], s: ListState, cfg: ListConfig<T>): ListResult<T> {
  const needle = s.q.trim().toLowerCase();
  let rows = all.filter(
    (r) =>
      (!needle || cfg.search(r).toLowerCase().includes(needle)) &&
      cfg.filters.every((f) => !s.filters[f.key] || f.get(r) === s.filters[f.key]) &&
      cfg.toggles.every((t) => !s.toggles[t.key] || t.test(r)),
  );
  const sort = cfg.sorts.find((x) => x.key === s.sort) ?? cfg.sorts[0];
  if (sort) rows = [...rows].sort(sort.compare);
  const pages = Math.max(1, Math.ceil(rows.length / s.size));
  const page = Math.min(Math.max(1, s.page), pages);
  const active: [string, string][] = [];
  if (needle) active.push(['q', `“${s.q.trim()}”`]);
  for (const f of cfg.filters) {
    const value = s.filters[f.key];
    if (value) active.push([`f:${f.key}`, `${f.label}: ${f.options().find((o) => o[0] === value)?.[1] ?? value}`]);
  }
  for (const t of cfg.toggles) if (s.toggles[t.key]) active.push([`t:${t.key}`, t.label]);
  const pageList: (number | '…')[] = [];
  for (let i = 1; i <= pages; i++) {
    if (i === 1 || i === pages || Math.abs(i - page) <= 1) pageList.push(i);
    else if (pageList[pageList.length - 1] !== '…') pageList.push('…');
  }
  return { rows, shown: rows.slice((page - 1) * s.size, page * s.size), pages, page, active, pageList };
}

/** Remove one narrowing (a chip's key), or all of them. */
export function clearList(s: ListState, key: string | null): void {
  if (key === null) {
    s.q = '';
    s.filters = {};
    s.toggles = {};
  } else if (key === 'q') s.q = '';
  else if (key.startsWith('f:')) delete s.filters[key.slice(2)];
  else if (key.startsWith('t:')) s.toggles[key.slice(2)] = false;
  s.page = 1;
}
