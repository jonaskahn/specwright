<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { ROUND_WORD, type GroupSummary, type Task } from '../lib/model';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';
  import PTag from './PTag.svelte';

  let { s }: { s: GroupSummary } = $props();
  const share = (g: GroupSummary['groups'][number]) => {
    const ts = g.features.flatMap((id) => (app.model.byId.get(id) as { tasks: string[] }).tasks.map((t) => app.model.byId.get(t) as Task));
    return ts.length ? (ts.filter((t) => t.mood === 'done').length / ts.length) * 100 : 0;
  };
</script>

<a class="c click gcard" class:need={s.current} href={href('work', s.name)}>
  <span class="c-top"><Icon name="folder" /><h3>{s.name}</h3><span class="spacer"></span>{#if s.current}<span class="pill accent">Now</span>{/if}</span>
  {#if s.goal}<span class="sub">{s.goal}</span>{/if}
  <span class="prows">
    {#each s.groups as g (g.key)}
      <span class="prow">
        <PTag scope={g.scope} /><span class="ord">#{g.order}</span>
        <span><span class="round">{ROUND_WORD[g.round]}</span>{#if g.current}<span class="cur">NOW</span>{/if}<span class="bar mt4"><i class="d" style:width={`${share(g)}%`}></i></span></span>
        <span class="sub num">{g.features.length} feat</span>
      </span>
    {/each}
  </span>
  <span class="meta">
    <span><Icon name="features" size="sm" />{s.features.length} features</span>
    <span><Icon name="tasks" size="sm" />{s.tasks.filter((t) => t.mood === 'done').length}/{s.tasks.length} tasks done</span>
    {#if s.blocked}<span class="t-bad">{s.blocked} blocked</span>{/if}
    {#if s.crossWaits}<span class="t-warn">{s.crossWaits} cross-project waits</span>{/if}
    {#if s.needYou}<span class="t-accent">{s.needYou} need you</span>{/if}
  </span>
</a>
