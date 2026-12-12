<script lang="ts">
  // The place: the whole program, one project, one group. Picking one narrows every screen.
  import { app } from '../lib/data/store.svelte';
  import { agentActive, ROUND_WORD, summarize, type Round } from '../lib/model';
  import { href } from '../lib/router';
  import Agent from './Agent.svelte';
  import { fold, move } from '../lib/motion';
  import Icon from './Icon.svelte';

  const m = $derived(app.model);
  const several = $derived(m.projects.length > 1);
  const shared = $derived(m.groupNames.map((n) => summarize(m, n, () => true)));
  const inPlace = $derived(m.features.filter((f) => app.inView(f.scope) && (!app.group || f.group === app.group)));
  const shortcuts = $derived([
    { icon: 'inbox', label: 'Needs my decision', n: m.decisions.filter((d) => app.inView(d.scope) && (!app.group || d.group === app.group)).length, go: () => (location.hash = href('decisions')) },
    { icon: 'block', label: 'Blocked features', n: inPlace.filter((f) => f.mood === 'block').length, go: () => preset({ mood: 'block' }, {}) },
    { icon: 'link', label: 'Waiting on another project', n: inPlace.reduce((n, f) => n + f.waits.filter((w) => w.cross && !w.met).length, 0), go: () => preset({}, { xwait: true }) },
    { icon: 'gap', label: 'Missing links', n: inPlace.reduce((n, f) => n + f.gaps.criteria + f.gaps.plan, 0), go: () => (location.hash = href('trace', null, { tab: 'gaps' })) },
  ]);
  const project = $derived(m.projects.find((p) => p.scope === app.scope) ?? null);
  const agents = $derived(m.agents.filter((a) => app.inView(a.scope)));

  function preset(filters: Record<string, string>, toggles: Record<string, boolean>) {
    const s = app.list('features');
    s.q = '';
    s.filters = filters;
    s.toggles = toggles;
    s.page = 1;
    location.hash = href('features');
  }

  function pickScope(scope: string) {
    app.setScope(scope);
    app.menuOpen = false;
  }

  function pickGroup(name: string) {
    app.group = app.group === name ? null : name;
    app.menuOpen = false;
    const name_ = app.route.name;
    if (app.group && (name_ === 'home' || name_ === 'work' || (name_ === 'features' && app.route.param))) location.hash = href('work', app.group);
    else if (!app.group && name_ === 'work') location.hash = href('work');
  }

  const folded = $derived(app.prefs.folded);
  function toggleSide() {
    if (matchMedia('(max-width: 900px)').matches) app.menuOpen = false;
    else app.setPref('folded', !app.prefs.folded);
  }

  const roundKind = (r: Round, current: boolean) => (current ? 'tasks' : r === 'empty' ? 'none' : r);
</script>

<aside class="sidebar" id="side" aria-label="Projects and groups">
  <div class="sb-prog">
    <span class="ic"><Icon name="stack" /></span>
    <div class="lbl"><b>{several ? 'Program' : (m.projects[0]?.name ?? 'Project')}</b><small>{several ? `${m.projects.length} projects` : (m.projects[0]?.scope ?? '')}</small></div>
  </div>
  {#if several}
    <button class="tn" title="All projects" class:on={app.scope === '*' && !app.group} class:open={app.scope === '*'} type="button" onclick={() => pickScope('*')}>
      <Icon name="chevron" size="chev" /><Icon name="stack" /><span class="lbl">All projects</span><span class="count">{m.features.length}</span>
    </button>
    {#if app.scope === '*'}
      <div class="tg-group" transition:fold>
      {#each shared as s (s.name)}
        <button class="tg" animate:move class:on={app.group === s.name} type="button" title={ROUND_WORD[s.round]} onclick={() => pickGroup(s.name)}>
          <i class="rm {roundKind(s.round, s.current)}" aria-hidden="true"></i><span class="label">{s.name}</span>{#if s.current}<span class="now-t">NOW</span>{/if}
          <span class="pdots" title={s.groups.map((g) => g.scope).join(', ')}>{#each s.groups as g (g.key)}<i class="pc-{m.projects.find((p) => p.scope === g.scope)?.hue ?? 0}"></i>{/each}</span>
        </button>
      {/each}
      </div>
    {/if}
    <div class="sb-h"><Icon name="stack" size="sm" />Projects</div>
  {/if}
  {#each m.projects as p (p.scope)}
    {@const open = !several || app.scope === p.scope}
    {@const mine = m.groups.filter((g) => g.scope === p.scope)}
    {#if several}
      <button class="tn pc-{p.hue}" title="{p.scope} · {p.name}" class:on={app.scope === p.scope && !app.group} class:open type="button" onclick={() => pickScope(p.scope)}>
        <Icon name="chevron" size="chev" /><i class="pdot"></i><span class="pname"><span class="code">{p.scope}</span><span class="lbl">{p.name}</span></span><span class="count">{m.features.filter((f) => f.scope === p.scope).length}</span>
      </button>
    {/if}
    {#if open}
      <div class="tg-group" transition:fold>
      {#each mine as g (g.key)}
        {@const done = g.features.filter((id) => (m.byId.get(id) as { stage: string }).stage === 'done').length}
        <button class="tg" class:on={app.group === g.name} type="button" title={ROUND_WORD[g.round]} onclick={() => pickGroup(g.name)}>
          <span class="o">{g.order}</span><i class="rm {roundKind(g.round, g.current)}" aria-hidden="true"></i><span class="label">{g.name}</span>{#if g.current}<span class="now-t">NOW</span>{/if}<span class="count">{done}/{g.features.length}</span>
        </button>
      {/each}
      </div>
    {/if}
  {/each}
  <div class="sb-key" aria-label="Round of a group">
    <span><i class="rm done"></i>Done</span><span><i class="rm tasks"></i>Building</span><span><i class="rm stories"></i>Stories</span><span><i class="rm none"></i>Empty</span>
  </div>
  {#if agents.length}
    <div class="sb-h"><Icon name="bot" size="sm" />Agents</div>
    {#each agents as a (a.scope + a.who)}
      <button class="tn" type="button" title={agentActive(a.last, Date.now()) ? 'Working' : 'Quiet'} onclick={() => { location.hash = href('home'); app.menuOpen = false; }}>
        <span class="row-flex"><Agent who={a.who} bare dot={agentActive(a.last, Date.now()) ? 'live' : 'quiet'} /><span class="lbl">{a.who}{#if a.item} · <span class="mono">{a.item.split(':').pop()}</span>{/if}</span></span>
      </button>
    {/each}
  {/if}
  <div class="sb-h"><Icon name="flag" size="sm" />Shortcuts{app.group ? ` · ${app.group}` : ''}</div>
  {#each shortcuts as s (s.label)}
    <button class="tn sc" type="button" title={s.label} aria-label="{s.label}: {s.n}" onclick={() => { s.go(); app.menuOpen = false; }}><Icon name={s.icon} /><span class="lbl">{s.label}</span><span class="count" class:hot={s.n > 0}>{s.n}</span></button>
  {/each}
  <div class="sb-bottom">
    <div class="sb-foot">
    {#if project}
      {#each project.codeRoots as c (c)}<span>Code: <span class="mono">{c}</span></span>{/each}
      {#if project.tracker}<span>Tracker: {project.tracker}</span>{/if}
    {:else if several}
      <span>Each project keeps its own order and records.</span>
    {/if}
    <span>Data: {app.loaded.index?.layout ?? ''} · kit {app.loaded.index?.kit ?? ''}</span>
    </div>
    <button class="btn icon plain sb-toggle" type="button" aria-controls="side" aria-expanded={!folded} aria-label={folded ? 'Expand the sidebar' : 'Collapse the sidebar'} title={folded ? 'Expand the sidebar' : 'Collapse the sidebar'} onclick={toggleSide}><Icon name="sidebar" /></button>
  </div>
</aside>
