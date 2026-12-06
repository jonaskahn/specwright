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

  function toggleSide() {
    if (matchMedia('(max-width: 900px)').matches) app.menuOpen = !app.menuOpen;
    else app.setPref('folded', !app.prefs.folded);
  }
</script>

<header class="topbar">
  <button class="btn icon plain" type="button" aria-label="Show or hide the project menu" aria-controls="side" onclick={toggleSide}><Icon name="sidebar" /></button>
  <a class="brand" href={href('home')}>Specwright</a>
  <nav class="mnav" aria-label="Main">
    {#each NAV as item (item.route)}
      <a href={href(item.route)} aria-current={here === item.route ? 'page' : undefined}><Icon name={item.icon} /><span>{item.label}</span>{#if item.route === 'decisions' && waiting}<span class="badge">{waiting}</span>{/if}</a>
    {/each}
  </nav>
  <button class="search-btn" type="button" aria-label="Search" onclick={() => (app.paletteOpen = true)}><Icon name="search" /><span>Search</span><span class="kbd">⌘K</span></button>
  <LiveRun />
  <Appearance />
  <a class="brandmark" href={href('home')} aria-label="Specwright home"><img src={logo} alt="" /></a>
</header>
