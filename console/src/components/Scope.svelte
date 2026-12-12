<script lang="ts">
  // "Showing": the one place to narrow every page to a project or a group. It always says what is on.
  import { app } from '../lib/data/store.svelte';
  import { drop } from '../lib/motion';
  import { ROUND_WORD, summarize, type Round } from '../lib/model';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';

  let open = $state(false);
  let host: HTMLElement | undefined = $state();

  const m = $derived(app.model);
  const several = $derived(m.projects.length > 1);
  const project = $derived(m.projects.find((p) => p.scope === app.scope) ?? null);
  const narrowed = $derived(app.scope !== '*' || !!app.group);
  const shared = $derived(m.groupNames.map((n) => summarize(m, n, () => true)));
  const mineGroups = $derived(m.groups.filter((g) => g.scope === app.scope));
  const rounds = $derived(
    app.scope === '*' || !project
      ? shared.map((s) => ({ key: s.name, name: s.name, round: s.round, current: s.current, note: `${s.features.filter((f) => f.stage === 'done').length}/${s.features.length}` }))
      : mineGroups.map((g) => ({ key: g.key, name: g.name, round: g.round, current: g.current, note: `${g.features.filter((id) => (m.byId.get(id) as { stage: string }).stage === 'done').length}/${g.features.length}` })),
  );
  const projectWord = $derived(!several ? '' : project ? `${project.scope} · ${project.name}` : 'All projects');
  const label = $derived([projectWord, app.group ?? 'All groups'].filter(Boolean).join(' · '));
  const roundKind = (r: Round, current: boolean) => (current ? 'tasks' : r === 'empty' ? 'none' : r);

  function pickScope(scope: string) {
    app.setScope(scope);
  }

  function pickGroup(name: string | null) {
    app.group = name;
    open = false;
    const page = app.route.name;
    if (name && (page === 'home' || page === 'work' || (page === 'features' && app.route.param))) location.hash = href('work', name);
    else if (!name && page === 'work') location.hash = href('work');
  }

  function everything() {
    app.setScope('*');
    open = false;
    if (app.route.name === 'work') location.hash = href('work');
  }

  function onWindow(e: Event) {
    if (open && host && e.target instanceof Node && !host.contains(e.target)) open = false;
  }
  function onKey(e: KeyboardEvent) {
    if (open && e.key === 'Escape') open = false;
  }
</script>

<svelte:window onpointerdown={onWindow} onkeydown={onKey} />

<div class="pop-host scope" bind:this={host}>
  <button class="scope-btn" class:narrowed type="button" aria-expanded={open} aria-haspopup="dialog" onclick={() => (open = !open)} title="Choose what every page shows">
    <Icon name="stack" /><span class="sc-k">Showing</span><span class="sc-v">{label}</span><Icon name="chevron" size="chev" />
  </button>
  {#if open}
    <div class="menu scope-menu" transition:drop role="dialog" aria-label="Choose what to show">
      {#if several}
        <div class="sc-h">Project</div>
        <button class="opt" class:on={app.scope === '*'} type="button" onclick={() => pickScope('*')}><span class="lbl">All projects</span><span class="count">{m.features.length}</span></button>
        {#each m.projects as p (p.scope)}
          <button class="opt pc-{p.hue}" class:on={app.scope === p.scope} type="button" onclick={() => pickScope(p.scope)}>
            <i class="pdot"></i><span class="lbl"><span class="code">{p.scope}</span> {p.name}</span><span class="count">{m.features.filter((f) => f.scope === p.scope).length}</span>
          </button>
        {/each}
      {/if}
      <div class="sc-h">Group</div>
      <button class="opt" class:on={!app.group} type="button" onclick={() => pickGroup(null)}><span class="lbl">All groups</span></button>
      {#each rounds as g (g.key)}
        <button class="opt" class:on={app.group === g.name} type="button" onclick={() => pickGroup(g.name)}>
          <i class="rm {roundKind(g.round, g.current)}" aria-hidden="true"></i><span class="lbl">{g.name}</span>{#if g.current}<span class="now-t">NOW</span>{/if}<span class="count" title={ROUND_WORD[g.round]}>{g.note}</span>
        </button>
      {/each}
      {#if narrowed}<button class="btn sc-reset" type="button" onclick={everything}>Show everything</button>{/if}
    </div>
  {/if}
</div>
