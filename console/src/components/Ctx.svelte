<script lang="ts">
  // Where this page is (program › project › group › page), and the group filter as a chip.
  import { app } from '../lib/data/store.svelte';

  let { page, withGroup = true }: { page: string; withGroup?: boolean } = $props();
  const project = $derived(app.model.projects.find((p) => p.scope === app.scope) ?? null);
  const several = $derived(app.model.projects.length > 1);
</script>

<div class="ctx">
  <nav class="crumbs" aria-label="You are here">
    {#if several}<button type="button" onclick={() => app.setScope('*')}>Program</button><span aria-hidden="true">›</span>{/if}
    {#if project}<button type="button" onclick={() => (app.group = null)}>{project.scope} · {project.name}</button><span aria-hidden="true">›</span>{/if}
    {#if app.group && withGroup}<span class="here">{app.group}</span><span aria-hidden="true">›</span>{/if}
    <span>{page}</span>
  </nav>
  {#if app.group && withGroup}<span class="gchip">Only {app.group}<button type="button" aria-label="Show every group" onclick={() => (app.group = null)}>×</button></span>{/if}
</div>
