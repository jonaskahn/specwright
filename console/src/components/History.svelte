<script lang="ts">
  // The change history of one item's spec files: who changed what, through which agent, when.
  // Lines come from the history logs beside each file (kitlib/history.py), newest first.
  import { app } from '../lib/data/store.svelte';
  import { age, createdBy, HISTORY_KIND_WORD, historyWhat, historyWho, personMark, type HistoryRow } from '../lib/model';
  import Icon from './Icon.svelte';
  import Ident from './Ident.svelte';

  let {
    rows,
    kinds = false,
    limit = 8,
    title = 'History',
    filter = false,
  }: { rows: HistoryRow[]; kinds?: boolean; limit?: number; title?: string; filter?: boolean } = $props();

  let only = $state<HistoryRow['kind'] | 'all'>('all');
  let all = $state(false);

  const present = $derived([...new Set(rows.map((r) => r.kind))]);
  const shown = $derived(only === 'all' ? rows : rows.filter((r) => r.kind === only));
  const visible = $derived(all ? shown : shown.slice(0, limit));
  const made = $derived(createdBy(shown));
  const people = $derived([...new Set(shown.map(historyWho))]);

  function hue(name: string): number {
    let n = 0;
    for (const ch of name) n = (n * 31 + ch.charCodeAt(0)) >>> 0;
    return n % 4;
  }
  const when = (at: string) => (at.length >= 16 ? at.slice(0, 16).replace('T', ' ') + ' UTC' : at);
</script>

<section class="hist" aria-label={title}>
  <div class="hist-h">
    <h3><Icon name="history" />{title}</h3>
    {#if shown.length}<span class="sub">{shown.length} change{shown.length === 1 ? '' : 's'} · {people.length} {people.length === 1 ? 'person' : 'people'}</span>{/if}
  </div>
  {#if filter && present.length > 1}
    <div class="seg hist-seg" role="group" aria-label="Show the history of">
      <button type="button" aria-pressed={only === 'all'} onclick={() => (only = 'all')}>All</button>
      {#each present as k (k)}<button type="button" aria-pressed={only === k} onclick={() => (only = k)}>{HISTORY_KIND_WORD[k]}</button>{/each}
    </div>
  {/if}
  {#if made}
    <p class="hist-made sub">Created by <b>{historyWho(made)}</b>{made.via ? ` via ${made.via}` : ''} · {age(made.at, app.today)}{kinds && only === 'all' ? ` (${HISTORY_KIND_WORD[made.kind].toLowerCase()})` : ''}</p>
  {/if}
  {#if !shown.length}
    <p class="sub">No changes recorded yet. Every kit script logs the files it changes; older files can be seeded from git with <span class="mono">history.py backfill</span>.</p>
  {:else}
    <ol class="hist-list">
      {#each visible as h, i (h.file + h.at + i)}
        {@const who = historyWho(h)}
        <li class="hist-row">
          <span class="av ag-{hue(who)}" aria-hidden="true">{personMark(who)}</span>
          <div class="hist-main">
            <div class="hist-line">
              <b>{who}</b>
              <span>{historyWhat(h)}</span>
              {#if h.target && h.target !== h.item}<Ident id={h.target} />{/if}
            </div>
            <div class="hist-meta">
              <time datetime={h.at} title={when(h.at)}>{age(h.at, app.today) || when(h.at)} · {h.at.slice(11, 16)}</time>
              {#if h.via}<span class="pill neutral">via {h.via}</span>{/if}
              {#if kinds}<span class="pill">{HISTORY_KIND_WORD[h.kind]}{h.kind === 'plan' ? ` ${h.file.split('/').pop()}` : ''}</span>{/if}
              {#if h.detected}<span class="pill warn" title="Changed between two kit scripts (by hand or an editor), noticed by the next one">noticed</span>{/if}
              {#if h.backfilled}<span class="pill neutral" title="Seeded from git history">from git</span>{/if}
              {#if h.unconfirmed}<span class="pill warn" title="The person had not confirmed who they are (identity.py set)">unconfirmed name</span>{/if}
              {#if h.after && h.action !== 'commit'}<span class="mono hist-hash" title="Content hash before → after">{h.before ? `${h.before.slice(0, 7)} → ` : ''}{h.after.slice(0, 7)}</span>{/if}
            </div>
          </div>
        </li>
      {/each}
    </ol>
    {#if shown.length > limit}
      <button class="more" type="button" onclick={() => (all = !all)}>{all ? 'Show fewer' : `Show all ${shown.length}`}</button>
    {/if}
  {/if}
</section>
