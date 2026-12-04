<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { runSummaries, runWords } from '../lib/live';
  import { href } from '../lib/router';
  const runs = $derived(runSummaries(app.live, app.scope));
  const several = $derived(app.scope === '*' && app.scopes.length > 1);
</script>

{#each runs as r (r.scope)}
  <a class="live-run" class:failed={r.failed > 0} href={href('board')} title={`${runWords(r, several)}. Each feature updates as soon as it is checked.`} aria-label={runWords(r, several)} aria-live="polite">
    <span class="dot" class:pulse={r.working > 0} aria-hidden="true"></span><span class="words" aria-hidden="true">{runWords(r, several)}</span><span class="short" aria-hidden="true">{r.settled}/{r.total}</span>
  </a>
{/each}
