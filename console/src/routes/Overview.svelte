<script lang="ts">
  import Icon from '../components/Icon.svelte';
  import Meter from '../components/Meter.svelte';
  import OwnerEmpty from '../components/OwnerEmpty.svelte';
  import PageHead from '../components/PageHead.svelte';
  import Pill from '../components/Pill.svelte';
  import StaleBanner from '../components/StaleBanner.svelte';
  import { app } from '../lib/data/store.svelte';
  import { plural, shortKey } from '../lib/format';
  import { groupSummaries, ROUND_WORDS, stages } from '../lib/groups';
  import { preview } from '../lib/preview.svelte';
  import { href } from '../lib/router';
  import { wordLook } from '../lib/status';

  const SHOWN = 6;
  const m = $derived(app.metrics);
  const groups = $derived(groupSummaries(app.loaded, app.scope));
  const several = $derived(app.scopes.length > 1 && app.scope === '*');
  /** One "now" per project: the group it works on, or the first one that is not finished. */
  const now = $derived(
    (app.scope === '*' ? app.scopes : app.scopes.filter((s) => s.scope === app.scope)).map((s) => {
      const mine = groups.filter((g) => g.scope === s.scope);
      return { scope: s, group: mine.find((g) => g.current) ?? mine.find((g) => g.round !== 'done') ?? mine[0] ?? null, total: mine.length };
    }),
  );
  const pipeline = $derived(stages(app.loaded, app.scope));
  const titles = $derived(new Map<string, string>([...app.features.map((f) => [f.id, f.title] as const), ...app.tasks.map((t) => [t.id, t.title.replace(/^\[[A-Za-z-]+\]\s*/, '')] as const)]));
  const owner = $derived(new Map(app.tasks.map((t) => [t.id, t.feature])));
  const attention = $derived(m.attention.slice(0, SHOWN));
  const questions = $derived(app.records.filter((r) => r.kind === 'q' && r.status === 'open').slice(0, SHOWN));
  const stageLink = (id: string) => (id === 'work' ? href('board') : id === 'records' ? href('records') : null);
  const findingsOf = (id: string) => app.findings.filter((f) => !f.waived && (f.subject === id || f.subject === shortKey(id))).length;
</script>

<PageHead title="Home" lede="Where the work stands, what is next, and the shortest way to every item.">
  {#snippet actions()}
    <button class="btn" type="button" onclick={() => (app.paletteOpen = true)}><Icon name="query" />Jump to anything<span class="kbd">⌘K</span></button>
  {/snippet}
</PageHead>
<div class="stack">
  <StaleBanner />

  {#if now.some((n) => n.group)}
    <section class="now-grid" aria-label="What is next">
      {#each now as n (n.scope.scope)}
        {#if n.group}
          <a class="now" href={href('groups', n.group.key)}>
            <span class="eyebrow">Now{#if several} · {n.scope.name}{/if} · group {n.group.order} of {n.total}</span>
            <span class="now-t">{n.group.name}</span>
            {#if n.group.goal}<span class="now-g">{n.group.goal}</span>{/if}
            <span class="now-steps" aria-label={`Round: ${ROUND_WORDS[n.group.round] ?? n.group.round}`}>
              {#each ['stories', 'tasks', 'done'] as step, i (step)}
                {@const at = ['stories', 'tasks', 'done'].indexOf(n.group.round)}
                <span class="now-step" class:past={i < at} class:here={i === at}><i>{i + 1}</i>{step === 'done' ? 'Plan and build' : step === 'stories' ? 'Stories' : 'Tasks'}</span>
              {/each}
            </span>
            <span class="now-n"><strong>Next:</strong> {n.group.next}</span>
          </a>
        {/if}
      {/each}
    </section>
  {/if}

  <section aria-label="Stages">
    <div class="stages">
      {#each pipeline as s, i (s.id)}
        {@const to = stageLink(s.id)}
        <svelte:element this={to ? 'a' : 'div'} class="stage-card" href={to}>
          <span class="eyebrow">{i + 1} · {s.title}</span>
          <span class="stage-n num">{s.count} <span class="stage-u">{s.unit}</span></span>
          <span class="sub">{s.note}</span>
        </svelte:element>
      {/each}
    </div>
  </section>

  <section>
    <div class="sec-h">
      <div><h2>Groups</h2><p class="sub">In work order. Each group finishes its stories, then its tasks, before the next one starts.</p></div>
      <a class="btn ghost" href={href('board')}>Open the work board</a>
    </div>
    {#if groups.length}
      <div class="gcards">
        {#each groups as g (g.key)}
          <a class="gcard" class:current={g.current} href={href('groups', g.key)}>
            <span class="gcard-top">
              <span class="gcard-o num">{g.order}</span>
              <span class="gcard-t">{g.name}{#if several}<span class="chip">{g.scope}</span>{/if}</span>
              <span class="round {g.round}">{ROUND_WORDS[g.round] ?? g.round}</span>
            </span>
            {#if g.goal}<span class="sub">{g.goal}</span>{/if}
            <Meter label="Stories accepted" n={g.stories.n} total={g.stories.total} tone="accent" />
            <Meter label="Tasks confirmed" n={g.tasksConfirmed.n} total={g.tasksConfirmed.total} tone="accent" />
            <Meter label="Tasks built" n={g.built.n} total={g.built.total} />
            <span class="gcard-foot">
              <span class="sub">{plural(g.features.length, 'feature')}</span>
              {#if g.open}<span class="count-pill warn">{g.open} open</span>{/if}
              {#if g.blocked}<span class="count-pill bad">{g.blocked} blocked</span>{/if}
              {#if g.current}<span class="count-pill soft">current</span>{/if}
            </span>
          </a>
        {/each}
      </div>
    {:else}
      <OwnerEmpty kind="features" what="group" />
    {/if}
  </section>

  <div class="grid">
    <section class="span-6">
      <div class="sec-h"><div><h2>{m.attention.length ? `${plural(m.attention.length, 'thing')} need${m.attention.length === 1 ? 's' : ''} you` : 'Nothing is waiting on you'}</h2><p class="sub">Blocked work, a failing check, an open question.</p></div></div>
      {#if attention.length}
        <div class="ledger" style:--cols="minmax(0,1fr)">
          {#each attention as a (a.kind + a.id)}
            {@const page = a.kind === 'feature' ? a.id : (owner.get(a.id) ?? null)}
            <a class="lrow qrow arow" href={page ? href('features', page) : href('board')}>
              <span class="linkish"><span class="name">{shortKey(a.id)}</span><span class="sub">{titles.get(a.id) ?? ''}</span></span>
              <span class="count-pill {a.reason.includes('blocked') || a.reason === 'lint failing' ? 'bad' : 'warn'}">{a.reason === 'lint failing' ? 'check failing' : a.reason}{#if a.reason === 'lint failing' && findingsOf(a.id)} · {plural(findingsOf(a.id), 'finding')}{/if}</span>
            </a>
          {/each}
          {#if m.attention.length > attention.length}
            <a class="lrow qrow arow" href={href('board', null, { order: 'attention' })}><span class="muted">{plural(m.attention.length - attention.length, 'more thing')} on the work board</span><span aria-hidden="true">→</span></a>
          {/if}
        </div>
      {:else}
        <div class="empty"><p class="muted">No story is blocked, failing a check or waiting on a question, and no task is blocked.</p></div>
      {/if}
    </section>

    <section class="span-6">
      <div class="sec-h"><div><h2>Open questions</h2><p class="sub">Each one holds back the features it names.</p></div><a class="btn ghost" href={href('records')}>All records</a></div>
      {#if questions.length}
        <div class="ledger" style:--cols="minmax(0,1fr)">
          {#each questions as q (q.id)}
            <div class="lrow qrow">
              <button class="linkish" type="button" onclick={() => preview.openKey(q.id)}><span class="name">{shortKey(q.id)}</span><span class="sub">{q.title}</span></button>
              <span class="row-flex wrap">{#each q.affects as a (a)}<a class="chip" href={href('features', a)}>{shortKey(a)}</a>{/each}<Pill look={wordLook(q.status)} /></span>
            </div>
          {/each}
        </div>
      {:else}
        <div class="empty"><p class="muted">No question is open.</p></div>
      {/if}
    </section>
  </div>

  {#if app.recent.length}
    <section>
      <div class="sec-h"><div><h2>Recently opened</h2></div></div>
      <div class="row-flex wrap gap-2">
        {#each app.recent as r (r.path)}<a class="chip big" href={`#/${r.path}`}>{r.label}</a>{/each}
      </div>
    </section>
  {/if}
</div>
