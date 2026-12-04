<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { preview } from '../lib/preview.svelte';
  import { groupSummaries, placeOf } from '../lib/groups';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';
  import { NAV } from './nav';

  interface Entry { label: string; sub: string; to: string; icon: string; key?: string }
  let dialog: HTMLDialogElement | undefined = $state();
  let input: HTMLInputElement | undefined = $state();
  let text = $state('');
  let at = $state(0);

  const entries = $derived.by<Entry[]>(() => {
    const needle = text.trim().toLowerCase();
    const out: Entry[] = [];
    for (const n of NAV) if (!needle || n.label.toLowerCase().includes(needle)) out.push({ label: n.label, sub: 'Page', to: href(n.route), icon: n.icon });
    for (const g of groupSummaries(app.loaded, app.scope)) {
      if (!needle || g.name.toLowerCase().includes(needle)) out.push({ label: g.name, sub: `Group ${g.order} · ${g.next}`, to: href('groups', g.key), icon: 'board' });
    }
    if (!needle) for (const r of app.recent) out.push({ label: r.label, sub: 'Recently opened', to: `#/${r.path}`, icon: 'features' });
    if (needle.length >= 2) {
      for (const f of app.features) {
        if ((f.id + ' ' + f.title).toLowerCase().includes(needle)) out.push({ label: f.id, sub: f.title, to: href('features', f.id), icon: 'features', key: f.id });
      }
      // A task, a criterion or a record has no page of its own: open the page it lives on and read it there.
      const found = app.graph.find({ text: needle }).filter((n) => n.kind !== 'feat' && n.kind !== 'group').slice(0, 12);
      for (const node of found) {
        const place = placeOf(app.loaded, node.key);
        out.push({ label: node.key, sub: node.title, to: href(place.route, place.param), icon: place.route === 'records' ? 'records' : 'tasks', key: node.key });
      }
    }
    return out.slice(0, 40);
  });

  $effect(() => {
    if (!dialog) return;
    if (app.paletteOpen && !dialog.open) {
      dialog.showModal();
      text = '';
      at = 0;
      queueMicrotask(() => input?.focus());
    } else if (!app.paletteOpen && dialog.open) dialog.close();
  });

  /** Enter opens the page; Shift+Enter reads the item in the preview, where the user already is. */
  function go(entry: Entry | undefined, read = false) {
    if (!entry) return;
    app.paletteOpen = false;
    if (read && entry.key) preview.openKey(entry.key);
    else {
      location.hash = entry.to;
      if (entry.key && !app.features.some((f) => f.id === entry.key)) queueMicrotask(() => preview.openKey(entry.key as string));
    }
  }
  function key(e: KeyboardEvent) {
    if (e.key === 'ArrowDown') { at = Math.min(at + 1, entries.length - 1); e.preventDefault(); }
    else if (e.key === 'ArrowUp') { at = Math.max(at - 1, 0); e.preventDefault(); }
    else if (e.key === 'Enter') { go(entries[at], e.shiftKey); e.preventDefault(); }
  }
  function global(e: KeyboardEvent) {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { app.paletteOpen = !app.paletteOpen; e.preventDefault(); }
  }
</script>

<svelte:window onkeydown={global} />
<dialog class="palette-dialog" bind:this={dialog} aria-label="Command palette" onclose={() => (app.paletteOpen = false)} onclick={(e) => e.target === dialog && (app.paletteOpen = false)}>
  <div class="palette">
    <div class="q">
      <Icon name="query" />
      <input bind:this={input} bind:value={text} oninput={() => (at = 0)} onkeydown={key} aria-label="Search" placeholder="Jump to a screen or item" />
      <span class="kbd">Esc</span>
    </div>
    <div class="g" role="listbox">
      {#each entries as entry, i (entry.to + entry.label)}
        <div class="mi" role="option" tabindex="-1" aria-selected={i === at} onclick={() => go(entry)} onkeydown={(e) => e.key === 'Enter' && go(entry)} onmouseenter={() => (at = i)}>
          <Icon name={entry.icon} /><span>{entry.label}</span><span class="sub muted">{entry.sub}</span>
        </div>
      {:else}
        <p class="hint">No match. Try a feature name or an identifier.</p>
      {/each}
    </div>
  </div>
</dialog>
