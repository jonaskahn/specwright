// Filters several lists share: by project and by group.

import { app } from './data/store.svelte';
import type { ListFilter } from './listkit';

export function projectFilter<T extends { scope: string }>(): ListFilter<T> {
  return { key: 'scope', label: 'Project', options: () => app.model.projects.map((p) => [p.scope, `${p.scope} · ${p.name}`]), get: (r) => r.scope };
}

export function groupFilter<T>(get: (row: T) => string): ListFilter<T> {
  return {
    key: 'group',
    label: 'Group',
    options: () => app.model.groupNames.filter((n) => app.model.groups.some((g) => g.name === n && app.inView(g.scope))).map((n) => [n, n.charAt(0).toUpperCase() + n.slice(1)]),
    get,
  };
}
