<script lang="ts">
  // What the person may do to one item, asked from the server each time the data changes.
  // A disabled action stays visible with the reason; nothing shows on a read-only console.
  import { act, actable, type Options } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';

  let { key, heading = true }: { key: string; heading?: boolean } = $props();
  let offered = $state<Options | null>(null);
  const uid = $props.id();

  $effect(() => {
    const item = key;
    void act.version;
    void app.loaded;
    if (!act.edit || !actable(item)) {
      offered = null;
      return;
    }
    let live = true;
    void act.options(item).then((o) => {
      if (live) offered = o;
    });
    return () => {
      live = false;
    };
  });

  /** Moves forward get the main button; going back never does. */
  const FORWARD = new Set(['q-answer', 'story-accept', 'tasks-confirm', 'plan-ready', 'submit-review', 'accept-slice']);
  const ready = $derived(offered?.actions.filter((a) => a.enabled) ?? []);
  const lead = $derived(ready.find((a) => FORWARD.has(a.action)));
  const waiting = $derived(offered?.actions.filter((a) => !a.enabled) ?? []);
</script>

{#if offered && offered.actions.length}
  <section class="acts" aria-label="Actions">
    {#if heading}<h3 class="acts-h">You can</h3>{/if}
    <div class="row-flex wrap">
      {#each ready as option (option.action)}
        <button class="btn" class:primary={option === lead} type="button" onclick={() => act.open(offered!.key, option, offered!.question)}>{option.label}</button>
      {:else}
        <span class="muted">Nothing to do here right now.</span>
      {/each}
    </div>
    {#if waiting.length}
      <ul class="acts-why">
        {#each waiting as option (option.action)}
          <li><button class="btn" type="button" disabled aria-describedby={`${uid}-${option.action}`}>{option.label}</button><span id={`${uid}-${option.action}`} class="muted">{option.why}</span></li>
        {/each}
      </ul>
    {/if}
  </section>
{/if}
