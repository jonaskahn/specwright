import { describe, expect, it } from 'vitest';
import type { ListState } from '../src/lib/data/store.svelte';
import { applyList, clearList, type ListConfig } from '../src/lib/listkit';

interface Row {
  id: string;
  kind: string;
  hot: boolean;
}

const rows: Row[] = Array.from({ length: 30 }, (_, i) => ({ id: `R-${String(i + 1).padStart(2, '0')}`, kind: i % 3 ? 'a' : 'b', hot: i % 5 === 0 }));
const config: ListConfig<Row> = {
  noun: 'rows',
  search: (r) => r.id,
  filters: [{ key: 'kind', label: 'Kind', options: () => [['a', 'A'], ['b', 'B']], get: (r) => r.kind }],
  toggles: [{ key: 'hot', label: 'Hot only', test: (r) => r.hot }],
  sorts: [
    { key: 'id', label: 'ID', compare: (x, y) => x.id.localeCompare(y.id) },
    { key: 'back', label: 'Backwards', compare: (x, y) => y.id.localeCompare(x.id) },
  ],
};
const fresh = (): ListState => ({ q: '', filters: {}, toggles: {}, sort: '', page: 1, size: 12, open: false });

describe('the list toolkit', () => {
  it('pages the rows and numbers the pages with gaps', () => {
    const s = fresh();
    s.page = 2;
    const out = applyList(rows, s, config);
    expect(out.pages).toBe(3);
    expect(out.shown.map((r) => r.id)).toEqual(rows.slice(12, 24).map((r) => r.id));
    expect(applyList(rows, { ...s, size: 2, page: 8 }, config).pageList).toEqual([1, '…', 7, 8, 9, '…', 15]);
  });

  it('narrows by search, filter and toggle, and names each narrowing', () => {
    const s = fresh();
    s.q = 'R-1';
    s.filters.kind = 'b';
    s.toggles.hot = true;
    const out = applyList(rows, s, config);
    expect(out.rows.map((r) => r.id)).toEqual(['R-16']);
    expect(out.active.map(([k]) => k)).toEqual(['q', 'f:kind', 't:hot']);
    expect(out.active[1][1]).toBe('Kind: B');
  });

  it('sorts and keeps the page inside the range', () => {
    const s = fresh();
    s.sort = 'back';
    s.page = 99;
    const out = applyList(rows, s, config);
    expect(out.page).toBe(3);
    expect(out.rows[0].id).toBe('R-30');
  });

  it('clears one narrowing or all of them, back to the first page', () => {
    const s = fresh();
    s.q = 'x';
    s.filters.kind = 'a';
    s.toggles.hot = true;
    s.page = 3;
    clearList(s, 'f:kind');
    expect(s.filters).toEqual({});
    expect(s.page).toBe(1);
    clearList(s, null);
    expect([s.q, s.toggles]).toEqual(['', {}]);
  });
});
