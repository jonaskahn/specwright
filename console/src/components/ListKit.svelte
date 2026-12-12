<script lang="ts" generics="T">
  // A filter bar, a grid of cards and a pager: the same toolkit on every list.
  import type { Snippet } from 'svelte';
  import { app } from '../lib/data/store.svelte';
  import { applyList, clearList, PAGE_SIZES, type ListConfig } from '../lib/listkit';
  import { arrive, move } from '../lib/motion';
  import Icon from './Icon.svelte';

  let { id, rows, config, card, grid = 'cards', keyOf }: { id: string; rows: T[]; config: ListConfig<T>; card: Snippet<[T]>; grid?: string; /** A stable key per row, so a row that moves glides instead of being redrawn. */ keyOf?: (row: T, index: number) => string } = $props();
  // The list keeps its own state for the page's life; created here, never inside a derived value.
  // svelte-ignore state_referenced_locally
  const s = app.list(id);
  const out = $derived(applyList(rows, s, config));
  let top: HTMLElement | undefined = $state();

  function go(page: number) {
    s.page = page;
    top?.scrollIntoView({ block: 'start', behavior: 'smooth' });
  }
</script>

<div bind:this={top} class="listkit">
  <div class="fbar" class:open={s.open}>
    <label class="fsearch"><Icon name="search" /><span class="sr-only">Search {config.noun}</span><input type="search" placeholder={`Search ${config.noun}`} value={s.q} oninput={(e) => { s.q = e.currentTarget.value; s.page = 1; }} /></label>
    <button class="btn sm ftoggle" type="button" aria-expanded={s.open} onclick={() => (s.open = !s.open)}><Icon name="list" />Filters{out.active.length ? ` (${out.active.length})` : ''}</button>
    {#each config.filters as f (f.key)}
      <select class="fsel" class:set={!!s.filters[f.key]} aria-label={f.label} value={s.filters[f.key] ?? ''} onchange={(e) => { s.filters[f.key] = e.currentTarget.value; s.page = 1; }}>
        <option value="">{f.label}: All</option>
        {#each f.options() as [v, l] (v)}<option value={v}>{f.label}: {l}</option>{/each}
      </select>
    {/each}
    {#each config.toggles as t (t.key)}
      <label class="ftog"><input type="checkbox" checked={!!s.toggles[t.key]} onchange={(e) => { s.toggles[t.key] = e.currentTarget.checked; s.page = 1; }} />{t.label}</label>
    {/each}
    <span class="spacer"></span>
    {#if config.sorts.length > 1}
      <select class="fsel" aria-label="Sort" value={s.sort || config.sorts[0].key} onchange={(e) => (s.sort = e.currentTarget.value)}>
        {#each config.sorts as so (so.key)}<option value={so.key}>Sort: {so.label}</option>{/each}
      </select>
    {/if}
  </div>
  {#if out.active.length}
    <div class="chips">
      {#each out.active as [k, words] (k)}<button class="chip" type="button" onclick={() => clearList(s, k)}>{words}<b aria-label="Remove">×</b></button>{/each}
      <button class="more" type="button" onclick={() => clearList(s, null)}>Clear all</button>
    </div>
  {/if}
  {#if out.shown.length}
    <div class={grid}>{#each out.shown as row, i (keyOf ? keyOf(row, i) : i)}<div class="cell" animate:move in:arrive={{ y: 8 }}>{@render card(row)}</div>{/each}</div>
  {:else}
    <div class="empty">No {config.noun} match. {#if out.active.length}<button class="more" type="button" onclick={() => clearList(s, null)}>Clear filters</button>{/if}</div>
  {/if}
  <div class="pager">
    <span class="num">{out.rows.length ? `${(out.page - 1) * s.size + 1}–${Math.min(out.page * s.size, out.rows.length)} of ${out.rows.length}` : '0'} {config.noun}</span>
    {#if out.pages > 1}
      <div class="pages">
        <button type="button" disabled={out.page === 1} aria-label="Previous page" onclick={() => go(out.page - 1)}>‹</button>
        {#each out.pageList as n, i (i)}
          {#if n === '…'}<button type="button" disabled>…</button>{:else}<button type="button" aria-current={n === out.page ? 'page' : undefined} onclick={() => go(n)}>{n}</button>{/if}
        {/each}
        <button type="button" disabled={out.page === out.pages} aria-label="Next page" onclick={() => go(out.page + 1)}>›</button>
      </div>
    {/if}
    <label class="row-flex">Per page <select class="fsel" value={s.size} onchange={(e) => { s.size = Number(e.currentTarget.value); s.page = 1; }}>{#each PAGE_SIZES as n (n)}<option value={n}>{n}</option>{/each}</select></label>
  </div>
</div>
