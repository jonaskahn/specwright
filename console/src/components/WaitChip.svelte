<script lang="ts">
  import type { Wait } from '../lib/model';
  import Ident from './Ident.svelte';
  import Mk from './Mk.svelte';

  let { wait }: { wait: Wait } = $props();
  const words = $derived(wait.kind === 'contract only' ? (wait.met ? 'contract ready' : 'needs contract') : wait.met ? 'built' : 'needs it built');
</script>

<span class="wait" class:met={wait.met} title={`${wait.met ? 'Ready' : 'Waits for'}: ${wait.kind}`}>
  {#if wait.met}<span aria-hidden="true">✓</span>{:else}<Mk kind="wait" />{/if}
  <Ident id={wait.id} /> · {words}
</span>
