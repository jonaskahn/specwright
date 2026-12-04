// The pages a person opened last, kept in this browser only. Storage can be blocked, so every
// access is guarded and the list simply stays empty.

const KEY = 'specwright-recent';
const KEEP = 6;

export interface Recent {
  /** `features/<id>` or `groups/<scope>/<name>`. */
  path: string;
  label: string;
}

export function loadRecent(): Recent[] {
  try {
    const parsed = JSON.parse(localStorage.getItem(KEY) ?? '[]');
    return Array.isArray(parsed) ? parsed.filter((r) => typeof r?.path === 'string' && typeof r?.label === 'string').slice(0, KEEP) : [];
  } catch {
    return [];
  }
}

/** The list with this page first, each page once. */
export function withRecent(list: Recent[], entry: Recent): Recent[] {
  return [entry, ...list.filter((r) => r.path !== entry.path)].slice(0, KEEP);
}

export function saveRecent(list: Recent[]): void {
  try {
    localStorage.setItem(KEY, JSON.stringify(list));
  } catch {
    /* blocked storage: the list lasts for this page only */
  }
}
