<script lang="ts">
  // Where this page sits: Home, then the group, then the feature. Each step is a link back.
  let { steps }: { steps: { label: string; to?: string }[] } = $props();
</script>

<nav class="trail" aria-label="You are here">
  <ol>
    {#each steps as step, i (i)}
      <li aria-current={i === steps.length - 1 ? 'page' : undefined}>{#if step.to && i < steps.length - 1}<a href={step.to}>{step.label}</a>{:else}{step.label}{/if}</li>
    {/each}
  </ol>
</nav>
