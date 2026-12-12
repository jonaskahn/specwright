<script lang="ts">
  // The one menu: every page, in three steps, each with a plain line saying what it is for.
  // Where to look (which project, which group) is picked in the top bar, never here.
  import { app } from '../lib/data/store.svelte';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';
  import { SECTIONS } from './nav';

  const m = $derived(app.model);
  const here = $derived(app.route.name);
  const mine = (scope: string, group: string | null) => app.inView(scope) && (!app.group || group === app.group);
  const features = $derived(m.features.filter((f) => mine(f.scope, f.group)));
  const counts = $derived<Record<string, { n: number; word: string; hot: boolean }>>({
    decisions: { n: m.decisions.filter((d) => mine(d.scope, d.group)).length, word: 'waiting on you', hot: true },
    work: { n: features.filter((f) => f.mood === 'block').length, word: 'blocked', hot: false },
    trace: { n: features.reduce((n, f) => n + f.gaps.criteria + f.gaps.plan, 0), word: 'missing links', hot: false },
  });

  const folded = $derived(app.prefs.folded);
  const project = $derived(m.projects.find((p) => p.scope === app.scope) ?? null);
</script>

<aside class="sidebar" id="side" aria-label="Pages">
  {#each SECTIONS as sec (sec.title)}
    <div class="sb-h">{sec.title}</div>
    {#each sec.items as item (item.route)}
      {@const c = counts[item.route]}
      {@const on = here === item.route}
      <a class="tn sc" href={href(item.route)} aria-current={on ? 'page' : undefined} title="{item.label}: {item.hint}">
        <Icon name={item.icon} />
        <span class="lbl"><b>{item.label}</b><small>{item.hint}</small></span>
        {#if c && c.n > 0}<span class="count" class:hot={c.hot} class:bad={!c.hot} title="{c.n} {c.word}" aria-label="{c.n} {c.word}">{c.n}</span>{/if}
      </a>
    {/each}
  {/each}
  <div class="sb-bottom">
    <div class="sb-foot">
      {#if project}
        {#each project.codeRoots as c (c)}<span>Code: <span class="mono">{c}</span></span>{/each}
        {#if project.tracker}<span>Tracker: {project.tracker}</span>{/if}
      {/if}
      <span>Data: {app.loaded.index?.layout ?? ''} · kit {app.loaded.index?.kit ?? ''}</span>
    </div>
    <button class="btn icon plain sb-toggle" type="button" aria-controls="side" aria-expanded={!folded} aria-label={folded ? 'Expand the menu' : 'Collapse the menu'} title={folded ? 'Expand the menu' : 'Collapse the menu'} onclick={() => app.setPref('folded', !app.prefs.folded)}><Icon name="sidebar" /></button>
  </div>
</aside>
