<script lang="ts">
  import Icon from './components/Icon.svelte';
  import { MOVED } from './components/nav';
  import Palette from './components/Palette.svelte';
  import Peek from './components/Peek.svelte';
  import PreviewPanel from './components/PreviewPanel.svelte';
  import Sheet from './components/Sheet.svelte';
  import Sidebar from './components/Sidebar.svelte';
  import TabBar from './components/TabBar.svelte';
  import Topbar from './components/Topbar.svelte';
  import { app } from './lib/data/store.svelte';
  import { preview } from './lib/preview.svelte';
  import { arrive } from './lib/motion';
  import { href } from './lib/router';
  import Decisions from './routes/Decisions.svelte';
  import Feature from './routes/Feature.svelte';
  import Features from './routes/Features.svelte';
  import Home from './routes/Home.svelte';
  import Records from './routes/Records.svelte';
  import Trace from './routes/Trace.svelte';
  import Work from './routes/Work.svelte';

  const name = $derived(app.route.name);
  const phase = $derived(app.loaded.status);
  const fromDisk = location.protocol === 'file:';
  let scrollY = $state(0);

  // Old addresses land on the page that took over: #/overview, #/board, #/groups/REF:general …
  $effect(() => {
    if (!(name in MOVED)) return;
    const param = app.route.param;
    if (name === 'graph' && param) location.replace(href('features', param));
    else if (name === 'groups' && param) location.replace(href('work', param.split(':').pop()));
    else location.replace(href(MOVED[name]));
  });

  $effect(() => {
    if (phase === 'ready') {
      preview.forget();
      void preview.probe();
    }
  });
</script>

<svelte:window bind:scrollY />

<a class="skip" href="#main">Skip to content</a>
<div class="app" class:folded={app.prefs.folded} class:drawer={app.menuOpen} class:scrolled={scrollY > 8} class:docked={app.prefs.previewPinned && !!preview.current} style:--preview-w={app.prefs.previewWidth ? `${app.prefs.previewWidth}px` : '50vw'}>
  <Topbar />
  <div class="body">
    <Sidebar />
    <main class="page" id="main">
      {#key `${phase}|${name}|${app.route.param ?? ''}`}
      <div class="route" in:arrive>
      {#if fromDisk}
        <div class="banner danger"><Icon name="warn" /><div><p><strong>This page was opened from disk.</strong> Browsers block its scripts there.</p><p>Run <code>view.py serve</code> (sw-view prints the command) and open the address it shows.</p></div></div>
      {:else if phase === 'loading'}
        <div class="stack" aria-busy="true" aria-label="Loading"><div class="skeleton" style:inline-size="30%" style:block-size="2rem"></div><div class="skeleton" style:block-size="8rem"></div><div class="skeleton" style:block-size="14rem"></div></div>
      {:else if phase !== 'ready'}
        <div class="empty" role="alert">
          <h3>{phase === 'outofsync' ? 'The console and the data are out of sync' : phase === 'nodata' ? 'No data yet' : 'Something went wrong'}</h3>
          <p class="muted">{app.loaded.message}</p>
          <button class="btn primary" type="button" onclick={() => app.reload()}>Reload</button>
        </div>
      {:else if name === 'home'}<Home />
      {:else if name === 'decisions'}<Decisions />
      {:else if name === 'work'}<Work />
      {:else if name === 'features'}{#if app.route.param}{#key app.route.param}<Feature id={app.route.param} />{/key}{:else}<Features />{/if}
      {:else if name === 'records'}<Records />
      {:else if name === 'trace'}<Trace />
      {:else if name in MOVED}<div class="skeleton" style:block-size="6rem"></div>
      {:else}
        <div class="empty"><h3>Nothing here</h3><a class="btn" href={href('home')}>Back to Home</a></div>
      {/if}
      </div>
      {/key}
    </main>
  </div>
  <button class="side-scrim" type="button" aria-label="Close the project menu" tabindex="-1" onclick={() => (app.menuOpen = false)}></button>
  <TabBar />
</div>
<Peek />
<PreviewPanel />
<Sheet />
<Palette />
<div class="toast" class:on={!!app.toast} role="status" aria-live="polite">{app.toast}</div>
