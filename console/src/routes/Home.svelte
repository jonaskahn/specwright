<script lang="ts">
  import Ctx from '../components/Ctx.svelte';
  import DecisionCard from '../components/DecisionCard.svelte';
  import Ident from '../components/Ident.svelte';
  import Mk from '../components/Mk.svelte';
  import PTag from '../components/PTag.svelte';
  import StaleBanner from '../components/StaleBanner.svelte';
  import { act } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import { age, DECISION_WORD, type Task } from '../lib/model';
  import { href } from '../lib/router';
  import { sheet } from '../lib/sheet.svelte';

  const m = $derived(app.model);
  const decisions = $derived(m.decisions.filter((d) => app.inView(d.scope)));
  const top = $derived(decisions[0] ?? null);
  const feats = $derived(m.features.filter((f) => app.inView(f.scope)));
  const blocked = $derived(feats.filter((f) => f.mood === 'block').length);
  const crossWaits = $derived(feats.reduce((n, f) => n + f.waits.filter((w) => w.cross && !w.met).length, 0));
  const gaps = $derived(feats.reduce((n, f) => n + f.gaps.criteria + f.gaps.plan, 0));
  const projects = $derived(m.projects.filter((p) => app.inView(p.scope)));
  const activity = $derived(m.activity.filter((a) => app.inView(a.scope)).slice(0, 8));
  const title = $derived(app.scope === '*' ? (m.projects.length > 1 ? 'Program' : (m.projects[0]?.name ?? 'Home')) : (m.projects.find((p) => p.scope === app.scope)?.name ?? app.scope));

  function preset(filters: Record<string, string>, toggles: Record<string, boolean>) {
    const s = app.list('features');
    Object.assign(s, { q: '', filters, toggles, page: 1 });
    location.hash = href('features');
  }

  function when(at: string): string {
    const d = new Date(at);
    if (Number.isNaN(d.getTime())) return '';
    return d.toDateString() === app.today.toDateString() ? d.toTimeString().slice(0, 5) : at.slice(5, 10);
  }

  const moodOf = (verb: string, outcome: string) => (outcome === 'error' ? 'block' : outcome === 'pending' ? 'wait' : /asked|opened/.test(verb) ? 'wait' : /status|started/.test(verb) ? 'prog' : 'done');
</script>

<Ctx page="Home" withGroup={false} />
<div class="page-h"><h1>{title}</h1></div>
<StaleBanner />
<div class="home-top">
  {#if top}
    <div class="now">
      <div class="sub strong">Needs your decision first · {DECISION_WORD[top.kind]}</div>
      <h2>{top.title}</h2>
      <div class="row-flex wrap sub">
        <Ident id={top.id} />
        {#if top.blocking}<span class="pill bad"><Mk kind="block" />Blocking</span>{/if}
        <span>holds back {top.frees} feature{top.frees > 1 ? 's' : ''}{top.since ? ` · waiting since ${age(top.since, app.today)}` : ''}</span>
      </div>
      {#if top.first}<div class="sub"><Mk kind="block" /> First: {#if top.first.id}<Ident id={top.first.id} /><span aria-hidden="true">&nbsp;—&nbsp;</span>{/if}{top.first.text}</div>{/if}
      <div class="nowrow">
        {#if top.action && act.edit}<button class="btn primary" type="button" onclick={() => sheet.open(top.id, top.action!)}>{top.verb}</button>{:else if top.ask}<button class="btn primary" type="button" onclick={() => app.ask(top.ask!)}>Copy request for the agent</button>{/if}
        <button class="btn" type="button" onclick={() => (app.peek = top.id)}>Details</button>
        <span class="spacer"></span>
        <a class="more" href={href('decisions')}>All {decisions.length} decisions ›</a>
      </div>
    </div>
  {:else}
    <div class="now">
      <div class="sub strong">Nothing waits on you</div>
      <h2>Every question is answered and every story, task list and plan that needs a person is settled.</h2>
      <div class="nowrow"><a class="more" href={href('work')}>Open the work ›</a></div>
    </div>
  {/if}
  <div class="nums">
    <a class="numc" href={href('decisions')}><span class="v num">{decisions.length}</span><span class="l">Decisions waiting on you</span></a>
    <button class="numc" class:bad={blocked > 0} type="button" onclick={() => preset({ mood: 'block' }, {})}><span class="v num">{blocked}</span><span class="l">Blocked features</span></button>
    <button class="numc" class:warn={crossWaits > 0} type="button" onclick={() => preset({}, { xwait: true })}><span class="v num">{crossWaits}</span><span class="l">Waiting on another project</span></button>
    <a class="numc" class:bad={gaps > 0} href={href('trace', null, { tab: 'gaps' })}><span class="v num">{gaps}</span><span class="l">Missing links</span></a>
  </div>
</div>

<div class="sec-h"><h2>{app.scope === '*' && m.projects.length > 1 ? 'Projects' : 'Current group'}</h2><a class="more" href={href('work')}>Open work ›</a></div>
<div class="pcards">
  {#each projects as p (p.scope)}
    {@const mine = m.groups.filter((g) => g.scope === p.scope)}
    {@const cur = mine.find((g) => g.current) ?? mine.find((g) => g.round !== 'done') ?? mine[0]}
    {@const pf = m.features.filter((f) => f.scope === p.scope)}
    {@const ts = pf.flatMap((f) => f.tasks.map((t) => m.byId.get(t) as Task))}
    {#if cur}
      {@const at = ['stories', 'tasks', 'done'].indexOf(cur.round)}
      <a class="c click" href={href('work', cur.name)} onclick={() => { if (app.scope === '*' && m.projects.length > 1) app.setScope(p.scope); }}>
        <span class="c-top"><PTag scope={p.scope} /><b>{p.name}</b><span class="spacer"></span>{#if p.codeRoots[0]}<span class="sub mono">{p.codeRoots[0]}</span>{/if}</span>
        <span class="sub">Now: group {cur.order} of {mine.length}</span>
        <h3 class="cap">{cur.name}</h3>
        <span class="steps3">{#each ['Stories', 'Feature by feature', 'Done'] as l, i (l)}<span class:past={i < at} class:here={i === at}>{l}</span>{/each}</span>
        <span class="meta"><span>{cur.features.length} features in this group</span><span>{pf.filter((f) => f.stage === 'done').length}/{pf.length} features done</span><span>{ts.filter((t) => t.mood === 'done').length}/{ts.length} tasks done</span></span>
      </a>
    {:else}
      <div class="c"><span class="c-top"><PTag scope={p.scope} /><b>{p.name}</b></span><span class="sub">No group yet. sw-craft shapes the first one.</span></div>
    {/if}
  {/each}
</div>

<div class="grid2">
  <div>
    <div class="sec-h"><h2>Next decisions</h2>{#if decisions.length > 1}<a class="more" href={href('decisions')}>See all {decisions.length} ›</a>{/if}</div>
    <div class="stack">
      {#each decisions.slice(1, 4) as d (d.kind + d.id)}<DecisionCard {d} />{:else}<p class="sub">Nothing else waits on you.</p>{/each}
    </div>
  </div>
  <div>
    <div class="sec-h"><h2>Recent activity</h2></div>
    <div class="card pad-md">
      {#each activity as a, i (i)}
        <div class="ev">
          <time datetime={a.at}>{when(a.at)}</time><Mk kind={moodOf(a.verb, a.outcome)} />
          <span><b>{a.who}</b> {a.verb} {#if a.item}<Ident id={a.item} />{/if}{#if a.outcome === 'error'} <span class="t-bad">· failed</span>{:else if a.outcome === 'pending'} <span class="t-warn">· not finished</span>{/if}</span>
        </div>
      {:else}
        <p class="sub">Nothing recorded yet. Kit writes and your console actions show here.</p>
      {/each}
    </div>
  </div>
</div>
