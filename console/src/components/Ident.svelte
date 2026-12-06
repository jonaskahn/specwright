<script lang="ts">
  // An item's ID as a link to its details. Inside its own project it needs no prefix; anywhere
  // else the project prefix comes first, in the project's colour.
  import { app } from '../lib/data/store.svelte';
  import { splitId } from '../lib/model';

  let { id, plain = false, open = null }: { id: string; plain?: boolean; open?: (() => void) | null } = $props();
  const parts = $derived(splitId(id, app.home));
  const hue = $derived(app.model.projects.find((p) => p.scope === parts.prefix)?.hue ?? 0);
  const label = $derived(parts.rest.replace(/^SESSION-/, 'Session '));
</script>

{#if plain}
  <span class="idt">{#if parts.prefix}<span class="pfx pc-{hue}">{parts.prefix}:</span>{/if}{label}</span>
{:else}
  <button class="idl" type="button" title={id} onclick={(e) => { e.stopPropagation(); if (open) open(); else app.peek = id; }}>{#if parts.prefix}<span class="pfx pc-{hue}">{parts.prefix}:</span>{/if}{label}</button>
{/if}
