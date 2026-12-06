<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';
  import { NAV } from './nav';

  const here = $derived(app.route.name);
  const waiting = $derived(app.model.decisions.filter((d) => app.inView(d.scope)).length);
</script>

<nav class="tabbar" aria-label="Main">
  {#each NAV as item (item.route)}
    <a href={href(item.route)} aria-current={here === item.route ? 'page' : undefined}><Icon name={item.icon} /><span>{item.label}</span>{#if item.route === 'decisions' && waiting}<span class="badge">{waiting}</span>{/if}</a>
  {/each}
</nav>
