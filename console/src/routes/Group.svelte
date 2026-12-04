<script lang="ts">
  import Crumbs from '../components/Crumbs.svelte';
  import Meter from '../components/Meter.svelte';
  import LiveMark from '../components/LiveMark.svelte';
  import PageHead from '../components/PageHead.svelte';
  import Pill from '../components/Pill.svelte';
  import { app } from '../lib/data/store.svelte';
  import { plural, shortKey } from '../lib/format';
  import { groupSummaries, ROUND_WORDS, waitsOf } from '../lib/groups';
  import { preview } from '../lib/preview.svelte';
  import { href } from '../lib/router';
  import { stateLook, wordLook } from '../lib/status';

  let { id }: { id: string } = $props();
  const all = $derived(groupSummaries(app.loaded, '*'));
  const group = $derived(all.find((g) => g.key === id));
  const siblings = $derived(group ? all.filter((g) => g.scope === group.scope) : []);
  const at = $derived(group ? siblings.findIndex((g) => g.key === group.key) : -1);
  const before = $derived(at > 0 ? siblings[at - 1] : null);
  const after = $derived(at >= 0 && at < siblings.length - 1 ? siblings[at + 1] : null);
  const waves = $derived.by(() => {
    const out = new Map<number, NonNullable<typeof group>['features']>();
    for (const f of group?.features ?? []) out.set(f.wave, [...(out.get(f.wave) ?? []), f]);
    return [...out].sort((a, b) => a[0] - b[0]);
  });
  const ids = $derived(new Set(group?.features.map((f) => f.id) ?? []));
  const records = $derived(app.loaded.data.records?.rows.filter((r) => r.affects.some((a) => ids.has(a))) ?? []);
  const titleOf = (ref: string) => app.loaded.data.features?.rows.find((f) => f.id === ref || shortKey(f.id) === shortKey(ref));
  const STORY: Record<string, string> = { confirmed: 'accepted', unconfirmed: 'not accepted', stale: 'changed since accept', missing: 'not written' };
  const TASKS: Record<string, string> = { confirmed: 'confirmed', unconfirmed: 'not confirmed', stale: 'changed since confirm', 'stale-story': 'older than the story', missing: 'not written' };

  $effect(() => {
    if (group) app.visit(`groups/${group.key}`, `Group · ${group.name}`);
  });
</script>

{#if group}
  <Crumbs steps={[{ label: 'Home', to: href('overview') }, { label: `Group ${group.order} · ${group.name}` }]} />
  <PageHead title={group.name} lede={group.goal ?? 'No goal is written for this group yet.'}>
    {#snippet actions()}
      {#if before}<a class="btn" href={href('groups', before.key)}>← {before.name}</a>{/if}
      {#if after}<a class="btn" href={href('groups', after.key)}>{after.name} →</a>{/if}
      <a class="btn primary" href={href('board', null, { group: `${group.scope}:group/${group.name}` })}>Open on the board</a>
    {/snippet}
  </PageHead>
  <div class="stack">
    <div class="card pad stack-sm">
      <div class="row-flex wrap">
        <span class="round {group.round}">{ROUND_WORDS[group.round] ?? group.round}</span>
        <span class="chip">Group {group.order} of {siblings.length}</span>
        {#if group.current}<span class="chip">Current group</span>{/if}
        {#if group.open}<span class="count-pill warn">{group.open} open</span>{/if}
        {#if group.blocked}<span class="count-pill bad">{group.blocked} blocked</span>{/if}
      </div>
      <p><strong>Next:</strong> {group.next}</p>
      <div class="meters">
        <Meter label="Stories accepted" n={group.stories.n} total={group.stories.total} tone="accent" />
        <Meter label="Tasks confirmed" n={group.tasksConfirmed.n} total={group.tasksConfirmed.total} tone="accent" />
        <Meter label="Tasks built" n={group.built.n} total={group.built.total} />
      </div>
    </div>

    <section>
      <div class="sec-h"><div><h2>Features by wave</h2><p class="sub">Features of one wave can be worked at the same time. A later wave waits for the ones before it.</p></div></div>
      {#each waves as [wave, features] (wave)}
        <div class="wave">
          <span class="wave-h">{wave ? `Wave ${wave}` : 'No wave yet'}<span class="sub"> · {plural(features.length, 'feature')}</span></span>
          <div class="ledger" style:--cols="minmax(0,2.2fr) 8rem minmax(0,1.2fr) minmax(0,1.2fr) 6rem">
            <div class="lrow lhead" aria-hidden="true"><span>Feature</span><span>State</span><span>Story and tasks</span><span>Waits for</span><span>Built</span></div>
            {#each features as f (f.id)}
              <a class="lrow" href={href('features', f.id)}>
                <span><span class="name">{shortKey(f.id)}</span><div class="sub">{f.title}</div></span>
                <span data-label="State"><Pill look={stateLook(f.state, f.condition)} /> <LiveMark id={f.id} /></span>
                <span data-label="Story and tasks" class="sub">Story {STORY[f.storyState ?? 'missing'] ?? f.storyState}<br />Tasks {TASKS[f.tasksState ?? 'missing'] ?? f.tasksState}</span>
                <span data-label="Waits for" class="sub">{#each [...f.dependsOn.map((d) => ({ d, kind: 'done' })), ...(f.needsContract ?? []).map((d) => ({ d, kind: 'contract' }))] as { d, kind } (`${kind}${d}`)}{@const open = waitsOf(f).some((w) => w.key === d && w.kind === kind)}<span class="chip" class:wait-note={open} title={`${titleOf(d)?.title ?? 'Unknown feature'}: ${kind === 'contract' ? 'its contract only' : 'built first'}${open ? ', still waiting' : ', ready'}`}>{d.startsWith(`${f.scope}:`) ? shortKey(d) : d}{kind === 'contract' ? ' · contract' : ''}</span> {:else}nothing{/each}</span>
                <span data-label="Built" class="num">{f.doneTasks} / {f.taskCount}</span>
              </a>
            {/each}
          </div>
        </div>
      {/each}
    </section>

    <section>
      <div class="sec-h"><div><h2>Questions and decisions</h2><p class="sub">Records that name a feature of this group.</p></div><a class="btn ghost" href={href('records')}>All records</a></div>
      {#if records.length}
        <div class="ledger" style:--cols="minmax(0,1fr)">
          {#each records as r (r.id)}
            <div class="lrow qrow">
              <button class="linkish" type="button" onclick={() => preview.openKey(r.id)}><span class="name">{shortKey(r.id)}</span><span class="sub">{r.title}</span></button>
              <span class="row-flex wrap">{#each r.affects.filter((a) => ids.has(a)) as a (a)}<a class="chip" href={href('features', a)}>{shortKey(a)}</a>{/each}<Pill look={wordLook(r.status)} /></span>
            </div>
          {/each}
        </div>
      {:else}
        <div class="empty"><p class="muted">No record names a feature of this group.</p></div>
      {/if}
    </section>
  </div>
{:else}
  <PageHead title="Group not found" lede={id} />
  <div class="empty"><h3>No group is called {id}</h3><a class="btn" href={href('overview')}>Back to Home</a></div>
{/if}
