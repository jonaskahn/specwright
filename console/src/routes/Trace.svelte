<script lang="ts">
  import { natural } from '../lib/order';
  // From a group down to the plan that builds it, one column per level, and the missing links.
  import Ctx from '../components/Ctx.svelte';
  import Icon from '../components/Icon.svelte';
  import Ident from '../components/Ident.svelte';
  import ListKit from '../components/ListKit.svelte';
  import Mk from '../components/Mk.svelte';
  import { app } from '../lib/data/store.svelte';
  import { groupFilter, projectFilter } from '../lib/filters';
  import type { ListConfig } from '../lib/listkit';
  import { STAGE_NAME, summarize, type Criterion, type Feature, type Plan, type Task } from '../lib/model';
  import { arrive, move, soft } from '../lib/motion';
  import { href } from '../lib/router';

  interface Gap {
    id: string;
    scope: string;
    feature: string;
    group: string;
    type: 'Criterion has no task' | 'Task is in no plan';
    fix: 'sw-craft' | 'sw-forge';
  }
  interface Item {
    id: string;
    title: string;
    sub: string;
    gap: number;
    mark: string | null;
    tag: boolean;
  }

  const m = $derived(app.model);
  const tab = $derived(app.route.query.get('tab') === 'gaps' ? 'gaps' : 'browse');
  const feats = $derived(m.features.filter((f) => app.inView(f.scope) && (!app.group || f.group === app.group)));
  const gaps = $derived.by(() => {
    const out: Gap[] = [];
    for (const f of feats) {
      for (const c of f.criteria) if ((m.byId.get(c) as Criterion).gap) out.push({ id: c, scope: f.scope, feature: f.id, group: f.group, type: 'Criterion has no task', fix: 'sw-craft' });
      if (f.stage === 'plan' || f.stage === 'build') for (const t of f.tasks) if (!(m.byId.get(t) as Task).plan) out.push({ id: t, scope: f.scope, feature: f.id, group: f.group, type: 'Task is in no plan', fix: 'sw-forge' });
    }
    return out;
  });

  let sel = $state<Record<string, string>>({});
  let q = $state<Record<string, string>>({});
  let onlyGaps = $state<Record<string, boolean>>({});
  let shown = $state<Record<string, number>>({});

  $effect(() => {
    if (app.group && sel.group !== app.group) sel = { group: app.group };
  });

  const featGap = (f: Feature) => f.gaps.criteria + f.gaps.plan;
  const levels = $derived([
    { key: 'group', head: 'Groups', items: (): Item[] | null => m.groupNames.filter((n) => m.groups.some((g) => g.name === n && app.inView(g.scope))).map((n) => { const s = summarize(m, n, app.inView); return { id: n, title: n, sub: `${s.features.length} features · ${s.groups.map((g) => g.scope).join(' ')}`, gap: s.features.reduce((k, f) => k + featGap(f), 0), mark: null, tag: false }; }) },
    { key: 'feat', head: 'Features', items: (): Item[] | null => (sel.group ? summarize(m, sel.group, app.inView).features.map((f) => ({ id: f.id, title: f.title, sub: `${STAGE_NAME[f.stage]} · ${f.criteria.length} criteria`, gap: featGap(f), mark: f.mood, tag: true })) : null) },
    { key: 'ac', head: 'Criteria', items: (): Item[] | null => (sel.feat ? (m.byId.get(sel.feat) as Feature).criteria.map((id) => { const c = m.byId.get(id) as Criterion; return { id, title: c.title, sub: c.gap ? 'No task' : c.tasks.length ? `${c.tasks.length} task${c.tasks.length > 1 ? 's' : ''}` : 'Not planned yet', gap: c.gap ? 1 : 0, mark: null, tag: true }; }) : null) },
    { key: 'task', head: 'Tasks', items: (): Item[] | null => (sel.ac ? (m.byId.get(sel.ac) as Criterion).tasks.map((id) => { const t = m.byId.get(id) as Task; const f = m.byId.get(t.feature) as Feature; const g = (f?.stage === 'plan' || f?.stage === 'build') && !t.plan ? 1 : 0; return { id, title: t.title, sub: t.plan ? `${t.plan.split('/').pop()}${t.session ? ` · ${t.session.replace('SESSION-', 'session ')}` : ''}` : 'In no plan', gap: g, mark: t.mood, tag: true }; }) : null) },
    { key: 'plan', head: 'Plans', items: (): Item[] | null => { if (!sel.task) return null; const t = m.byId.get(sel.task) as Task; const p = t.plan ? (m.byId.get(t.plan) as Plan) : null; return p ? [{ id: p.id, title: p.file, sub: `covers ${p.tasks.length} task${p.tasks.length > 1 ? 's' : ''}${p.contract ? ' · has Contract' : ''}`, gap: 0, mark: null, tag: false }] : []; } },
  ]);
  const order = ['group', 'feat', 'ac', 'task', 'plan'];

  function pick(level: string, id: string) {
    const keep: Record<string, string> = {};
    for (const k of order) {
      if (k === level) break;
      if (sel[k]) keep[k] = sel[k];
    }
    keep[level] = id;
    sel = keep;
  }

  async function copy(g: Gap) {
    const what = g.fix === 'sw-craft' ? `cover ${g.id} of ${g.feature} with a task` : `put ${g.id} of ${g.feature} into a plan`;
    const text = `${g.fix}: ${what}`;
    try {
      await navigator.clipboard.writeText(text);
      app.say(`Copied: “${text}”`);
    } catch {
      app.say(`Ask the agent: “${text}”`);
    }
  }

  const config = $derived<ListConfig<Gap>>({
    noun: 'missing links',
    search: (g) => `${g.id} ${(m.byId.get(g.feature) as Feature)?.title ?? ''}`,
    filters: [
      ...(app.scope === '*' && m.projects.length > 1 ? [projectFilter<Gap>()] : []),
      { key: 'type', label: 'Type', options: () => [['Criterion has no task', 'Criterion has no task'], ['Task is in no plan', 'Task is in no plan']], get: (g) => g.type },
      ...(app.group ? [] : [groupFilter<Gap>((g) => g.group)]),
    ],
    toggles: [],
    sorts: [{ key: 'feat', label: 'Feature', compare: (a, b) => natural(a.feature, b.feature) || natural(a.id, b.id) }],
  });
</script>

<Ctx page="Trace" />
<div class="page-h"><h1><Icon name="trace" />Trace</h1></div>
<div class="tabs" role="tablist">
  <button role="tab" type="button" aria-selected={tab === 'browse'} onclick={() => app.setQuery({ tab: null })}><Icon name="tree" />Browse</button>
  <button role="tab" type="button" aria-selected={tab === 'gaps'} onclick={() => app.setQuery({ tab: 'gaps' })}><Icon name="gap" />Missing links <span class="pill" class:bad={gaps.length > 0}>{gaps.length}</span></button>
</div>
{#key tab}
<div in:arrive={{ y: 8 }}>
{#if tab === 'gaps'}
  <ListKit id="gaps" rows={gaps} {config} keyOf={(g) => g.type + g.id}>
    {#snippet card(g: Gap)}
      <article class="c">
        <div class="c-top"><span class="pill bad"><Mk kind="gap" />{g.type}</span></div>
        <h3>{(m.byId.get(g.id) as { title: string })?.title ?? g.id}</h3>
        <div class="meta"><span><Ident id={g.id} /></span><span>in <Ident id={g.feature} /> {(m.byId.get(g.feature) as Feature)?.title ?? ''}</span></div>
        <div class="acts"><button class="btn sm" type="button" onclick={() => copy(g)}>Copy prompt for {g.fix}</button><a class="btn sm plain" href={href('features', g.feature)}>Open feature</a></div>
      </article>
    {/snippet}
  </ListKit>
{:else}
  <div class="cols">
    {#each levels as l (l.key)}
      {@const raw = l.items()}
      <div class="col">
        {#if raw === null}
          <div class="col-h"><b class="sub strong">{l.head}</b></div>
          <div class="col-empty">Pick one on the left.</div>
        {:else}
          {@const needle = (q[l.key] ?? '').toLowerCase()}
          {@const items = raw.filter((x) => (!needle || `${x.id} ${x.title}`.toLowerCase().includes(needle)) && (!onlyGaps[l.key] || x.gap > 0))}
          {@const n = shown[l.key] ?? 20}
          <div class="col-h">
            <div class="row-flex"><b class="sub strong">{l.head}</b><span class="sub num">{items.length}</span></div>
            {#if raw.length > 6}<input type="search" aria-label={`Filter ${l.head.toLowerCase()}`} placeholder={`Filter ${l.head.toLowerCase()}`} bind:value={q[l.key]} />{/if}
            <label><input type="checkbox" bind:checked={onlyGaps[l.key]} />Missing links only</label>
          </div>
          <div class="col-b">
            {#each items.slice(0, n) as x (x.id)}
              <button class="ci" animate:move in:soft type="button" aria-pressed={sel[l.key] === x.id} onclick={() => pick(l.key, x.id)}>
                {#if x.mark}<Mk kind={x.mark} />{/if}
                <span class="tx"><span class:cap={!x.tag}>{#if x.tag}<Ident id={x.id} plain /> {/if}{x.title}</span><small>{x.sub}</small></span>
                {#if x.gap}<span class="gapn">{x.gap} missing</span>{/if}
              </button>
            {:else}<div class="col-empty">Nothing here.</div>{/each}
          </div>
          {#if items.length > n}<div class="col-f"><button class="more" type="button" onclick={() => (shown[l.key] = n + 20)}>Show {Math.min(20, items.length - n)} more</button><span>of {items.length - n}</span></div>{/if}
          {#if sel[l.key] && l.key !== 'group'}<div class="col-f"><button class="more" type="button" onclick={() => (app.peek = sel[l.key])}>Details of <Ident id={sel[l.key]} plain /></button></div>{/if}
        {/if}
      </div>
    {/each}
  </div>
{/if}
</div>
{/key}
