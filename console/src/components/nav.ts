export interface NavItem {
  route: string;
  label: string;
  icon: string;
  /** One plain line saying what the page is for, so nobody has to remember. */
  hint: string;
}

/** The pages, in three plain steps. The sidebar and the phone tab bar both read this list. */
export const SECTIONS: { title: string; items: NavItem[] }[] = [
  {
    title: 'Today',
    items: [
      { route: 'home', label: 'Home', icon: 'home', hint: 'Where things stand' },
      { route: 'decisions', label: 'Decisions', icon: 'inbox', hint: 'What is waiting on you' },
    ],
  },
  {
    title: 'Delivery',
    items: [
      { route: 'work', label: 'Work', icon: 'board', hint: 'Features in waves, and their tasks' },
      { route: 'features', label: 'Features', icon: 'features', hint: 'Every feature, searchable' },
    ],
  },
  {
    title: 'Evidence',
    items: [
      { route: 'records', label: 'Records', icon: 'records', hint: 'Decisions and changes on file' },
      { route: 'trace', label: 'Trace', icon: 'trace', hint: 'Links and gaps between items' },
    ],
  },
];

export const NAV: NavItem[] = SECTIONS.flatMap((s) => s.items);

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
