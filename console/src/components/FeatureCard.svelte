<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { CR_STAGE_WORD, STAGE_NAME, type Feature, type Task } from '../lib/model';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';
  import Ident from './Ident.svelte';
  import LiveMark from './LiveMark.svelte';
  import Mk from './Mk.svelte';
  import State from './State.svelte';
  import TaskBar from './TaskBar.svelte';
  import Track from './Track.svelte';
  import WaitChip from './WaitChip.svelte';

  let { feature: f }: { feature: Feature } = $props();
  const tasks = $derived(f.tasks.map((id) => app.model.byId.get(id) as Task));
  const done = $derived(tasks.filter((t) => t.mood === 'done').length);
  const crossWaits = $derived(f.waits.filter((w) => w.cross && !w.met));
  const gaps = $derived(f.gaps.criteria + f.gaps.plan);
  const requests = $derived(app.model.changes.get(f.id) ?? []);
</script>

<a class="c click" class:blocked={f.mood === 'block'} class:need={f.mood === 'wait'} href={href('features', f.id)}>
  <span class="c-top"><Ident id={f.id} plain /><LiveMark id={f.id} /><span class="spacer"></span><State mood={f.mood} /></span>
  <h3>{f.title}</h3>
  <span class="tlabel"><span><Icon name="folder" size="sm" />{f.group} · wave {f.wave}</span><b>{STAGE_NAME[f.stage]}</b></span>
  <Track stage={f.stage} />
  {#if tasks.length}
    <span class="meta"><span><Icon name="check" size="sm" />{f.criteria.length} criteria</span><span><Icon name="tasks" size="sm" />{done}/{tasks.length} tasks done</span></span>
    <TaskBar {tasks} />
  {:else if f.criteria.length}
    <span class="meta"><span><Icon name="check" size="sm" />{f.criteria.length} criteria</span><span><Icon name="tasks" size="sm" />no tasks yet</span></span>
  {/if}
  {#if requests.length}
    <span class="kind">Change requests · {requests.length}</span>
    {#each requests as request (request.id)}
      <span class="row-flex wrap"><span class="idt">{request.id.split(':').pop()}</span><span>{request.title}</span><span class="pill">{CR_STAGE_WORD[request.stage]}</span></span>
    {/each}
    <span class="sub">Tracked within this feature; group rounds continue.</span>
  {/if}
  {#if crossWaits.length || gaps || f.openQuestions.length}
    <span class="row-flex wrap">
      {#each crossWaits as w (w.id + w.kind)}<WaitChip wait={w} />{/each}
      {#if gaps}<span class="pill bad"><Mk kind="gap" />{gaps} missing link{gaps > 1 ? 's' : ''}</span>{/if}
      {#if f.openQuestions.length}<span class="pill warn">{f.openQuestions.length} open question{f.openQuestions.length > 1 ? 's' : ''}</span>{/if}
    </span>
  {/if}
</a>
