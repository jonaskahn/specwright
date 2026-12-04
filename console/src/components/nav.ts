export interface NavItem {
  route: string;
  label: string;
  icon: string;
}

/** Four places. A group and a feature each have a page of their own, reached from these. */
export const NAV: NavItem[] = [
  { route: 'overview', label: 'Home', icon: 'overview' },
  { route: 'board', label: 'Work', icon: 'board' },
  { route: 'features', label: 'Features', icon: 'features' },
  { route: 'records', label: 'Records', icon: 'records' },
];

/** Pages that are gone: an old link lands on the page that took over. */
export const MOVED: Record<string, string> = { tasks: 'board', graph: 'overview', tree: 'overview', quality: 'overview' };
