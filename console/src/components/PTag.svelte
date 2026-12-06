<script lang="ts">
  import { app } from '../lib/data/store.svelte';

  let { scope }: { scope: string } = $props();
  const hue = $derived(app.model.projects.find((p) => p.scope === scope)?.hue ?? 0);
</script>

<span class="ptag pc-{hue}"><i></i>{scope}</span>
