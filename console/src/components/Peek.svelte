<script lang="ts">
  // The details drawer: any item, its links, and what the person can do to it.
  import { act } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import { historyOf, MOOD_WORD, STAGE_NAME, type Criterion, type Feature, type Plan, type Rec, type Task } from '../lib/model';
  import { preview } from '../lib/preview.svelte';
  import { forKey, forPlan } from '../lib/preview-target';
  import { href } from '../lib/router';
  import { arrive } from '../lib/motion';
  import { watchOutside } from '../lib/outside';
  import { sheet } from '../lib/sheet.svelte';
  import { label } from '../lib/status';
  import { kindWords } from '../lib/vocabulary';
  import History from './History.svelte';
  import Icon from './Icon.svelte';
  import Ident from './Ident.svelte';
  import Mk from './Mk.svelte';
  import PTag from './PTag.svelte';
  import State from './State.svelte';

  const id = $derived(app.peek);
  const m = $derived(app.model);
  const kind = $derived(id ? m.kindOf.get(id) : undefined);
  const item = $derived(id ? m.byId.get(id) : undefined);
  const feat = $derived(kind === 'feat' ? (item as Feature) : null);
  const ac = $derived(kind === 'ac' ? (item as Criterion) : null);
  const task = $derived(kind === 'task' ? (item as Task) : null);
  const plan = $derived(kind === 'plan' ? (item as Plan) : null);
  const rec = $derived(kind === 'rec' ? (item as Rec) : null);
  const kindWord = $derived(feat ? 'Feature' : ac ? 'Acceptance criterion' : task ? 'Task' : plan ? 'Plan' : rec ? kindWords(rec.kind) : '');
  const kindIcon = $derived(feat ? 'features' : ac ? 'check' : task ? 'tasks' : plan ? 'board' : rec ? (rec.kind === 'q' ? 'help' : rec.kind === 'dec' ? 'link' : rec.kind === 'idea' ? 'flag' : 'records') : 'file');
  const changes = $derived(id ? historyOf(m, id) : []);
  /** What Read opens: the item's own file, or for a plan the plan file the graph names. */
  const target = $derived(!id || app.loaded.status !== 'ready' ? null : plan ? forPlan(app.loaded, plan.scope, plan.file) : forKey(app.loaded, id));
  const readable = $derived(!!target);
  let panel: HTMLElement | undefined = $state();

  $effect(() => {
    if (id) panel?.querySelector<HTMLElement>('[data-close]')?.focus();
  });

  // A click outside closes the drawer; a drag or a click that opens another item does not.
  $effect(() => watchOutside({ current: () => (app.peek && app.model.byId.has(app.peek) ? app.peek : null), close: () => (app.peek = null) }));

  function read() {
    if (!target) return;
    preview.open(target);
    app.peek = null;
  }
</script>

<div class="scrim" class:on={!!id && !!item} aria-hidden="true"></div>
<aside class="peek" class:on={!!id && !!item} aria-label="Details" data-popup bind:this={panel}>
  {#if id && item}
    <div class="peek-h">
      <PTag scope={item.scope} /><span class="sub strong kind"><Icon name={kindIcon} size="sm" />{kindWord}</span><span class="spacer"></span>
      {#if feat}<a class="btn sm" href={href('features', feat.id)} onclick={() => (app.peek = null)}><Icon name="arrow" size="sm" />Open page</a>{/if}
      {#if readable}<button class="btn sm plain" type="button" onclick={read}><Icon name="file" />Read</button>{/if}
      <button class="btn icon plain" type="button" data-close aria-label="Close" onclick={() => (app.peek = null)}><Icon name="close" /></button>
    </div>
    {#key id}
    <div class="peek-b" in:arrive={{ y: 6, duration: 180 }}>
      <div><Ident id={id} plain /><h2>{'title' in item ? item.title : (item as Plan).file}</h2></div>
      {#if feat}
        <div><State mood={feat.mood} /></div>
        <div>
          <div class="kv"><span>Group</span><span class="cap-first">{feat.group} · wave {feat.wave}</span></div>
          <div class="kv"><span>Station</span><span>{STAGE_NAME[feat.stage]}</span></div>
          <div class="kv"><span>Criteria</span><span>{feat.criteria.length}</span></div>
          <div class="kv"><span>Tasks</span><span>{feat.tasks.filter((t) => (m.byId.get(t) as Task).mood === 'done').length}/{feat.tasks.length} done</span></div>
          <div class="kv"><span>Waits for</span><span class="vals">{#each feat.waits as w (w.id + w.kind)}<span><Ident id={w.id} /> <span class="sub">{w.kind}{w.met ? ' ✓' : ''}</span></span>{:else}—{/each}</span></div>
          <div class="kv"><span>Questions</span><span class="vals">{#each feat.openQuestions as q (q)}<Ident id={q} />{:else}—{/each}</span></div>
          {#if feat.row.tracker}<div class="kv"><span>Tracker</span><span class="mono">{feat.row.tracker}</span></div>{/if}
        </div>
      {:else if ac}
        <div>
          <div class="kv"><span>Feature</span><span><Ident id={ac.feature} /></span></div>
          <div class="kv"><span>Tasks</span><span class="vals">{#each ac.tasks as t (t)}<Ident id={t} />{:else}{#if ac.gap}<span class="pill bad"><Mk kind="gap" />No task covers it</span>{:else}Not planned yet{/if}{/each}</span></div>
        </div>
      {:else if task}
        <div><span class="pill"><Mk kind={task.mood} />{MOOD_WORD[task.mood]}</span></div>
        <div>
          <div class="kv"><span>Feature</span><span><Ident id={task.feature} /></span></div>
          <div class="kv"><span>Criteria</span><span class="vals">{#each task.criteria as c (c)}<Ident id={c} />{:else}<span class="t-warn">Not tied to a criterion</span>{/each}</span></div>
          <div class="kv"><span>Plan</span><span>{#if task.plan}<Ident id={task.plan} />{#if task.session} · {task.session.replace('SESSION-', 'session ')}{/if}{:else}<span class="pill bad">In no plan</span>{/if}</span></div>
          {#if task.layer}<div class="kv"><span>Layer</span><span>{task.layer}</span></div>{/if}
          {#if task.why}<div class="kv"><span>Blocked by</span><span>{task.why}</span></div>{/if}
          {#if task.statusBy}<div class="kv"><span>Status by</span><span>{task.statusBy}</span></div>{/if}
        </div>
      {:else if plan}
        <div>
          <div class="kv"><span>Feature</span><span><Ident id={plan.feature} /></span></div>
          <div class="kv"><span>Covers</span><span class="vals">{#each plan.tasks as t (t)}<Ident id={t} />{/each}</span></div>
          <div class="kv"><span>Status</span><span>{label(plan.status)}</span></div>
          {#if plan.contract}<div class="kv"><span>Contract</span><span>✓ Has a Contract section</span></div>{/if}
        </div>
      {:else if rec}
        <div>
          <div class="kv"><span>Status</span><span>{label(rec.status)}{rec.blocking && rec.open ? ' · blocking' : ''}</span></div>
          {#if rec.stage}<div class="kv"><span>Stage</span><span>{rec.stage === 'dev' ? 'Dev (sw-forge settles it)' : 'Spec (a business question)'}</span></div>{/if}
          <div class="kv"><span>{rec.kind === 'dec' ? 'Reaches' : rec.kind === 'idea' ? 'Features' : 'Affects'}</span><span class="vals">{#each rec.affects as a (a)}<Ident id={a} />{:else}—{/each}</span></div>
          {#if rec.pendingIn.length}<div class="kv"><span>Not taken in</span><span class="vals">{#each rec.pendingIn as a (a)}<Ident id={a} />{/each}</span></div>{/if}
          {#if rec.kind === 'idea'}<div class="kv"><span>Slices</span><span>{rec.slices ?? 0} proposed</span></div>{/if}
          {#if rec.path}<div class="kv"><span>File</span><span class="mono">{rec.path}</span></div>{/if}
        </div>
      {/if}
      <History rows={changes} kinds={kind === 'feat'} filter={kind === 'feat'} limit={6} />
      {#if act.edit}
        <div class="row-flex wrap">
          {#if rec && rec.kind === 'q' && rec.open}<button class="btn primary" type="button" onclick={() => sheet.open(rec.id, 'q-answer')}><Icon name="edit" size="sm" />Answer</button>{/if}
          {#if rec && rec.kind === 'dec' && rec.pendingIn.length}<button class="btn" type="button" onclick={() => sheet.open(rec.id, 'dec-apply')}><Icon name="check" size="sm" />Mark as taken in</button>{/if}
          {#if rec && rec.kind === 'idea' && rec.ready && rec.agreement !== 'fresh'}<button class="btn primary" type="button" onclick={() => sheet.open(rec.id, 'purpose-agree')}><Icon name="check" size="sm" />Read and agree</button>{/if}
          {#if task && task.progress !== 'done'}<button class="btn" type="button" onclick={() => sheet.open(task.id, 'task-status')}><Icon name="play" size="sm" />Set status</button>{/if}
        </div>
      {/if}
    </div>
    {/key}
  {/if}
</aside>
