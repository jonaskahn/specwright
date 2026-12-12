<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { href } from '../lib/router';
  import logo from '../assets/logo.svg';
  import Appearance from './Appearance.svelte';
  import Icon from './Icon.svelte';
  import LiveRun from './LiveRun.svelte';
  import { NAV } from './nav';

  const here = $derived(app.route.name === 'features' && app.route.param ? 'features' : app.route.name);
  const waiting = $derived(app.model.decisions.filter((d) => app.inView(d.scope)).length);

  // Only used on a small screen, where the sidebar is a drawer; on a wide one it never hides.
  function openSide() {
    app.menuOpen = true;
  }
</script>

<header class="topbar">
  <a class="brand" href={href('home')} aria-label="Specwright home"><img src={logo} alt="" /><span>Specwright</span></a>
  <button class="btn icon plain side-open" type="button" aria-label="Open the project menu" aria-controls="side" onclick={openSide}><Icon name="sidebar" /></button>
  <nav class="mnav" aria-label="Main">
    {#each NAV as item (item.route)}
      <a href={href(item.route)} aria-current={here === item.route ? 'page' : undefined}><Icon name={item.icon} /><span>{item.label}</span>{#if item.route === 'decisions' && waiting}<span class="badge">{waiting}</span>{/if}</a>
    {/each}
  </nav>
  <button class="search-btn" type="button" aria-label="Search" onclick={() => (app.paletteOpen = true)}><Icon name="search" /><span>Search</span><span class="kbd">⌘K</span></button>
  <LiveRun />
  <Appearance />
</header>
