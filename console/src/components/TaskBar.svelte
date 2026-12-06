<script lang="ts">
  import type { Task } from '../lib/model';

  let { tasks }: { tasks: Task[] } = $props();
  const n = $derived(tasks.length || 1);
  const count = (mood: string) => tasks.filter((t) => t.mood === mood).length;
</script>

{#if tasks.length}
  <div class="bar" role="img" aria-label={`${count('done')} of ${tasks.length} tasks done`}>
    <i class="d" style:width={`${(count('done') / n) * 100}%`}></i><i class="p" style:width={`${(count('prog') / n) * 100}%`}></i><i class="b" style:width={`${(count('block') / n) * 100}%`}></i>
  </div>
{/if}
