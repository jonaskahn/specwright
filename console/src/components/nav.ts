export interface NavItem {
  route: string;
  label: string;
  icon: string;
}

/** The main menu: what to look at. The sidebar picks where (a project, a group). */
export const NAV: NavItem[] = [
  { route: 'home', label: 'Home', icon: 'home' },
  { route: 'decisions', label: 'Decisions', icon: 'inbox' },
  { route: 'work', label: 'Work', icon: 'board' },
  { route: 'features', label: 'Features', icon: 'features' },
  { route: 'records', label: 'Records', icon: 'records' },
  { route: 'trace', label: 'Trace', icon: 'trace' },
];

/** Pages that are gone or renamed: an old link lands on the page that took over. */
export const MOVED: Record<string, string> = {
  overview: 'home',
  board: 'work',
  tasks: 'work',
  groups: 'work',
  graph: 'trace',
  tree: 'trace',
  quality: 'trace',
};
