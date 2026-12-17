<script lang="ts">
  import Agent from '../components/Agent.svelte';
  import History from '../components/History.svelte';
  import Icon from '../components/Icon.svelte';
  import Ident from '../components/Ident.svelte';
  import LiveMark from '../components/LiveMark.svelte';
  import MindMap from '../components/MindMap.svelte';
  import Mk from '../components/Mk.svelte';
  import NextStep from '../components/NextStep.svelte';
  import PTag from '../components/PTag.svelte';
  import State from '../components/State.svelte';
  import { act } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import { age, agentActive, CR_STAGE_WORD, historyOf, MOOD_WORD, STAGE_INDEX, STAGES, whoWorked, type Criterion, type Feature, type Task } from '../lib/model';
  import { featureMap } from '../lib/mindmap';
  import { arrive, move } from '../lib/motion';
  import { preview } from '../lib/preview.svelte';
  import { href } from '../lib/router';
  import { sheet } from '../lib/sheet.svelte';

  let { id }: { id: string } = $props();
  const m = $derived(app.model);
  const f = $derived(m.byId.get(id) as Feature | undefined);
  const project = $derived(f ? m.projects.find((p) => p.scope === f.scope) : undefined);
  const at = $derived(f ? STAGE_INDEX[f.stage] : 0);
  const tasks = $derived(f ? f.tasks.map((t) => m.byId.get(t) as Task) : []);
  const records = $derived(f ? m.records.filter((r) => r.affects.includes(f.id)) : []);
  const siblings = $derived(f ? m.features.filter((x) => x.group === f.group && x.scope !== f.scope && x.title === f.title) : []);
  const pendingDecs = $derived(f ? m.records.filter((r) => r.kind === 'dec' && r.pendingIn.includes(f.id)) : []);
  const questions = $derived(f ? f.openQuestions.map((q) => m.records.find((r) => r.id === q)).filter((r) => !!r) : []);
  const coverage = $derived(f ? (app.loaded.data.proofs?.coverage ?? []).find((c) => c.feature === f.id) : undefined);
  const worked = $derived(f ? whoWorked(m, f.id) : []);
  const changes = $derived(f ? historyOf(m, f.id) : []);
  const requests = $derived(f ? (m.changes.get(f.id) ?? []) : []);
  // Agents whose current item is this feature or one of its parts (they report it themselves).
  const onIt = $derived(f ? m.agents.filter((a) => a.item && (a.item === f.id || f.tasks.includes(a.item) || f.criteria.includes(a.item))) : []);
  const view = $derived(app.prefs.featureView);
  const tree = $derived(f && view === 'map' ? featureMap(m, app.loaded, f.id) : null);
  const fallback = $derived(f?.stage === 'build' ? 'Agents are building. Nothing to do.' : f?.stage === 'done' ? 'Built. Request a change within this feature; its original build stays intact.' : 'The agent works on this. Nothing to do.');

  $effect(() => {
    if (f) app.visit(`features/${encodeURIComponent(f.id)}`, `${f.id.split(':').pop()} ${f.title}`);
  });

  async function copy(text: string) {
    try {
      await navigator.clipboard.writeText(text);
      app.say(`Copied: “${text}”`);
    } catch {
      app.say(`Ask the agent: “${text}”`);
    }
  }
</script>

{#if !f}
  <div class="empty"><h3>No feature {id}</h3><p>It may be retired, or in a project that is not loaded.</p><a class="btn" href={href('features')}>All features</a></div>
{:else}
  <div class="ctx">
    <nav class="crumbs" aria-label="You are here">
      {#if m.projects.length > 1}<button type="button" onclick={() => { app.setScope('*'); location.hash = href('features'); }}>Program</button><span aria-hidden="true">›</span>{/if}
      <button type="button" onclick={() => { app.setScope(f.scope); location.hash = href('features'); }}>{f.scope} · {project?.name}</button><span aria-hidden="true">›</span>
      <a class="here link" href={href('work', f.group)}>{f.group}</a><span aria-hidden="true">›</span>
      <Ident id={f.id} plain />
    </nav>
  </div>
  <div class="page-h">
    <div>
      <div class="row-flex"><PTag scope={f.scope} /><span class="idt">{f.id}</span><span class="sub">· wave {f.wave}</span>{#if f.row.milestone}<span class="pill">Milestone {f.row.milestone}</span>{/if}{#each f.row.tags as t (t)}<span class="pill">{t}</span>{/each}{#if f.row.tracker}<span class="pill">Tracker {f.row.tracker}</span>{/if}</div>
      <h1>{f.title}</h1>
    </div>
    <div class="row-flex wrap"><LiveMark id={f.id} /><State mood={f.mood} /><button class="btn sm" type="button" onclick={() => preview.openKey(f.id)}><Icon name="file" />Read the feature</button></div>
  </div>
  <div class="stations" role="list" aria-label="Stations">
    {#each STAGES as [key, label], i (key)}
      {@const past = i < at || f.stage === 'done'}
      <div class="sta" class:past class:here={i === at && f.stage !== 'done'} role="listitem"><b>{past ? '✓ ' : ''}{label}</b>{i === at && f.stage !== 'done' ? `Now${f.updated ? ' · ' + age(f.updated, app.today) : ''}` : past ? 'Passed' : ''}</div>
    {/each}
  </div>
  {#if f.row.blockers.length}
    <div class="banner warn mb-sm"><Icon name="warn" /><div>{#each f.row.blockers as b (b)}<p>{b}</p>{/each}</div></div>
  {/if}
  <div class="seg fview" role="group" aria-label="Show the feature as">
    <button type="button" aria-pressed={view === 'map'} onclick={() => app.setPref('featureView', 'map')}><Icon name="graph" size="sm" />Map</button>
    <button type="button" aria-pressed={view === 'details'} onclick={() => app.setPref('featureView', 'details')}><Icon name="list" size="sm" />Details</button>
  </div>
  {#if view === 'map'}
    {#if tree}<MindMap root={tree} label={`Mind map of ${f.title}`} tall />{/if}
  {:else}
    <div class="fgrid">
      <div class="stack">
        <div class="card pad-md">
          <div class="row-flex mb-sm"><b class="kind"><Icon name="link" />Criteria, tasks and plans</b><span class="spacer"></span>{#if f.gaps.criteria + f.gaps.plan}<span class="pill bad"><Mk kind="gap" />{f.gaps.criteria + f.gaps.plan} missing</span>{:else if f.criteria.length}<span class="pill ok"><Mk kind="done" />Fully linked</span>{/if}</div>
          {#each f.criteria as cid (cid)}
            {@const c = m.byId.get(cid) as Criterion}
            <div class="acrow">
              <div><Icon name="check" size="sm" /> <Ident id={cid} /> <b>{c.title}</b></div>
              <div class="tl">
                {#if c.gap}
                  <span class="pill bad"><Mk kind="gap" />No task covers this</span>
                  <button class="btn sm" type="button" onclick={() => copy(`sw-craft: cover ${cid} of ${f.id} with a task`)}><Icon name="copy" size="sm" />Copy prompt for sw-craft</button>
                {:else}
                  {#each c.tasks as tid (tid)}
                    {@const t = m.byId.get(tid) as Task}
                    <span class="tchip"><Mk kind={t.mood} /><Ident id={tid} /> {t.title} <span class="sub">→</span> {#if t.plan}<Ident id={t.plan} />{:else if f.stage === 'plan' || f.stage === 'build'}<span class="pill bad">in no plan</span>{:else}—{/if}</span>
                  {:else}
                    <span class="sub">Not planned yet</span>
                  {/each}
                {/if}
              </div>
            </div>
          {:else}
            <p class="sub">No criteria yet: this feature is at {STAGES[at][1]}.</p>
          {/each}
        </div>
        {#if tasks.length}
          <div class="sec-h"><h2><Icon name="tasks" />Tasks</h2><span class="sub">{tasks.filter((t) => t.mood === 'done').length}/{tasks.length} done</span><span class="spacer"></span><a class="more" href={href('work', f.group)}>Open in work ›</a></div>
          <div class="tree-box">
          <ol class="tree" aria-label="Tasks in order">
            {#each tasks as t, i (t.id)}
              {@const side = i % 2 === 0 ? 'l' : 'r'}
              <li class="tn-item {side}" animate:move in:arrive={{ x: side === 'l' ? -18 : 18, y: 0 }}>
                <span class="tn-node {t.mood}" aria-hidden="true"><Mk kind={t.mood} /></span>
                <article class="c tn-card" class:blocked={t.mood === 'block'} class:need={t.mood === 'wait'}>
                  <div class="c-top"><Ident id={t.id} /><span class="spacer"></span><span class="pill"><Mk kind={t.mood} />{MOOD_WORD[t.mood]}</span></div>
                  <b>{t.title}</b>
                  <div class="meta"><span><Icon name="layers" size="sm" />{t.layer ?? 'no layer'}</span><span><Icon name="board" size="sm" />{t.plan ? t.plan.split('/').pop() : 'in no plan'}</span>{#if t.session}<span><Icon name="play" size="sm" />{t.session.replace('SESSION-', 'session ')}</span>{/if}</div>
                  {#if t.why}<div class="sub"><Icon name="block" size="sm" /> {t.why}</div>{/if}
                  {#if t.statusBy}<div class="sub"><Icon name="user" size="sm" /> Status set by {t.statusBy.split(',')[0]}</div>{/if}
                  {#if act.edit && t.progress !== 'done'}<div class="acts"><button class="btn sm" type="button" onclick={() => sheet.open(t.id, 'task-status')}><Icon name="play" size="sm" />Set status</button></div>{/if}
                </article>
              </li>
            {/each}
          </ol>
          </div>
        {/if}
        {#if requests.length}
          <section class="card pad-md" aria-label="Change requests">
            <h2>Change requests</h2>
            <p class="sub">Each request has its own acceptance, tasks and plan. It never reopens this group’s round.</p>
            {#each requests as request (request.id)}
              <div class="lnk">
                <div><Ident id={request.id} /> <span class="pill">{CR_STAGE_WORD[request.stage]}</span>{#if request.taskCount}<span class="sub"> · {request.doneTasks}/{request.taskCount} tasks done</span>{/if}</div>
                <span>{request.title}</span>
                {#if request.next}<span class="sub">Next: {request.next}</span>{/if}
                {#each request.blockers as b (b)}<span class="sub"><Icon name="warn" size="sm" /> {b}</span>{/each}
              </div>
            {/each}
          </section>
        {/if}
        <div class="card pad-md">
          <History rows={changes} kinds filter title="History of this feature" limit={10} />
          {#if f.row.acceptedBy || f.row.tasksConfirmedBy}
            <p class="sub mt4">{#if f.row.acceptedBy}Feature accepted by {f.row.acceptedBy}.{/if} {#if f.row.tasksConfirmedBy}Tasks confirmed by {f.row.tasksConfirmedBy}.{/if}</p>
          {/if}
        </div>
        {#if coverage}
          <div class="card pad-md">
            <b class="kind"><Icon name="flask" />Manual tests</b>
            <p class="sub">{coverage.cases} cases · {coverage.criteriaCovered}/{coverage.criteriaTotal} criteria covered{coverage.stale ? ' · out of date: the feature changed after they were written' : ''}{coverage.uncovered.length ? ` · no case for ${coverage.uncovered.map((u) => u.split(':').pop()).join(', ')}` : ''}</p>
          </div>
        {/if}
      </div>
      <div class="aside">
        <NextStep id={f.id} {fallback} />
        <div class="card">
          <h3><Icon name="people" />Who worked on it</h3>
          {#each onIt as a (a.who)}
            {@const live = agentActive(a.last, Date.now())}
            <p class="sub mb-sm"><Agent who={a.who} /> {live ? 'is working on it now' : 'went quiet on it'}{a.doing ? ` · ${a.doing}` : ''}</p>
          {/each}
          {#if worked.length}
            <div class="layers">
              {#each worked as l (l.step)}
                <span class="lk">{l.label}</span>
                <span class="by">{#each l.people as p, j (p.who)}{#if j}<span class="what" aria-hidden="true">·</span>{/if}<Agent who={p.who} />{#if p.what}<span class="what">{p.what}</span>{/if}{/each}</span>
              {/each}
            </div>
          {:else if !onIt.length}
            <p class="sub">Not recorded yet. Agents and your console actions are named here as they work.</p>
          {/if}
        </div>
        <div class="card">
          <h3><Icon name="clock" />Waits for</h3>
          {#each questions as q (q.id)}<div class="lnk"><div><Ident id={q.id} /> {#if q.blocking}<span class="pill bad">Blocking</span>{/if}</div><span class="sub">{q.title}</span></div>{/each}
          {#each f.waits as w (w.id + w.kind)}
            <div class="lnk">
              <div><Ident id={w.id} /> <span class="sub">· {w.kind}</span></div>
              <span class="sub">{(m.byId.get(w.id) as Feature | undefined)?.title ?? ''}</span>
              {#if w.met}<span class="wait met">✓ {w.kind === 'contract only' ? 'Contract is ready' : 'Built'}</span>{:else}<span class="wait"><Mk kind="wait" />{w.kind === 'contract only' ? 'Contract not ready yet: plans wait' : 'Not built yet: plans wait'}</span>{/if}
            </div>
          {/each}
          {#each pendingDecs as r (r.id)}<div class="lnk"><div><Ident id={r.id} /> <span class="pill warn">Not taken in yet</span></div><span class="sub">{r.title}</span></div>{/each}
          {#if !questions.length && !f.waits.length && !pendingDecs.length}<p class="sub">Nothing.</p>{/if}
        </div>
        <div class="card">
          <h3><Icon name="arrow" />Needed by</h3>
          {#each f.neededBy as n (n.id + n.kind)}<div class="lnk"><div><Ident id={n.id} /> <span class="sub">· {n.kind}</span></div><span class="sub">{(m.byId.get(n.id) as Feature | undefined)?.title ?? ''}</span></div>{:else}<p class="sub">Nothing depends on this.</p>{/each}
          {#if f.neededBy.some((n) => n.kind === 'contract only')}<p class="src mt4">{f.row.hasContract ? '✓ This plan has the Contract section they use.' : 'They wait for this plan’s Contract section.'}</p>{/if}
        </div>
        {#if siblings.length}
          <div class="card"><h3><Icon name="split" />Same slice in other projects</h3>{#each siblings as x (x.id)}<div class="lnk"><div><Ident id={x.id} open={() => (location.hash = href('features', x.id))} /> <State mood={x.mood} /></div><span class="sub">{STAGES[STAGE_INDEX[x.stage]][1]}</span></div>{/each}</div>
        {/if}
        <div class="card"><h3><Icon name="records" />Records</h3>{#each records as r (r.id)}<div class="lnk"><div><Ident id={r.id} /></div><span class="sub">{r.title}</span></div>{:else}<p class="sub">None.</p>{/each}</div>
      </div>
    </div>
  {/if}
{/if}
