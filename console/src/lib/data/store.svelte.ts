import { act } from '../act.svelte';
import { empty, loadAll, type Loaded } from './loader';
import { liveByKey, parseLive, type LiveSnapshot } from '../live';
import { computeMetrics } from './metrics';
import { buildModel } from '../model';
import { graphIndex, inScope, rows } from './selectors';
import { applyPrefs, loadPrefs, savePref, type Prefs } from '../prefs';
import { loadRecent, saveRecent, withRecent, type Recent } from '../recent';
import { parseHash, type Route } from '../router';

class App {
  loaded = $state<Loaded>(empty('loading'));
  scope = $state('*');
  route = $state<Route>(parseHash(location.hash));
  prefs = $state<Prefs>(loadPrefs());
  menuOpen = $state(false);
  paletteOpen = $state(false);
  /** The feature and group pages opened last, newest first. */
  recent = $state<Recent[]>(loadRecent());
  today = new Date();

  scopes = $derived(rows.scopes(this.loaded));
  features = $derived(inScope(rows.features(this.loaded), this.scope));
  tasks = $derived(inScope(rows.tasks(this.loaded), this.scope));
  records = $derived(inScope(rows.records(this.loaded), this.scope));
  registry = $derived(inScope(rows.registry(this.loaded), this.scope));
  results = $derived(inScope(rows.results(this.loaded), this.scope));
  findings = $derived(inScope(rows.findings(this.loaded), this.scope));
  graph = $derived(graphIndex(this.loaded));
  metrics = $derived(computeMetrics(this.loaded, this.scope));
  /** The whole program as the screens read it (lib/model.ts). */
  model = $derived(buildModel(this.loaded));
  /** The group picked in the sidebar: a name the projects share; null shows every group. */
  group = $state<string | null>(null);
  /** The item shown in the details drawer. */
  peek = $state<string | null>(null);
  /** Search, filters, sort and page of each list, kept while the page is open. */
  lists = $state<Record<string, ListState>>({});
  /** A short line that confirms what just happened. */
  toast = $state('');
  private toastTimer: ReturnType<typeof setTimeout> | undefined;
  /** What is being worked on right now (heartbeats), from the server's /live; null when idle. */
  live = $state<LiveSnapshot | null>(null);
  liveItems = $derived(liveByKey(this.live));
  /** live: the server answers /live; index: a plain server, so only the data index is watched. */
  watching = $state<'live' | 'index' | 'off'>('off');
  private stamp = '';
  private polling = false;

  /** Load the data. Quiet keeps the current page on screen and swaps only to a clean set. */
  async reload(quiet = false): Promise<void> {
    if (!quiet) this.loaded = empty('loading');
    const next = await loadAll();
    if (quiet && this.loaded.status === 'ready' && (next.status !== 'ready' || next.invalid.length)) return;
    this.loaded = next;
    const scopes = rows.scopes(this.loaded);
    if (this.scope !== '*' && !scopes.some((s) => s.scope === this.scope)) this.scope = '*';
  }

  /** One look at the server: new heartbeats are shown, new data is loaded. */
  async poll(get: typeof fetch = fetch): Promise<void> {
    if (this.polling || this.watching === 'off') return;
    this.polling = true;
    try {
      if (this.watching === 'live') {
        const res = await get('./live', { cache: 'no-store' });
        if (res.status === 404) {
          this.watching = 'index';
          this.live = null;
        } else if (res.ok) {
          const snap = parseLive(await res.text());
          if (!snap || snap.stamp === this.stamp) return;
          this.stamp = snap.stamp;
          this.live = snap.projects.some((p) => p.run || p.items.length) ? snap : null;
        } else return;
      }
      await this.loadIfChanged(get);
    } catch {
      // The server stopped or the network blinked; the next look tries again.
    } finally {
      this.polling = false;
    }
  }

  private async loadIfChanged(get: typeof fetch): Promise<void> {
    if (this.loaded.status === 'loading') return;
    const res = await get('./data/index.json', { cache: 'no-store' });
    if (!res.ok) return;
    let digest: unknown;
    try {
      digest = (JSON.parse(await res.text()) as { digest?: unknown }).digest;
    } catch {
      return; // caught mid-write; the next look reads it whole
    }
    if (typeof digest === 'string' && digest !== this.loaded.index?.digest) await this.reload(true);
  }

  /** Change the query part of the address (table filters, the preview) without leaving the page. */
  setQuery(changes: Record<string, string | null>, push = false): void {
    const [path, search = ''] = location.hash.replace(/^#/, '').split('?');
    const query = new URLSearchParams(search);
    for (const [name, value] of Object.entries(changes)) {
      if (value === null || value === '') query.delete(name);
      else query.set(name, value);
    }
    const text = query.toString();
    const next = `#${path || '/overview'}${text ? `?${text}` : ''}`;
    if (next === location.hash) return;
    const url = location.pathname + location.search + next;
    if (push) history.pushState(null, '', url);
    else history.replaceState(null, '', url);
    this.route = parseHash(location.hash);
  }

  /** Remember a page the person opened, so Home can offer it again. */
  visit(path: string, label: string): void {
    if (this.recent[0]?.path === path && this.recent[0]?.label === label) return;
    this.recent = withRecent(this.recent, { path, label });
    saveRecent(this.recent);
  }

  /** The ID as this view reads it: in its own project an ID needs no prefix. */
  inView = (scope: string): boolean => this.scope === '*' || this.scope === scope;
  /** The project IDs are read from: the one picked, or the only one there is. */
  home = $derived(this.scope === '*' && this.model.projects.length === 1 ? this.model.projects[0].scope : this.scope);

  list(key: string): ListState {
    this.lists[key] ??= { q: '', filters: {}, toggles: {}, sort: '', page: 1, size: 12, open: false };
    return this.lists[key];
  }

  say(text: string): void {
    this.toast = text;
    clearTimeout(this.toastTimer);
    this.toastTimer = setTimeout(() => (this.toast = ''), 3200);
  }

  /** Copy what to tell the agent; say it instead when the browser will not copy. */
  async ask(text: string): Promise<void> {
    try {
      await navigator.clipboard.writeText(text);
      this.say(`Copied: “${text}”. Paste it to your agent.`);
    } catch {
      this.say(`Tell your agent: “${text}”`);
    }
  }

  /** Pick a project (or '*'); the group filter and list pages start over. */
  setScope(scope: string): void {
    this.scope = scope;
    this.group = null;
    for (const l of Object.values(this.lists)) {
      l.page = 1;
      delete l.filters.scope;
    }
  }

  setPref<K extends keyof Prefs>(name: K, value: Prefs[K]): void {
    this.prefs[name] = value;
    savePref(name, value as string | boolean | number);
    applyPrefs(this.prefs);
  }
}

export interface ListState {
  q: string;
  filters: Record<string, string>;
  toggles: Record<string, boolean>;
  sort: string;
  page: number;
  size: number;
  /** The filters are unfolded on a small screen. */
  open: boolean;
}

export const app = new App();

export function startApp(): void {
  applyPrefs(app.prefs);
  matchMedia('(prefers-color-scheme: dark)').addEventListener('change', () => applyPrefs(app.prefs));
  addEventListener('hashchange', () => {
    app.route = parseHash(location.hash);
    app.menuOpen = false;
    app.peek = null;
  });
  const first = app.reload();
  if (location.protocol === 'http:' || location.protocol === 'https:') {
    app.watching = 'live';
    void act.init(); // the console server says whether this page may write
    void first.then(() => app.poll()); // an open run shows at once, not after the first interval
    // Every two seconds while the tab is visible; a hidden tab looks again when shown.
    setInterval(() => { if (!document.hidden) void app.poll(); }, 2000);
    document.addEventListener('visibilitychange', () => { if (!document.hidden) void app.poll(); });
  }
}
