<script lang="ts">
  import { natural } from '../lib/order';
  // All groups, or one group: a group name is shared by the projects, each keeps its own order.
  import Ctx from '../components/Ctx.svelte';
  import GroupCard from '../components/GroupCard.svelte';
  import Icon from '../components/Icon.svelte';
  import Ident from '../components/Ident.svelte';
  import ListKit from '../components/ListKit.svelte';
  import LiveMark from '../components/LiveMark.svelte';
  import Mk from '../components/Mk.svelte';
  import PTag from '../components/PTag.svelte';
  import State from '../components/State.svelte';
  import Track from '../components/Track.svelte';
  import WaitChip from '../components/WaitChip.svelte';
  import { app } from '../lib/data/store.svelte';
  import type { ListConfig } from '../lib/listkit';
  import { ROUND_WORD, STAGE_NAME, age, summarize, type Feature, type GroupSummary, type Task } from '../lib/model';
  import DecisionCard from '../components/DecisionCard.svelte';
  import { arrive, move } from '../lib/motion';
  import { href } from '../lib/router';

  const m = $derived(app.model);
  const names = $derived(m.groupNames.filter((n) => m.groups.some((g) => g.name === n && app.inView(g.scope))));
  const name = $derived(app.route.param && names.includes(app.route.param) ? app.route.param : null);
  const all = $derived(names.map((n) => summarize(m, n, app.inView)));
  const s = $derived(name ? summarize(m, name, app.inView) : null);
  const idx = $derived(name ? names.indexOf(name) : -1);
  const waves = $derived(s ? Math.max(1, ...s.features.map((f) => f.wave)) : 1);
  const current = $derived(all.find((x) => x.current) ?? all[0]);

  let by = $state<'wave' | 'status'>('wave');
  let look = $state<'cards' | 'table'>('cards');
  let sel = $state<string | null>(null);
  let tab = $state<'feature' | 'decisions'>('feature');
  let fq = $state('');
  let pscope = $state('');
  let chip = $state<'' | 'need' | 'block' | 'xwait'>('');
  let layer = $state('');
  let tq = $state('');
  let shown = $state<Record<string, number>>({});

  $effect(() => {
    app.group = name;
  });
  // A new group starts clean: no selection, no filters.
  $effect(() => {
    void name;
    sel = null;
    fq = '';
    pscope = '';
    chip = '';
    tab = 'feature';
  });

  const groupDecisions = $derived(name ? m.decisions.filter((d) => d.group === name && app.inView(d.scope)) : []);
  const crossOpen = (f: Feature) => f.waits.filter((w) => w.cross && !w.met);
  const shown_ = $derived(
    s
      ? s.features.filter(
          (f) =>
            (!pscope || f.scope === pscope) &&
            (!fq || `${f.id} ${f.title}`.toLowerCase().includes(fq.toLowerCase())) &&
            (chip === '' || (chip === 'need' && f.mood === 'wait') || (chip === 'block' && f.mood === 'block') || (chip === 'xwait' && crossOpen(f).length > 0)),
        )
      : [],
  );
  const counts = $derived({
    need: s?.features.filter((f) => f.mood === 'wait').length ?? 0,
    block: s?.features.filter((f) => f.mood === 'block').length ?? 0,
    xwait: s?.features.filter((f) => crossOpen(f).length > 0).length ?? 0,
  });
  const picked = $derived(sel && s ? (s.features.find((f) => f.id === sel) ?? null) : null);
  const pickedDecisions = $derived(picked ? groupDecisions.filter((d) => picked.openQuestions.includes(d.id) || d.id === picked.id || d.first?.id === picked.id) : []);
  const tasksOf = (f: Feature) => f.tasks.map((t) => m.byId.get(t) as Task);
  const toggle = (id: string) => {
    sel = sel === id ? null : id;
    tab = 'feature';
  };

  const columns = [['todo', 'Planned'], ['prog', 'In progress'], ['block', 'Blocked'], ['done', 'Done']] as const;
  const inColumn = (t: Task, mood: string) => t.mood === mood && (!layer || t.layer === layer) && (!tq || `${t.id} ${t.title}`.toLowerCase().includes(tq.toLowerCase()));
  const layers = $derived(s ? [...new Set(s.tasks.map((t) => t.layer ?? ''))].filter(Boolean).sort() : []);

  const config: ListConfig<GroupSummary> = {
    noun: 'groups',
    search: (g) => g.name,
    filters: [{ key: 'round', label: 'Round', options: () => Object.entries(ROUND_WORD), get: (g) => g.round }],
    toggles: [
      { key: 'blk', label: 'Has blocked', test: (g) => g.blocked > 0 },
      { key: 'xw', label: 'Has cross-project waits', test: (g) => g.crossWaits > 0 },
      { key: 'need', label: 'Needs me', test: (g) => g.needYou > 0 },
    ],
    sorts: [
      { key: 'order', label: 'Work order', compare: (a, b) => a.order - b.order },
      { key: 'blk', label: 'Most blocked', compare: (a, b) => b.blocked - a.blocked },
      { key: 'name', label: 'Name', compare: (a, b) => natural(a.name, b.name) },
    ],
  };
</script>

<Ctx page="Work" withGroup={false} />
{#if !s}
  <div class="page-h">
    <h1><Icon name="board" />Work</h1>
    {#if current}<div class="seg" role="group" aria-label="Show"><button type="button" aria-pressed="true">All groups</button><button type="button" aria-pressed="false" onclick={() => (location.hash = href('work', current.name))}>One group</button></div>{/if}
  </div>
  <p class="sub lede">{app.scope === '*' && m.projects.length > 1 ? 'A group name is shared by the projects. Each project keeps its own order (#).' : 'In this project’s work order.'}</p>
  <ListKit id="groups" rows={all} {config} keyOf={(g) => g.name}>
    {#snippet card(g: GroupSummary)}<GroupCard s={g} />{/snippet}
  </ListKit>
{:else}
  <div class="ghead">
    <div><h1>{s.name}</h1>{#if s.goal}<p class="sub">{s.goal}</p>{/if}</div>
    <div class="gnav">
      <a class="btn icon" aria-disabled={idx <= 0} href={idx > 0 ? href('work', names[idx - 1]) : undefined} aria-label="Previous group"><Icon name="left" /></a>
      <select class="fsel" aria-label="Group" value={s.name} onchange={(e) => (location.hash = href('work', e.currentTarget.value))}>{#each names as n (n)}<option value={n}>{n}</option>{/each}</select>
      <a class="btn icon" aria-disabled={idx >= names.length - 1} href={idx < names.length - 1 ? href('work', names[idx + 1]) : undefined} aria-label="Next group"><Icon name="chevron" /></a>
      <a class="btn" href={href('work')}>All groups</a>
    </div>
  </div>
  <div class="psum">
    {#each s.groups as g (g.key)}
      {@const at = ['features', 'tasks', 'done'].indexOf(g.round)}
      {@const fs = g.features.map((id) => m.byId.get(id) as { mood: string })}
      <div class="c">
        <div class="c-top"><PTag scope={g.scope} /><span class="sub">{m.projects.find((p) => p.scope === g.scope)?.name}</span><span class="spacer"></span><span class="ord">#{g.order} in {g.scope}</span>{#if g.current}<span class="cur">NOW</span>{/if}</div>
        <div class="steps3">{#each ['Features', 'Feature by feature', 'Done'] as l, i (l)}<span class:past={i < at} class:here={i === at}>{l}</span>{/each}</div>
        <div class="meta"><span>{fs.length} features</span><span>{fs.filter((f) => f.mood === 'block').length} blocked</span><span>{fs.filter((f) => f.mood === 'wait').length} need you</span></div>
      </div>
    {/each}
  </div>
  <div class="tools" role="toolbar" aria-label="Filter the features">
    <div class="seg" role="group" aria-label="View"><button type="button" aria-pressed={by === 'wave'} onclick={() => (by = 'wave')}><Icon name="layers" />Features by wave</button><button type="button" aria-pressed={by === 'status'} onclick={() => (by = 'status')}><Icon name="board" />Tasks by status</button></div>
    {#if by === 'wave'}
      <label class="fsearch"><Icon name="search" /><span class="sr-only">Search features</span><input type="search" bind:value={fq} placeholder="Search features" /></label>
      {#if s.groups.length > 1}
        <div class="seg" role="group" aria-label="Project"><button type="button" aria-pressed={pscope === ''} onclick={() => (pscope = '')}>All</button>{#each s.groups as g (g.key)}<button type="button" aria-pressed={pscope === g.scope} onclick={() => (pscope = pscope === g.scope ? '' : g.scope)}>{g.scope}</button>{/each}</div>
      {/if}
      <div class="chips2">
        <button class="fchip" type="button" aria-pressed={chip === 'need'} onclick={() => (chip = chip === 'need' ? '' : 'need')}>Needs you <b>{counts.need}</b></button>
        <button class="fchip" type="button" aria-pressed={chip === 'block'} onclick={() => (chip = chip === 'block' ? '' : 'block')}>Blocked <b>{counts.block}</b></button>
        <button class="fchip" type="button" aria-pressed={chip === 'xwait'} onclick={() => (chip = chip === 'xwait' ? '' : 'xwait')}>Waiting on another project <b>{counts.xwait}</b></button>
      </div>
      <span class="spacer"></span>
      <div class="seg" role="group" aria-label="Show as"><button type="button" aria-pressed={look === 'cards'} onclick={() => (look = 'cards')}>Cards</button><button type="button" aria-pressed={look === 'table'} onclick={() => (look = 'table')}>Table</button></div>
    {:else}
      <label class="fsearch"><Icon name="search" /><span class="sr-only">Search tasks</span><input type="search" bind:value={tq} placeholder="Search tasks" /></label>
      <select class="fsel" class:set={!!layer} aria-label="Layer" bind:value={layer}><option value="">Layer: All</option>{#each layers as l (l)}<option value={l}>Layer: {l}</option>{/each}</select>
    {/if}
  </div>
  {#key by}
  <div in:arrive={{ y: 8 }}>
  {#if by === 'wave'}
    <div class="room">
      <div class="room-main">
        {#each Array.from({ length: waves }, (_, i) => i + 1) as w (w)}
          {@const inWave = shown_.filter((f) => f.wave === w)}
          {#if inWave.length || (!fq && !pscope && !chip)}
            <section class="wave" aria-label="Wave {w}">
              <h2>Wave {w}<small>{inWave.length} feature{inWave.length === 1 ? '' : 's'}</small></h2>
              {#if !inWave.length}
                <p class="sub">Nothing in this wave.</p>
              {:else if look === 'cards'}
                <div class="sqgrid">
                  {#each inWave as f (f.id)}
                    {@const ts = tasksOf(f)}
                    {@const xw = crossOpen(f)}
                    <button class="sq" type="button" animate:move aria-pressed={sel === f.id} class:blocked={f.mood === 'block'} class:need={f.mood === 'wait'} onclick={() => toggle(f.id)}>
                      <span class="sq-top"><PTag scope={f.scope} /><Ident id={f.id} plain /><LiveMark id={f.id} /></span>
                      <State mood={f.mood} />
                      <span class="sq-t">{f.title}</span>
                      <span class="sq-foot">
                        <Track stage={f.stage} />
                        <span class="tlabel"><span>{ts.length ? `${ts.filter((t) => t.mood === 'done').length}/${ts.length} tasks` : f.criteria.length ? `${f.criteria.length} criteria` : '—'}</span><b>{STAGE_NAME[f.stage]}</b></span>
                        {#each xw as wt (wt.id + wt.kind)}<WaitChip wait={wt} />{/each}
                      </span>
                    </button>
                  {/each}
                </div>
              {:else}
                <table class="rows-t">
                  <thead><tr><th scope="col">Feature</th><th scope="col">Project</th><th scope="col">State</th><th scope="col">Station</th><th scope="col">Waits for</th></tr></thead>
                  <tbody>
                    {#each inWave as f (f.id)}
                      <tr class:on={sel === f.id}>
                        <td><button class="rowbtn" type="button" aria-pressed={sel === f.id} onclick={() => toggle(f.id)}><Ident id={f.id} plain /> {f.title}</button></td>
                        <td><PTag scope={f.scope} /></td>
                        <td><State mood={f.mood} /></td>
                        <td>{STAGE_NAME[f.stage]}</td>
                        <td>{#each crossOpen(f) as wt (wt.id + wt.kind)}<WaitChip wait={wt} />{:else}<span class="sub">—</span>{/each}</td>
                      </tr>
                    {/each}
                  </tbody>
                </table>
              {/if}
            </section>
          {/if}
        {/each}
        {#if !shown_.length}<div class="empty"><h3>No features match</h3><p>Clear a filter to see the whole group.</p><button class="btn" type="button" onclick={() => { fq = ''; pscope = ''; chip = ''; }}>Clear filters</button></div>{/if}
      </div>
      <aside class="panel" aria-label="Feature and decisions">
        <div class="seg" role="group" aria-label="Panel"><button type="button" aria-pressed={tab === 'feature'} onclick={() => (tab = 'feature')}>This feature</button><button type="button" aria-pressed={tab === 'decisions'} onclick={() => (tab = 'decisions')}>Decisions <b class="num">{groupDecisions.length}</b></button></div>
        {#key `${tab}|${sel ?? ''}`}
        <div class="panel-b" in:arrive={{ y: 4 }}>
          {#if tab === 'decisions'}
            {#if !groupDecisions.length}<p class="sub">Nothing waits on you in this group.</p>{/if}
            {#each groupDecisions as d (d.id)}<DecisionCard {d} />{/each}
          {:else if !picked}
            <p class="sub">Select a feature to see its state, what it waits for and the questions still open.</p>
          {:else}
            {@const ts = tasksOf(picked)}
            <div class="c-top"><PTag scope={picked.scope} /><Ident id={picked.id} plain /><span class="spacer"></span><State mood={picked.mood} /></div>
            <h2 class="panel-h">{picked.title}</h2>
            <div class="tlabel"><span>{picked.group} · wave {picked.wave}</span><b>{STAGE_NAME[picked.stage]}</b></div>
            <Track stage={picked.stage} />
            <p class="sub">{ts.length ? `${ts.filter((t) => t.mood === 'done').length} of ${ts.length} tasks done` : `${picked.criteria.length} criteria, no tasks yet`}{picked.updated ? ` · updated ${age(picked.updated, app.today)}` : ''}</p>
            {#each pickedDecisions as d (d.id)}<DecisionCard {d} />{/each}
            {#if !pickedDecisions.length && picked.openQuestions.length}<p class="pill warn">{picked.openQuestions.length} open question{picked.openQuestions.length > 1 ? 's' : ''}</p>{/if}
            {#if picked.waits.length}
              <div class="stack-sm"><h3>Waits for</h3><span class="row-flex wrap">{#each picked.waits as wt (wt.id + wt.kind)}<WaitChip wait={wt} />{/each}</span></div>
            {/if}
            {#if picked.neededBy.length}
              <div class="stack-sm"><h3>Needed by</h3><span class="row-flex wrap">{#each picked.neededBy as nb (nb.id)}<Ident id={nb.id} /><span class="sub">· {nb.kind}</span>{/each}</span></div>
            {/if}
            <div class="row-flex wrap"><a class="btn primary" href={href('features', picked.id)}>Open the feature</a><button class="btn plain" type="button" onclick={() => (app.peek = picked.id)}>Details</button></div>
          {/if}
        </div>
        {/key}
      </aside>
    </div>
  {:else if !s.tasks.length}
    <div class="empty">No tasks yet. Tasks are written once every feature of this group is accepted.</div>
  {:else}
    <div class="board">
      {#each columns as [mood, label] (mood)}
        {@const list = s.tasks.filter((t) => inColumn(t, mood))}
        {@const n = shown[mood] ?? 8}
        <div class="bcol">
          <h3><Mk kind={mood} />{label}<span class="sub num">{list.length}</span></h3>
          {#each list.slice(0, n) as t (t.id)}
            <button class="tcard" animate:move type="button" onclick={() => (app.peek = t.id)}>
              <small><Ident id={t.id} plain /> · {(m.byId.get(t.feature) as { title: string } | undefined)?.title ?? ''}</small>{t.title}<small>{t.layer ?? ''}{t.why ? ` · ${t.why}` : ''}</small>
            </button>
          {/each}
          {#if list.length > n}<button class="btn sm" type="button" onclick={() => (shown[mood] = n + 8)}>Show {Math.min(8, list.length - n)} more of {list.length - n}</button>{/if}
        </div>
      {/each}
    </div>
  {/if}
  </div>
  {/key}
{/if}
