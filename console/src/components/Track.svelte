<script lang="ts">
  import { STAGE_INDEX, STAGE_NAME, STAGES, type Stage } from '../lib/model';

  let { stage }: { stage: Stage } = $props();
  const at = $derived(STAGE_INDEX[stage]);
</script>

<div class="track" role="img" aria-label={`Station ${STAGE_NAME[stage]}`}>
  {#each STAGES as [key], i (key)}<i class:past={i < at || stage === 'done'} class:here={i === at && stage !== 'done'}></i>{/each}
</div>
