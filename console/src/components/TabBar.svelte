<script lang="ts">
  // Phone menu: three pages, then "More" for the rest, which opens just above the bar.
  import { app } from '../lib/data/store.svelte';
  import { href } from '../lib/router';
  import { drop } from '../lib/motion';
  import Icon from './Icon.svelte';
  import { NAV } from './nav';

  const SHOWN = 3;
  const main = NAV.slice(0, SHOWN);
  const rest = NAV.slice(SHOWN);
  let open = $state(false);
  let host: HTMLElement | undefined = $state();

  const here = $derived(app.route.name);
  const inRest = $derived(rest.some((i) => i.route === here));
  const waiting = $derived(app.model.decisions.filter((d) => app.inView(d.scope)).length);

  // Any move to another page closes the menu.
  $effect(() => {
    void app.route;
    open = false;
  });

  function onWindow(e: Event) {
    if (open && host && e.target instanceof Node && !host.contains(e.target)) open = false;
  }
</script>

<svelte:window onpointerdown={onWindow} onkeydown={(e) => { if (open && e.key === 'Escape') open = false; }} />

<nav class="tabbar" aria-label="Main" bind:this={host}>
  {#each main as item (item.route)}
    <a href={href(item.route)} aria-current={here === item.route ? 'page' : undefined}><Icon name={item.icon} /><span>{item.label}</span>{#if item.route === 'decisions' && waiting}<span class="badge">{waiting}</span>{/if}</a>
  {/each}
  <button type="button" class="more" class:here={inRest} aria-expanded={open} aria-haspopup="menu" aria-controls="more-menu" onclick={() => (open = !open)}><Icon name="more" /><span>More</span></button>
  {#if open}
    <div class="more-menu" id="more-menu" role="menu" transition:drop={{ y: 12 }}>
      {#each rest as item (item.route)}
        <a role="menuitem" href={href(item.route)} aria-current={here === item.route ? 'page' : undefined}><Icon name={item.icon} /><span class="t"><b>{item.label}</b><small>{item.hint}</small></span></a>
      {/each}
    </div>
  {/if}
</nav>
