<script lang="ts">
  import { casesOf, coverageOf, proofLook, proofWords, typeWords } from '../lib/proofs';
  import Actions from '../components/Actions.svelte';
  import Crumbs from '../components/Crumbs.svelte';
  import DataTable from '../components/DataTable.svelte';
  import LiveMark from '../components/LiveMark.svelte';
  import PageHead from '../components/PageHead.svelte';
  import Pill from '../components/Pill.svelte';
  import Rung from '../components/Rung.svelte';
  import TraceMap from '../components/TraceMap.svelte';
  import { scopedGraph } from '../lib/data/selectors';
  import { focusModel } from '../lib/graph/trace';
  import { app } from '../lib/data/store.svelte';
  import { ago, daysSince, shortKey } from '../lib/format';
  import { featureLinks, ROUND_WORDS } from '../lib/groups';
  import { preview } from '../lib/preview.svelte';
  import { href } from '../lib/router';
  import { illustrationLook, lintLook, stateLook, wordLook } from '../lib/status';
  import type { Col } from '../lib/table';
  import { confirmedWords, relationWords, stationWords } from '../lib/vocabulary';

  let { id }: { id: string } = $props();
  const feature = $derived(app.features.find((f) => f.id === id) ?? app.loaded.data.features?.rows.find((f) => f.id === id));
  const criteria = $derived(app.graph.nodes.size ? app.graph.down(id, 1).filter((r) => r.rel === 'has_ac') : []);
  const tasks = $derived(app.tasks.filter((t) => t.feature === id));
  const proofCover = $derived(coverageOf(app.loaded, id));
  const proofCases = $derived(casesOf(app.loaded, id));
  const records = $derived(app.records.filter((r) => r.affects.includes(id) || feature?.openQuestions.includes(r.id) || feature?.openChanges.includes(r.id)));
  let picked = $state<string | null>(null);
  type Criterion = (typeof criteria)[number];
  type Task = (typeof tasks)[number];
  type Link = (typeof links)[number];
  const criterionCols: Col<Criterion>[] = [{ id: 'ac', label: 'Criterion', value: (c) => c.key, sortable: true }];
  const taskCols: Col<Task>[] = [
    { id: 'task', label: 'Task', value: (t) => t.id, sortable: true },
    { id: 'layer', label: 'Layer', value: (t) => t.layer, sortable: true, facet: true },
    { id: 'status', label: 'Status', value: (t) => t.status, facet: true },
    { id: 'progress', label: 'Progress', value: (t) => t.progress, facet: true },
  ];
  type ProofCase = ReturnType<typeof casesOf>[number];
  const proofCols: Col<ProofCase>[] = [
    { id: 'case', label: 'Case', value: (c) => c.id, sortable: true },
    { id: 'type', label: 'Type', value: (c) => c.type, facet: true, facetLabel: typeWords },
    { id: 'priority', label: 'Priority', value: (c) => c.priority, facet: true },
    { id: 'steps', label: 'Steps', value: (c) => c.steps, sortable: true },
  ];
  const linkCols: Col<Link>[] = [
    { id: 'link', label: 'Link', value: (l) => `${relationWords(l.rel, l.side)} ${l.other}`, sortable: true },
    { id: 'rel', label: 'Relation', value: (l) => l.rel, facet: true, hidden: true, facetLabel: (v) => relationWords(v, 'out') },
  ];
  const chain = $derived.by(() => {
    if (!app.graph.nodes.has(id)) return null;
    const g = scopedGraph(app.loaded, app.scope);
    const tracker = new Map(app.registry.filter((r) => r.trackerKey).map((r) => [r.id, r.trackerKey as string]));
    return focusModel(g.nodes, g.edges, id, { tracker });
  });
  const links = $derived(app.graph.nodes.has(id) ? app.graph.neighbors(id, 'both').filter((l) => l.rel !== 'has_ac') : []);
  const near = $derived(featureLinks(app.loaded, id));
  /** Sources and ideas the story was written from, read from the graph's own links. */
  const origins = $derived(links.filter((l) => l.side === 'out' && (l.rel === 'sourced_from' || l.rel === 'shaped_from')));
  const findings = $derived(app.findings.filter((f) => !f.waived && (f.subject === id || f.subject === shortKey(id))));
  const built = $derived(tasks.filter((t) => t.progress === 'done').length);
  /** What a dependency waits for, in words: built first, or only its contract. */
  const DEP_WORDS = { done: 'built first', contract: 'contract only' } as const;
  const DEP_HELP = {
    done: 'depends_on: every task of that feature is done first',
    contract: 'needs_contract: its plan is ready with a Contract section; both are built in parallel',
  } as const;
  /** Same project: FEAT-002; another project: API:FEAT-003. */
  const depLabel = (home: string, key: string) => (key.startsWith(`${home}:`) ? shortKey(key) : key);
  const STORY: Record<string, string> = { confirmed: 'Accepted', unconfirmed: 'Not accepted yet', stale: 'Changed since it was accepted', missing: 'Not written yet' };
  const TASKS: Record<string, string> = { confirmed: 'Confirmed', unconfirmed: 'Not confirmed yet', stale: 'Changed since they were confirmed', 'stale-story': 'Older than the story', missing: 'Not written yet' };

  $effect(() => {
    if (feature) app.visit(`features/${encodeURIComponent(id)}`, `${shortKey(id)} · ${feature.title}`);
  });
</script>

{#if feature}
  <Crumbs
    steps={[
      { label: 'Home', to: href('overview') },
      ...(near?.group ? [{ label: `Group ${near.group.order} · ${near.group.name}`, to: href('groups', near.group.key) }] : []),
      { label: shortKey(feature.id) },
    ]}
  />
  <PageHead title={feature.title} lede={feature.id}>
    {#snippet actions()}
      {#if near?.previous}<a class="btn" href={href('features', near.previous.id)} title={near.previous.title}>← {shortKey(near.previous.id)}</a>{/if}
      {#if near?.next}<a class="btn" href={href('features', near.next.id)} title={near.next.title}>{shortKey(near.next.id)} →</a>{/if}
      <button class="btn primary" type="button" onclick={() => preview.openKey(id)}>Read the story</button>
    {/snippet}
  </PageHead>
  <div class="stack">
    <div class="card pad stack-sm">
      <Rung state={feature.state} condition={feature.condition} />
      <div class="row-flex wrap">
        <Pill look={stateLook(feature.state, feature.condition)} />
        <LiveMark id={feature.id} />
        <Pill look={lintLook(feature.lint)} />
        <Pill look={illustrationLook(feature.illustration)} />
        {#if feature.station}<span class="chip">Station: {stationWords(feature.station)}</span>{/if}
        {#if feature.next}<span class="chip">Next: {feature.next}{feature.turn ? ` · ${feature.turn}` : ''}</span>{/if}
      </div>
      <dl class="facts">
        <div><dt>Updated</dt><dd>{ago(daysSince(feature.updated, app.today))}</dd></div>
        <div><dt>Tracker</dt><dd>{feature.tracker ?? 'not published'}</dd></div>
        <div><dt>Sign-off</dt><dd>{feature.signoff ?? 'not set'}</dd></div>
        <div><dt>Confirmed by</dt><dd>{confirmedWords(feature.confirmedBy)}</dd></div>
        <div><dt>Drift</dt><dd>{feature.drift ?? 'none'}</dd></div>
        <div><dt>Snapshot</dt><dd>{feature.snapshotDate ? ago(daysSince(feature.snapshotDate, app.today)) : 'none'}</dd></div>
        <div><dt>Objectives</dt><dd>{feature.bo.join(', ') || 'none'}</dd></div>
      </dl>
      <Actions key={feature.id} />
      {#if feature.blockers.length}
        <div class="banner danger"><div>{#each feature.blockers as b (b)}<p>{b}</p>{/each}</div></div>
      {/if}
    </div>

    <section aria-label="Connections">
      <div class="sec-h"><div><h2>Connected to</h2><p class="sub">Everything this feature touches. Each one is a link.</p></div></div>
      <div class="links-grid">
        <div class="link-card">
          <span class="eyebrow">Group</span>
          {#if near?.group}
            <a class="link-main" href={href('groups', near.group.key)}>{near.group.name}</a>
            <span class="sub">{ROUND_WORDS[near.group.round] ?? near.group.round}{feature.wave ? ` · wave ${feature.wave}` : ''}</span>
          {:else}<span class="muted">In no group yet</span>{/if}
        </div>
        <div class="link-card">
          <span class="eyebrow">Waits for</span>
          {#each [...(near?.dependsOn ?? []).map((f) => ({ f, kind: 'done' as const })), ...(near?.needsContract ?? []).map((f) => ({ f, kind: 'contract' as const }))] as { f, kind } (`${kind}${f.id}`)}
            {@const open = near?.waits.some((w) => w.key === f.id && w.kind === kind)}
            <a class="link-row" href={href('features', f.id)}><span class="name">{depLabel(feature.scope, f.id)}</span><span class="sub">{f.title}</span><span class="dep-tag" class:open title={DEP_HELP[kind]}>{DEP_WORDS[kind]}{open ? ' · waiting' : ' · ready'}</span></a>
          {/each}
          {#each near?.unknown ?? [] as ref (ref)}<span class="link-row"><span class="name">{ref}</span><span class="sub">No feature has this name</span></span>{/each}
          {#if !near?.dependsOn.length && !near?.needsContract.length && !near?.unknown.length}<span class="muted">Nothing. It can start first.</span>{/if}
        </div>
        <div class="link-card">
          <span class="eyebrow">Needed by</span>
          {#each [...(near?.neededBy ?? []).map((f) => ({ f, kind: 'done' as const })), ...(near?.contractFor ?? []).map((f) => ({ f, kind: 'contract' as const }))] as { f, kind } (`${kind}${f.id}`)}
            <a class="link-row" href={href('features', f.id)}><span class="name">{depLabel(feature.scope, f.id)}</span><span class="sub">{f.title}</span><span class="dep-tag" title={DEP_HELP[kind]}>{DEP_WORDS[kind]}</span></a>
          {:else}<span class="muted">No feature waits for it.</span>{/each}
        </div>
        <div class="link-card">
          <span class="eyebrow">Story · tasks · plans</span>
          <span class="link-fact"><strong>Story</strong> {STORY[feature.storyState ?? 'missing'] ?? feature.storyState}</span>
          <span class="link-fact"><strong>Tasks</strong> {TASKS[feature.tasksState ?? 'missing'] ?? feature.tasksState}{tasks.length ? ` · ${built} of ${tasks.length} built` : ''}</span>
          <span class="link-fact"><strong>Plans</strong> {feature.planCount ? `${feature.planCount}, covering ${feature.plannedTasks} of ${feature.taskCount} tasks` : 'None yet'}</span>
        </div>
        <div class="link-card">
          <span class="eyebrow">Questions and decisions</span>
          {#each records as r (r.id)}<button class="link-row" type="button" onclick={() => preview.openKey(r.id)}><span class="name">{shortKey(r.id)}</span><span class="sub">{r.title}</span><Pill look={wordLook(r.status)} /></button>{:else}<span class="muted">No record names this feature.</span>{/each}
        </div>
        <div class="link-card">
          <span class="eyebrow">Written from</span>
          {#each origins as o (o.rel + o.other)}<button class="link-row" type="button" onclick={() => preview.openKey(o.other)}><span class="name">{shortKey(o.other)}</span><span class="sub">{app.graph.node(o.other)?.title ?? ''}</span></button>{:else}<span class="muted">No source or idea is linked.</span>{/each}
          {#if feature.bo.length}<span class="sub">Objectives: {feature.bo.join(', ')}</span>{/if}
        </div>
      </div>
    </section>

    {#if findings.length}
      <section>
        <div class="sec-h"><div><h2>Checks that fail</h2><p class="sub">Fix these in the story; the quality gate reports them.</p></div></div>
        <div class="ledger" style:--cols="8rem minmax(0,1fr) 7rem">
          {#each findings as f, i (i)}
            <div class="lrow"><span class="name mono">{f.rule}</span><span class="sub">{f.location ?? f.subject ?? ''}</span><span class="muted">{f.severity ?? ''}</span></div>
          {/each}
        </div>
      </section>
    {/if}

    {#if chain && chain.nodes.length > 1}
      <section>
        <div class="sec-h"><h2>Where this feature sits</h2><span class="sub">Goal, group, criteria and tasks it connects to. Missing links are shown too.</span></div>
        <TraceMap model={chain} selected={picked} onselect={(k) => (picked = k)} onview={(k) => { picked = k; preview.openKey(k); }} />
      </section>
    {/if}

    <div class="stack">
      <section>
        <div class="sec-h"><h2>Acceptance criteria</h2><span class="sub">{feature.acCount}</span></div>
        {#if criteria.length}
          <DataTable id="acs" rows={criteria} cols={criterionCols} rowKey={(c) => c.key} title={(c) => shortKey(c.key)} sub={(c) => app.graph.node(c.key)?.title} template="minmax(0,1fr)" keep onrow={(c) => preview.openKey(c.key)} />
        {:else}<div class="empty"><p class="muted">No criteria in the graph.</p></div>{/if}
      </section>
      <section>
        <div class="sec-h"><h2>Tasks</h2><span class="sub">{tasks.length}</span></div>
        {#if tasks.length}
          <DataTable id="ftasks" rows={tasks} cols={taskCols} rowKey={(t) => t.id} title={(t) => shortKey(t.id)} sub={(t) => t.title} template="minmax(0,1fr) 6rem 7rem 7rem" keep onrow={(t) => preview.openKey(t.id)}>
            {#snippet cells(t)}<span>{#if t.layer}<span class="chip">{t.layer}</span>{/if}</span><Pill look={wordLook(t.status)} /><Pill look={wordLook(t.progress)} />{/snippet}
          </DataTable>
        {:else}<div class="empty"><p class="muted">No tasks yet. sw-craft writes tasks; sw-forge plans them.</p></div>{/if}
      </section>
      <section aria-label="Manual tests">
        <div class="sec-h"><div><h2>Manual tests</h2><p class="sub">{proofCover ? `${proofWords(proofCover)} · ${proofCover.path}` : 'Optional cases a tester runs by hand.'}</p></div>{#if proofCover}<Pill look={proofLook(proofCover)} />{/if}</div>
        {#if proofCover}
          {#if proofCover.stale}<p class="lane-note">The story changed after these cases were written; run /sw-proof {shortKey(id)} again.</p>{/if}
          {#if proofCover.uncovered.length}<p class="lane-note">No case yet for {proofCover.uncovered.map((k) => shortKey(k)).join(', ')}.</p>{/if}
          <DataTable id="fproofs" rows={proofCases} cols={proofCols} rowKey={(c) => c.id} title={(c) => shortKey(c.id)} sub={(c) => c.title} template="minmax(0,1fr) 9rem 6rem 5rem" keep>
            {#snippet cells(c)}<span><span class="chip">{typeWords(c.type)}</span></span><span class="muted">{c.priority}</span><span class="num">{c.steps} {c.steps === 1 ? 'step' : 'steps'}</span>{/snippet}
          </DataTable>
        {:else}<div class="empty"><p class="muted">No manual test cases. They are optional: <code>/sw-proof {shortKey(id)}</code> writes them from the accepted story.</p></div>{/if}
      </section>
    </div>

    {#if links.length}
      <section>
        <div class="sec-h"><div><h2>Every link</h2><p class="sub">The full list the specification graph holds for this feature.</p></div></div>
        <DataTable id="flinks" rows={links} cols={linkCols} rowKey={(l) => `${l.side}|${l.rel}|${l.other}`} title={(l) => `${relationWords(l.rel, l.side)} ${app.graph.node(l.other)?.title ?? l.other}`} sub={(l) => l.other} template="minmax(0,1fr)" keep onrow={(l) => preview.openKey(l.other)} />
      </section>
    {/if}
  </div>
{:else}
  <PageHead title="Feature not found" lede={id} />
  <div class="empty"><h3>No feature is called {id}</h3><a class="btn" href={href('features')}>All features</a></div>
{/if}
