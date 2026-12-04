<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { liveLook, liveTitle } from '../lib/live';
  import Mark from './Mark.svelte';
  /** A feature key, `SCOPE:FEAT-NNN`. Shows nothing unless an open run holds the feature. */
  let { id }: { id: string } = $props();
  const beat = $derived(app.liveItems.get(id));
  const look = $derived(beat ? liveLook(beat) : null);
</script>

{#if beat && look}
  <span class="pill {look.tone} live-mark" class:pulse={beat.state === 'working'} title={liveTitle(beat)}><Mark shape={look.shape} />{look.label}</span>
{/if}
