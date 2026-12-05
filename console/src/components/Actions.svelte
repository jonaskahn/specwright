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

  /** Moves forward first (the first one is the main button), then the rest, going back last. */
  const ready = $derived(offered?.actions.filter((a) => a.enabled) ?? []);
  const next = $derived(ready.filter((a) => (a.step ?? 'more') === 'next'));
  const more = $derived(ready.filter((a) => (a.step ?? 'more') === 'more'));
  const back = $derived(ready.filter((a) => a.step === 'back'));
  const waiting = $derived(offered?.actions.filter((a) => !a.enabled) ?? []);
</script>

{#if offered && offered.actions.length}
  <section class="acts" aria-label="Actions">
    {#if heading}<h3 class="acts-h">You can</h3>{/if}
    {#if next.length || more.length}
      <div class="row-flex wrap acts-row">
        {#each next as option, i (option.action)}
          <button class="btn" class:primary={i === 0} type="button" onclick={() => act.open(offered!.key, option, offered!.question)}>{option.label}</button>
        {/each}
        {#each more as option (option.action)}
          <button class="btn" type="button" onclick={() => act.open(offered!.key, option, offered!.question)}>{option.label}</button>
        {/each}
      </div>
    {:else if !back.length}
      <p class="muted">Nothing to do here right now.</p>
    {/if}
    {#if back.length}
      <div class="row-flex wrap acts-row acts-back">
        <span class="sub">Go back:</span>
        {#each back as option (option.action)}
          <button class="btn ghost" type="button" onclick={() => act.open(offered!.key, option, offered!.question)}>{option.label}</button>
        {/each}
      </div>
    {/if}
    {#if waiting.length}
      <details class="acts-later">
        <summary class="sub">Not yet ({waiting.length})</summary>
        <ul class="acts-why">
          {#each waiting as option (option.action)}
            <li><button class="btn" type="button" disabled aria-describedby={`${uid}-${option.action}`}>{option.label}</button><span id={`${uid}-${option.action}`} class="muted">{option.why}</span></li>
          {/each}
        </ul>
      </details>
    {/if}
  </section>
{/if}
