<script lang="ts">
  // What the person may do to a feature, as the server offers it: the next step first.
  import { act, type Options } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import { sheet } from '../lib/sheet.svelte';
  import Icon from './Icon.svelte';

  let { id, fallback }: { id: string; fallback: string } = $props();
  let offered = $state<Options | null>(null);

  $effect(() => {
    const key = id;
    void act.version;
    void app.loaded;
    if (!act.edit) {
      offered = null;
      return;
    }
    let live = true;
    void act.options(key).then((o) => {
      if (live) offered = o;
    });
    return () => {
      live = false;
    };
  });

  const ready = $derived(offered?.actions.filter((a) => a.enabled) ?? []);
  const forward = $derived(ready.filter((a) => a.step !== 'back'));
  const back = $derived(ready.filter((a) => a.step === 'back'));
  const later = $derived(offered?.actions.filter((a) => !a.enabled) ?? []);
</script>

<div class="card" class:nextstep={forward.length > 0}>
  <h3><Icon name="arrow" />Next step</h3>
  {#if forward.length || back.length}
    <div class="row-flex wrap">
      {#each forward as a, i (a.action)}<button class="btn" class:primary={i === 0} type="button" onclick={() => sheet.open(id, a.action)}>{a.label}</button>{/each}
      {#each back as a (a.action)}<button class="btn plain" type="button" onclick={() => sheet.open(id, a.action)}>{a.label}</button>{/each}
    </div>
  {:else}
    <p class="sub">{fallback}</p>
  {/if}
  {#if later.length}
    <details class="more-f mt4"><summary>Not yet ({later.length})</summary><ul class="stack-sm mt4">{#each later as a (a.action)}<li class="sub"><b>{a.label}</b>: {a.why}</li>{/each}</ul></details>
  {/if}
</div>
