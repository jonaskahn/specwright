<script lang="ts">
  import { app } from '../lib/data/store.svelte';
  import { href } from '../lib/router';
  import logo from '../assets/logo.svg';
  import Appearance from './Appearance.svelte';
  import Icon from './Icon.svelte';
  import LiveRun from './LiveRun.svelte';
  import Scope from './Scope.svelte';
</script>

<header class="topbar">
  <a class="brand" href={href('home')} aria-label="Specwright home"><img src={logo} alt="" /><span>Specwright</span></a>
  <Scope />
  <span class="spacer"></span>
  <LiveRun />
  <button class="search-btn" type="button" aria-label="Search" onclick={() => (app.paletteOpen = true)}><Icon name="search" /><span>Search</span><span class="kbd">⌘K</span></button>
  <Appearance />
</header>
