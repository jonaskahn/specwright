<script lang="ts">
  import Agent from '../components/Agent.svelte';
  import Ctx from '../components/Ctx.svelte';
  import DecisionCard from '../components/DecisionCard.svelte';
  import Icon from '../components/Icon.svelte';
  import Ident from '../components/Ident.svelte';
  import MindMap from '../components/MindMap.svelte';
  import Mk from '../components/Mk.svelte';
  import PTag from '../components/PTag.svelte';
  import StaleBanner from '../components/StaleBanner.svelte';
  import { act } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import { age, agentActive, DECISION_ICON, DECISION_WORD, featureOf, recentlyFinished, STAGES, type Feature, type Task } from '../lib/model';
  import { projectMap } from '../lib/mindmap';
  import { move } from '../lib/motion';
  import { href } from '../lib/router';
  import { sheet } from '../lib/sheet.svelte';

  const STATION_ICON: Record<string, string> = { shape: 'shapes', spec: 'file', review: 'eye', plan: 'tasks', build: 'hammer', done: 'check' };
  const m = $derived(app.model);
  const decisions = $derived(m.decisions.filter((d) => app.inView(d.scope)));
  const top = $derived(decisions[0] ?? null);
  const feats = $derived(m.features.filter((f) => app.inView(f.scope)));
  const blocked = $derived(feats.filter((f) => f.mood === 'block').length);
  const crossWaits = $derived(feats.reduce((n, f) => n + f.waits.filter((w) => w.cross && !w.met).length, 0));
  const gaps = $derived(feats.reduce((n, f) => n + f.gaps.criteria + f.gaps.plan, 0));
  const projects = $derived(m.projects.filter((p) => app.inView(p.scope)));
  // How many features stand at each station, and how many of them wait on a person or are blocked.
  const stations = $derived(
    STAGES.map(([key, label]) => {
      const here = feats.filter((f) => f.stage === key);
      return { key, label, n: here.length, blocked: here.filter((f) => f.mood === 'block').length, need: here.filter((f) => f.mood === 'wait').length };
    }),
  );
  const activity = $derived(m.activity.filter((a) => app.inView(a.scope)).slice(0, 8));
  // Agents report themselves; working or quiet follows the clock, so it ticks every minute.
  let clock = $state(Date.now());
  $effect(() => {
    const timer = setInterval(() => (clock = Date.now()), 60_000);
    return () => clearInterval(timer);
  });
  const agents = $derived(m.agents.filter((a) => app.inView(a.scope)));
  const working = $derived(agents.filter((a) => agentActive(a.last, clock)).length);
  const finished = $derived(recentlyFinished(m, (s) => app.inView(s)));
  const titleOf = (item: string | null) => {
    const f = featureOf(m, item);
    return f ? ((m.byId.get(f) as Feature | undefined)?.title ?? null) : null;
  };
  const title = $derived(app.scope === '*' ? (m.projects.length > 1 ? 'Program' : (m.projects[0]?.name ?? 'Home')) : (m.projects.find((p) => p.scope === app.scope)?.name ?? app.scope));

  const tree = $derived(projectMap(m, app.loaded, title, (s) => app.inView(s)));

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

  function ago(at: string): string {
    const min = Math.floor((clock - Date.parse(at)) / 60_000);
    if (Number.isNaN(min)) return '';
    if (min < 1) return 'just now';
    if (min < 60) return `${min} min ago`;
    const h = Math.floor(min / 60);
    return h < 48 ? `${h} h ${min % 60} min ago` : `${Math.floor(h / 24)} days ago`;
  }

  const moodOf = (verb: string, outcome: string, mark: string) => (outcome === 'error' ? 'block' : outcome === 'pending' ? 'wait' : mark === 'working' ? 'prog' : /asked|opened/.test(verb) ? 'wait' : /status|started/.test(verb) ? 'prog' : 'done');
</script>

<Ctx page="Home" withGroup={false} />
<div class="page-h">
  <div>
    <h1><Icon name="home" />{title}</h1>
    <p class="lede2"><b>{feats.length}</b> feature{feats.length === 1 ? '' : 's'} in {projects.length} project{projects.length === 1 ? '' : 's'} · <b>{decisions.length}</b> waiting on you{agents.length ? ` · ${working} of ${agents.length} agent${agents.length === 1 ? '' : 's'} working` : ''}</p>
  </div>
</div>
<StaleBanner />

<section class="card rail-card" aria-labelledby="rail-t">
  <div class="rail-h">
    <h2 id="rail-t"><Icon name="trace" />Where the work stands</h2>
    <span class="sub">{feats.length} feature{feats.length === 1 ? '' : 's'} by station{app.scope === '*' && m.projects.length > 1 ? ` across ${m.projects.length} projects` : ''}</span>
    <span class="spacer"></span>
    <a class="more" href={href('features')}>Open features ›</a>
  </div>
  <ol class="rail">
    {#each stations as s (s.key)}
      <li>
        <button class="stn" class:has={s.n > 0} class:none={s.n === 0} class:fin={s.key === 'done' && s.n > 0} class:need={s.key !== 'done' && s.need > 0} type="button" aria-label={`${s.label}: ${s.n} feature${s.n === 1 ? '' : 's'}${s.blocked ? `, ${s.blocked} blocked` : ''}${s.need ? `, ${s.need} need you` : ''}. Show them.`} onclick={() => preset({ stage: s.key }, {})}>
          <span class="stn-top"><span class="stn-node" aria-hidden="true"></span><i class="stn-line" aria-hidden="true"></i></span>
          <span class="stn-count num">{s.n}</span>
          <span class="stn-name"><Icon name={STATION_ICON[s.key]} size="sm" />{s.label}</span>
          {#if s.blocked}<span class="stn-note bad">{s.blocked} blocked</span>{:else if s.key !== 'done' && s.need}<span class="stn-note need">{s.need} need{s.need === 1 ? 's' : ''} you</span>{:else}<span class="stn-note">&nbsp;</span>{/if}
        </button>
      </li>
    {/each}
  </ol>
</section>

{#if tree.children.length}
  <section class="home-map" aria-labelledby="map-t">
    <div class="sec-h"><h2 id="map-t"><Icon name="tree" />Project map</h2><span class="sub">groups in work order, then their features</span></div>
    <MindMap root={tree} label={`Map of ${title}`} />
  </section>
{/if}

<div class="home-grid">
  <div>
    <div class="sec-h"><h2><Icon name={top ? 'flag' : 'check'} />{top ? 'Needs your decision first' : 'Nothing waits on you'}</h2><a class="more" href={href('decisions')}>All {decisions.length} decisions ›</a></div>
    {#if top}
      <section class="slip" aria-labelledby="slip-t">
        <div class="slip-h">
          <span class="slip-k"><Icon name={DECISION_ICON[top.kind]} size="sm" />{DECISION_WORD[top.kind]}</span>
          {#if top.blocking}<span class="pill bad"><Mk kind="block" />Blocking</span>{/if}
          <span class="spacer"></span>
          <Ident id={top.id} />
        </div>
        <div class="slip-b">
          <h2 id="slip-t">{top.title}</h2>
          <div class="sub">Holds back {top.frees} feature{top.frees > 1 ? 's' : ''}{top.since ? ` · waiting since ${age(top.since, app.today)}` : ''}</div>
          {#if top.first}<div class="sub"><Mk kind="block" /> First: {#if top.first.id}<Ident id={top.first.id} /><span aria-hidden="true">&nbsp;—&nbsp;</span>{/if}{top.first.text}</div>{/if}
          <div class="slip-row">
            {#if top.action && act.edit}<button class="btn primary" type="button" onclick={() => sheet.open(top.id, top.action!)}><Icon name="check" size="sm" />{top.verb}</button>{:else if top.ask}<button class="btn primary" type="button" onclick={() => app.ask(top.ask!)}><Icon name="copy" size="sm" />Copy request for the agent</button>{/if}
            <button class="btn" type="button" onclick={() => (app.peek = top.id)}><Icon name="info" size="sm" />Details</button>
          </div>
        </div>
      </section>
    {:else}
      <div class="card"><p>Every question is answered and every feature, task list and plan that needs a person is settled.</p><p class="mt4"><a class="more" href={href('work')}>Open the work ›</a></p></div>
    {/if}

    {#if decisions.length > 1}
      <div class="sec-h"><h2><Icon name="list" />Next decisions</h2>{#if decisions.length > 4}<a class="more" href={href('decisions')}>See all {decisions.length} ›</a>{/if}</div>
      <div class="stack">
        {#each decisions.slice(1, 4) as d (d.kind + d.id)}<div animate:move><DecisionCard {d} /></div>{/each}
      </div>
    {/if}

    <div class="sec-h"><h2><Icon name="stack" />{app.scope === '*' && m.projects.length > 1 ? 'Projects' : 'Current group'}</h2><a class="more" href={href('work')}>Open work ›</a></div>
    <div class="prows2">
      {#each projects as p (p.scope)}
        {@const mine = m.groups.filter((g) => g.scope === p.scope)}
        {@const cur = mine.find((g) => g.current) ?? mine.find((g) => g.round !== 'done') ?? mine[0]}
        {@const pf = m.features.filter((f) => f.scope === p.scope)}
        {@const ts = pf.flatMap((f) => f.tasks.map((t) => m.byId.get(t) as Task))}
        {#if cur}
          {@const at = ['features', 'tasks', 'done'].indexOf(cur.round)}
          <a class="prow2" href={href('work', cur.name)} onclick={() => { if (app.scope === '*' && m.projects.length > 1) app.setScope(p.scope); }}>
            <div>
              <span class="c-top"><PTag scope={p.scope} /><b>{p.name}</b></span>
              {#if p.codeRoots[0]}<span class="sub mono">{p.codeRoots[0]}</span>{/if}
            </div>
            <div>
              <span class="sub">Now: group {cur.order} of {mine.length}</span>
              <h3>{cur.name}</h3>
              <span class="steps3">{#each ['Features', 'Feature by feature', 'Done'] as l, i (l)}<span class:past={i < at} class:here={i === at}>{l}</span>{/each}</span>
            </div>
            <div>
              <span class="fig"><Icon name="features" size="sm" />{pf.filter((f) => f.stage === 'done').length}/{pf.length} features done</span>
              <span class="fig"><Icon name="tasks" size="sm" />{ts.filter((t) => t.mood === 'done').length}/{ts.length} tasks done</span>
              <span class="sub">{cur.features.length} features in this group</span>
            </div>
          </a>
        {:else}
          <div class="prow2"><div><span class="c-top"><PTag scope={p.scope} /><b>{p.name}</b></span></div><span class="sub">No group yet. sw-craft shapes the first one.</span></div>
        {/if}
      {/each}
    </div>
  </div>

  <div>
    <div class="sec-h"><h2><Icon name="flag" />Open items</h2><span class="sub">tap one to see them</span></div>
    <div class="ledger">
      <a href={href('decisions')}><Icon name="inbox" /><span>Decisions waiting on you</span><span class="n" class:hot={decisions.length > 0}>{decisions.length}</span></a>
      <button type="button" onclick={() => preset({ mood: 'block' }, {})}><Icon name="block" /><span>Blocked features</span><span class="n" class:bad={blocked > 0}>{blocked}</span></button>
      <button type="button" onclick={() => preset({}, { xwait: true })}><Icon name="link" /><span>Waiting on another project</span><span class="n" class:warn={crossWaits > 0}>{crossWaits}</span></button>
      <a href={href('trace', null, { tab: 'gaps' })}><Icon name="gap" /><span>Missing links</span><span class="n" class:bad={gaps > 0}>{gaps}</span></a>
    </div>

    {#if agents.length}
      <div class="sec-h"><h2><Icon name="bot" />Agents</h2><span class="sub">{working} working{agents.length > working ? `, ${agents.length - working} quiet` : ''}</span></div>
      <p class="sub mb-sm">Each agent reports its own name. Nothing here locks or starts work.</p>
      <div class="work-now">
        {#each agents as a (a.scope + a.who)}
          {@const live = agentActive(a.last, clock)}
          <div class="wn" animate:move class:quiet={!live}>
            <div class="top">
              <Agent who={a.who} bare size="md" dot={live ? 'live' : 'quiet'} />
              <div><b>{a.who}</b><small>{a.doing ?? (live ? 'Working' : 'Was working')}{a.skill ? ` · ${a.skill}` : ''} · since {when(a.since)}</small></div>
              {#if live}<span class="pill accent"><Mk kind="prog" />Working</span>{:else}<span class="pill">Quiet</span>{/if}
            </div>
            <div class="row-flex"><PTag scope={a.scope} />{#if a.item}<Ident id={a.item} />{/if}</div>
            {#if titleOf(a.item)}<h3>{titleOf(a.item)}</h3>{/if}
            <div class="sub">Last step: {a.lastVerb}{#if a.lastItem && a.lastItem !== a.item}&nbsp;<Ident id={a.lastItem} />{/if} · {live ? ago(a.last) : `last seen ${ago(a.last)}`}</div>
            {#if !live}<div class="sub">It may be out of tokens or closed. Another agent can carry it on once you say so in its chat.</div>{/if}
          </div>
        {/each}
      </div>
    {/if}

    {#if finished.length}
      <div class="sec-h"><h2><Icon name="check" />Recently finished</h2><span class="sub">and who did it</span></div>
      <div class="stack">
        {#each finished as d, i (i)}
          <article class="c">
            <div class="c-top">{#if d.row.item}<Ident id={d.row.item} />{:else}<PTag scope={d.row.scope} />{/if}<span class="spacer"></span><time class="sub mono" datetime={d.row.at}>{when(d.row.at)}</time></div>
            <div class="row-flex"><span class="pill ok"><Mk kind="done" />{d.what}</span></div>
            {#if titleOf(d.row.item)}<h3>{titleOf(d.row.item)}</h3>{/if}
            <span class="by">{#each d.people as p, j (p.who)}{#if j}<span class="what" aria-hidden="true">·</span>{/if}<Agent who={p.who} />{#if p.what}<span class="what">{p.what}</span>{/if}{/each}</span>
          </article>
        {/each}
      </div>
    {/if}

    <div class="sec-h"><h2><Icon name="history" />Recent activity</h2><span class="sub">newest first</span></div>
    <div class="card pad-md">
      <div class="rows">
        {#each activity as a, i (i)}
          <div class="ev">
            <time datetime={a.at}>{when(a.at)}</time><Mk kind={moodOf(a.verb, a.outcome, a.mark)} />
            <span><Agent who={a.who} /> {a.verb} {#if a.item}<Ident id={a.item} />{/if}{#if a.doing} <span class="sub">· {a.doing}</span>{/if}{#if a.outcome === 'error'} <span class="t-bad">· failed</span>{:else if a.outcome === 'pending'} <span class="t-warn">· not finished</span>{/if}</span>
          </div>
        {:else}
          <p class="sub">Nothing recorded yet. What agents do and your console actions show here.</p>
        {/each}
      </div>
    </div>
  </div>
</div>
