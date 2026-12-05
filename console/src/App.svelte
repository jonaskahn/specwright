<script lang="ts">
  import ActDialog from './components/ActDialog.svelte';
  import Icon from './components/Icon.svelte';
  import PreviewPanel from './components/PreviewPanel.svelte';
  import Palette from './components/Palette.svelte';
  import Sidebar from './components/Sidebar.svelte';
  import Topbar from './components/Topbar.svelte';
  import { app } from './lib/data/store.svelte';
  import { preview } from './lib/preview.svelte';
  import { MOVED } from './components/nav';
  import { href } from './lib/router';
  import Board from './routes/Board.svelte';
  import FeatureDetail from './routes/FeatureDetail.svelte';
  import Features from './routes/Features.svelte';
  import Group from './routes/Group.svelte';
  import Overview from './routes/Overview.svelte';
  import Records from './routes/Records.svelte';

  const name = $derived(app.route.name);
  const phase = $derived(app.loaded.status);
  const fromDisk = location.protocol === 'file:';

  // The graph, quality and task pages are gone. An old link to one of them lands on the page that
  // took over; a link to one item in the graph opens that item's own page.
  $effect(() => {
    if (!(name in MOVED)) return;
    const key = app.route.param;
    const feature = key && app.loaded.status === 'ready' ? app.features.find((f) => f.id === key) : null;
    if (key && app.loaded.status !== 'ready') return;
    location.replace(feature ? href('features', feature.id) : href(MOVED[name]));
  });

  $effect(() => {
    if (phase === 'ready') {
      preview.forget();
      void preview.probe();
    }
  });
</script>

<a class="skip" href="#main">Skip to content</a>
<div class="frame" class:folded={app.prefs.folded} class:docked={app.prefs.previewPinned && !!preview.current} style:--preview-w={app.prefs.previewWidth ? `${app.prefs.previewWidth}px` : '50vw'}>
  <Sidebar />
  <div class="stage">
    <Topbar />
    <main class="page" id="main">
      {#if fromDisk}
        <div class="banner danger"><Icon name="warn" /><div><p><strong>This page was opened from disk.</strong> Browsers block its scripts there.</p><p>Run <code>view.py serve</code> (sw-view prints the command) and open the address it shows.</p></div></div>
      {:else if phase === 'loading'}
        <div class="stack-sm" aria-busy="true" aria-label="Loading"><div class="skeleton" style:inline-size="30%" style:block-size="2rem"></div><div class="skeleton" style:block-size="6rem"></div><div class="skeleton" style:block-size="14rem"></div></div>
      {:else if phase !== 'ready'}
        <div class="empty" role="alert">
          <h3>{phase === 'outofsync' ? 'The console and the data are out of sync' : phase === 'nodata' ? 'No data yet' : 'Something went wrong'}</h3>
          <p class="muted">{app.loaded.message}</p>
          <button class="btn primary" type="button" onclick={() => app.reload()}>Reload</button>
        </div>
      {:else if name === 'overview'}<Overview />
      {:else if name === 'features'}{#if app.route.param}<FeatureDetail id={app.route.param} />{:else}<Features />{/if}
      {:else if name === 'groups' && app.route.param}<Group id={app.route.param} />
      {:else if name === 'board'}<Board />
      {:else if name === 'records'}<Records />
      {:else if name in MOVED}<div class="skeleton" style:block-size="6rem"></div>
      {:else}
        <div class="empty"><h3>Nothing here</h3><a class="btn" href={href('overview')}>Back to Home</a></div>
      {/if}
    </main>
  </div>
  <PreviewPanel />
</div>
<nav class="dock" aria-label="Primary">
  <a href={href('overview')} aria-current={name === 'overview' ? 'page' : undefined}><Icon name="overview" />Home</a>
  <a href={href('board')} aria-current={name === 'board' ? 'page' : undefined}><Icon name="board" />Work</a>
  <a href={href('features')} aria-current={name === 'features' ? 'page' : undefined}><Icon name="features" />Features</a>
  <button type="button" onclick={() => (app.menuOpen = true)}><Icon name="menu" />Menu</button>
</nav>
<Palette />
<ActDialog />
