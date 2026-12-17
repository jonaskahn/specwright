<script lang="ts">
  // Search: any page, group, feature, criterion, task, plan or record, by ID or title.
  import { app } from '../lib/data/store.svelte';
  import { drop, soft } from '../lib/motion';
  import type { Feature, Plan } from '../lib/model';
  import { href } from '../lib/router';
  import Ident from './Ident.svelte';
  import { NAV } from './nav';

  interface Hit {
    group: string;
    id: string | null;
    title: string;
    go: () => void;
  }

  let q = $state('');
  let sel = $state(0);
  let input: HTMLInputElement | undefined = $state();

  const hits = $derived.by(() => {
    const needle = q.trim().toLowerCase();
    const m = app.model;
    const has = (text: string) => !needle || text.toLowerCase().includes(needle);
    const out: Hit[] = [];
    for (const n of NAV) if (has(n.label)) out.push({ group: 'Pages', id: null, title: n.label, go: () => (location.hash = href(n.route)) });
    for (const name of m.groupNames) if (has(name)) out.push({ group: 'Groups', id: null, title: name, go: () => (location.hash = href('work', name)) });
    if (needle) {
      const items: [string, { id: string; title?: string; file?: string }[]][] = [
        ['Features', m.features],
        ['Records', m.records],
        ['Tasks', m.tasks],
        ['Acceptance criteria', m.criteria],
        ['Plans', m.plans],
      ];
      for (const [group, list] of items) {
        let n = 0;
        for (const it of list) {
          const title = it.title ?? (it as Plan).file ?? it.id;
          if (n < 8 && has(`${it.id} ${title}`)) {
            n++;
            out.push({ group, id: it.id, title, go: () => (group === 'Features' ? (location.hash = href('features', (it as Feature).id)) : (app.peek = it.id)) });
          }
        }
      }
    }
    return out.slice(0, 60);
  });
  const groups = $derived([...new Set(hits.map((h) => h.group))]);

  $effect(() => {
    if (app.paletteOpen) {
      q = '';
      sel = 0;
      queueMicrotask(() => input?.focus());
    }
  });

  function choose(h: Hit | undefined) {
    if (!h) return;
    app.paletteOpen = false;
    h.go();
  }

  function onKey(e: KeyboardEvent) {
    const typing = e.target instanceof HTMLElement && /^(INPUT|TEXTAREA|SELECT)$/.test(e.target.tagName);
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') {
      app.paletteOpen = !app.paletteOpen;
      e.preventDefault();
    } else if (e.key === '/' && !typing && !app.paletteOpen) {
      app.paletteOpen = true;
      e.preventDefault();
    } else if (app.paletteOpen) {
      if (e.key === 'Escape') app.paletteOpen = false;
      else if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
        sel = (sel + (e.key === 'ArrowDown' ? 1 : -1) + hits.length) % Math.max(1, hits.length);
        e.preventDefault();
      } else if (e.key === 'Enter') {
        choose(hits[sel]);
        e.preventDefault();
      }
    } else if (e.key === 'Escape' && app.peek) app.peek = null;
  }
</script>

<svelte:window onkeydown={onKey} />

{#if app.paletteOpen}
  <div class="modal" data-popup transition:soft role="presentation" onclick={(e) => { if (e.target === e.currentTarget) app.paletteOpen = false; }}>
    <div class="pal" transition:drop role="dialog" aria-label="Search">
      <input bind:this={input} bind:value={q} oninput={() => (sel = 0)} placeholder="Search by identifier or title" autocomplete="off" aria-label="Search by identifier or title" />
      <div class="pal-list" role="listbox">
        {#each groups as g (g)}
          <div class="pal-g">{g}</div>
          {#each hits.filter((h) => h.group === g) as h (h.group + (h.id ?? h.title))}
            {@const i = hits.indexOf(h)}
            <button class="pal-i" type="button" role="option" aria-selected={i === sel} onmouseenter={() => (sel = i)} onclick={() => choose(h)}>
              {#if h.id}<span class="k"><Ident id={h.id} plain /></span>{/if}<span class="t">{h.title}</span>
            </button>
          {/each}
        {:else}
          <p class="pal-g">Nothing matches.</p>
        {/each}
      </div>
    </div>
  </div>
{/if}
