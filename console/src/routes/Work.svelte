<script lang="ts">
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
  import { ROUND_WORD, STAGE_NAME, summarize, type GroupSummary, type Task } from '../lib/model';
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
  let layer = $state('');
  let tq = $state('');
  let shown = $state<Record<string, number>>({});

  $effect(() => {
    app.group = name;
  });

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
      { key: 'name', label: 'Name', compare: (a, b) => a.name.localeCompare(b.name) },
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
      {@const at = ['stories', 'tasks', 'done'].indexOf(g.round)}
      {@const fs = g.features.map((id) => m.byId.get(id) as { mood: string })}
      <div class="c">
        <div class="c-top"><PTag scope={g.scope} /><span class="sub">{m.projects.find((p) => p.scope === g.scope)?.name}</span><span class="spacer"></span><span class="ord">#{g.order} in {g.scope}</span>{#if g.current}<span class="cur">NOW</span>{/if}</div>
        <div class="steps3">{#each ['Stories', 'Feature by feature', 'Done'] as l, i (l)}<span class:past={i < at} class:here={i === at}>{l}</span>{/each}</div>
        <div class="meta"><span>{fs.length} features</span><span>{fs.filter((f) => f.mood === 'block').length} blocked</span><span>{fs.filter((f) => f.mood === 'wait').length} need you</span></div>
      </div>
    {/each}
  </div>
  <div class="row-flex wrap mb-sm">
    <div class="seg" role="group" aria-label="View"><button type="button" aria-pressed={by === 'wave'} onclick={() => (by = 'wave')}><Icon name="layers" />Features by wave</button><button type="button" aria-pressed={by === 'status'} onclick={() => (by = 'status')}><Icon name="board" />Tasks by status</button></div>
    <span class="spacer"></span>
    {#if by === 'status'}
      <label class="fsearch"><Icon name="search" /><span class="sr-only">Search tasks</span><input type="search" bind:value={tq} placeholder="Search tasks" /></label>
      <select class="fsel" class:set={!!layer} aria-label="Layer" bind:value={layer}><option value="">Layer: All</option>{#each layers as l (l)}<option value={l}>Layer: {l}</option>{/each}</select>
    {:else}
      <span class="sub">A wave starts when what it waits for inside its project is settled.</span>
    {/if}
  </div>
  {#key by}
  <div in:arrive={{ y: 8 }}>
  {#if by === 'wave'}
    <div class="lanes" style:--waves={waves}>
      <div class="lane whead"><div class="lane-h">Project</div>{#each Array.from({ length: waves }, (_, i) => i + 1) as w (w)}<div class="wcol">Wave {w}</div>{/each}</div>
      {#each s.groups as g (g.key)}
        {@const fs = s.features.filter((f) => f.scope === g.scope)}
        <div class="lane">
          <div class="lane-h"><PTag scope={g.scope} /><b>{m.projects.find((p) => p.scope === g.scope)?.name}</b><span class="sub">{fs.length} features</span></div>
          {#each Array.from({ length: waves }, (_, i) => i + 1) as w (w)}
            <div class="wcol">
              {#each fs.filter((f) => f.wave === w) as f (f.id)}
                {@const ts = f.tasks.map((t) => m.byId.get(t) as Task)}
                <a class="fmini" animate:move class:blocked={f.mood === 'block'} class:need={f.mood === 'wait'} href={href('features', f.id)}>
                  <span class="row-flex"><Ident id={f.id} plain /><LiveMark id={f.id} /><span class="spacer"></span><State mood={f.mood} /></span>
                  <span class="t">{f.title}</span>
                  <span class="tlabel"><span>{ts.length ? `${ts.filter((t) => t.mood === 'done').length}/${ts.length} tasks` : f.criteria.length ? `${f.criteria.length} criteria` : '—'}</span><b>{STAGE_NAME[f.stage]}</b></span>
                  <Track stage={f.stage} />
                  {#each f.waits.filter((x) => x.cross) as wt (wt.id + wt.kind)}<WaitChip wait={wt} />{/each}
                </a>
              {:else}<span class="sub">—</span>{/each}
            </div>
          {/each}
        </div>
      {/each}
    </div>
  {:else if !s.tasks.length}
    <div class="empty">No tasks yet. Tasks are written once every story of this group is accepted.</div>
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
