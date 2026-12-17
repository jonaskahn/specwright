<script lang="ts">
  // A mind map on a canvas: drag to pan, pinch or Ctrl + scroll to zoom, fit to frame, full screen.
  // The map refits whenever the canvas changes size, measured by a ResizeObserver, so entering or
  // leaving full screen and any change of window or sidebar width recentre it.
  import { fit, isDrag, panBy, resized, wheelFactor, zoomAt, ZOOM, type View } from '../lib/canvas';
  import { app } from '../lib/data/store.svelte';
  import { defaultCollapsed, layout, toggle, type MapNode, type Open } from '../lib/mindmap';
  import { preview } from '../lib/preview.svelte';
  import { forFile, inProject } from '../lib/preview-target';
  import { href } from '../lib/router';
  import Icon from './Icon.svelte';
  import Mk from './Mk.svelte';

  let { root, label, tall = false }: { root: MapNode; label: string; tall?: boolean } = $props();

  let collapsed = $state(new Set<string>());
  let seeded = '';
  $effect.pre(() => {
    if (root.id === seeded) return;
    seeded = root.id;
    collapsed = defaultCollapsed(root);
  });
  const map = $derived(layout(root, collapsed));

  let frame: HTMLElement | undefined = $state();
  let stage: HTMLElement | undefined = $state();
  let view = $state<View>({ x: 0, y: 0, k: 1 });
  let size: { width: number; height: number } | null = null;
  let native = $state(false);
  let wide = $state(false);
  const full = $derived(native || wide);

  // Refit on every change of the canvas size, read when it happens rather than when a button is pressed.
  $effect(() => {
    if (!stage) return;
    const watch = new ResizeObserver((entries) => {
      const box = entries[entries.length - 1].contentRect;
      const next = { width: box.width, height: box.height };
      if (!resized(size, next)) return;
      size = next;
      view = fit(map, next);
    });
    watch.observe(stage);
    return () => watch.disconnect();
  });

  $effect(() => {
    const changed = () => (native = !!frame && document.fullscreenElement === frame);
    document.addEventListener('fullscreenchange', changed);
    return () => document.removeEventListener('fullscreenchange', changed);
  });

  // Ctrl + scroll and a trackpad pinch (which browsers send as Ctrl + wheel) zoom; plain scroll scrolls the page.
  $effect(() => {
    if (!stage) return;
    const el = stage;
    const wheel = (e: WheelEvent) => {
      if (!e.ctrlKey && !e.metaKey) return;
      e.preventDefault();
      const r = el.getBoundingClientRect();
      view = zoomAt(view, wheelFactor(e.deltaY), e.clientX - r.left, e.clientY - r.top);
    };
    // Safari reports a trackpad pinch as gesture events.
    let gestureFrom = 1;
    const gStart = (e: Event) => {
      e.preventDefault();
      gestureFrom = 1;
    };
    const gChange = (e: Event) => {
      e.preventDefault();
      const g = e as Event & { scale: number; clientX: number; clientY: number };
      const r = el.getBoundingClientRect();
      view = zoomAt(view, g.scale / gestureFrom, g.clientX - r.left, g.clientY - r.top);
      gestureFrom = g.scale;
    };
    el.addEventListener('wheel', wheel, { passive: false });
    el.addEventListener('gesturestart', gStart);
    el.addEventListener('gesturechange', gChange);
    return () => {
      el.removeEventListener('wheel', wheel);
      el.removeEventListener('gesturestart', gStart);
      el.removeEventListener('gesturechange', gChange);
    };
  });

  // Pointers: one drags the map, two pinch. A press that moved is a drag and opens nothing.
  const pointers = new Map<number, { x: number; y: number }>();
  let press: { id: number; x: number; y: number; from: View; moved: boolean } | null = null;
  let pinch: { dist: number; mid: { x: number; y: number }; from: View } | null = null;
  let dragged = false;
  let dragging = $state(false);

  const spread = () => {
    const [a, b] = [...pointers.values()];
    const r = stage!.getBoundingClientRect();
    return { dist: Math.hypot(a.x - b.x, a.y - b.y) || 1, mid: { x: (a.x + b.x) / 2 - r.left, y: (a.y + b.y) / 2 - r.top } };
  };

  function down(e: PointerEvent) {
    if (e.pointerType === 'mouse' && e.button !== 0) return;
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    dragged = false;
    if (pointers.size === 2) {
      const s = spread();
      pinch = { ...s, from: view };
      press = null;
    } else if (pointers.size === 1) press = { id: e.pointerId, x: e.clientX, y: e.clientY, from: view, moved: false };
  }

  function moved(e: PointerEvent) {
    if (!pointers.has(e.pointerId)) return;
    pointers.set(e.pointerId, { x: e.clientX, y: e.clientY });
    if (pinch && pointers.size >= 2) {
      const s = spread();
      const zoomed = zoomAt(pinch.from, s.dist / pinch.dist, pinch.mid.x, pinch.mid.y);
      view = panBy(zoomed, s.mid.x - pinch.mid.x, s.mid.y - pinch.mid.y);
      dragged = true;
      return;
    }
    if (!press || press.id !== e.pointerId) return;
    const dx = e.clientX - press.x;
    const dy = e.clientY - press.y;
    if (!press.moved) {
      if (!isDrag(dx, dy)) return;
      press.moved = true;
      dragging = true;
      stage?.setPointerCapture(e.pointerId);
    }
    view = panBy(press.from, dx, dy);
  }

  function up(e: PointerEvent) {
    pointers.delete(e.pointerId);
    if (press?.id === e.pointerId) dragged = press.moved;
    if (pointers.size < 2) pinch = null;
    if (!pointers.size) {
      press = null;
      dragging = false;
    }
  }

  function swallow(e: MouseEvent) {
    if (!dragged) return;
    dragged = false;
    e.stopPropagation();
    e.preventDefault();
  }

  function zoom(factor: number) {
    if (!size) return;
    view = zoomAt(view, factor, size.width / 2, size.height / 2);
  }

  function refit() {
    if (size) view = fit(map, size);
  }

  async function fullscreen() {
    if (document.fullscreenElement) {
      await document.exitFullscreen().catch(() => {});
      return;
    }
    if (wide) {
      wide = false;
      return;
    }
    if (frame && document.fullscreenEnabled) {
      try {
        await frame.requestFullscreen();
        return;
      } catch {
        /* refused: fill the window instead */
      }
    }
    wide = true;
  }

  function key(e: KeyboardEvent) {
    if (e.key === 'Escape' && wide) wide = false;
  }

  /** Leaves full screen first, so the details drawer or the preview shows over the page. */
  async function open(target: Open) {
    if (document.fullscreenElement) await document.exitFullscreen().catch(() => {});
    wide = false;
    if (target.to === 'item') {
      if (app.model.byId.has(target.key)) app.peek = target.key;
      else preview.openKey(target.key);
    } else if (target.to === 'file') preview.openKey(target.key);
    else if (target.to === 'path') preview.open(forFile(target.scope, inProject(target.scope, target.path) ?? target.path, 1, target.title));
    else {
      if (app.scope === '*' && app.model.projects.length > 1) app.setScope(target.scope);
      location.hash = href('work', target.name);
    }
  }

  function press1(n: MapNode) {
    if (n.open) void open(n.open);
    else if (n.children.length) collapsed = toggle(collapsed, n.id);
  }
</script>

<svelte:window onkeydown={key} />

<div class="mm" class:tall class:full class:wide bind:this={frame} role="group" aria-label={label}>
  <div class="mm-bar">
    <span class="sub">Drag to move · pinch or Ctrl + scroll to zoom</span>
    <span class="spacer"></span>
    <button class="btn icon-only ghost" type="button" aria-label="Zoom out" title="Zoom out" disabled={view.k <= ZOOM.min} onclick={() => zoom(1 / ZOOM.step)}><Icon name="minus" /></button>
    <button class="btn icon-only ghost" type="button" aria-label="Zoom in" title="Zoom in" disabled={view.k >= ZOOM.max} onclick={() => zoom(ZOOM.step)}><Icon name="plus" /></button>
    <button class="btn sm" type="button" onclick={refit}><Icon name="fit" size="sm" />Fit to frame</button>
    <button class="btn sm" type="button" aria-pressed={full} onclick={fullscreen}><Icon name={full ? 'shrink' : 'expand'} size="sm" />{full ? 'Leave full screen' : 'Full screen'}</button>
  </div>
  <div class="mm-stage" class:dragging bind:this={stage} onpointerdown={down} onpointermove={moved} onpointerup={up} onpointercancel={up} onclickcapture={swallow} role="presentation">
    <div class="mm-world" style:width={`${map.width}px`} style:height={`${map.height}px`} style:transform={`translate(${view.x}px, ${view.y}px) scale(${view.k})`}>
      <svg class="mm-links" width={map.width} height={map.height} viewBox={`0 0 ${map.width} ${map.height}`} aria-hidden="true">
        {#each map.links as l (l.to)}<path d={l.d} />{/each}
      </svg>
      {#each map.placed as p (p.node.id)}
        <div class="mm-node d{Math.min(p.depth, 2)} {p.side ?? 'root'}" class:folded={p.folded} style:left={`${p.x}px`} style:top={`${p.y}px`} style:width={`${p.w}px`} style:height={`${p.h}px`}>
          <button class="mm-open" type="button" title={p.node.label} disabled={!p.node.open && !p.node.children.length} onclick={() => press1(p.node)}>
            <span class="mm-label">{#if p.node.mood}<Mk kind={p.node.mood} />{/if}<span>{p.node.label}</span></span>
            {#if p.node.sub || p.node.tag}<span class="mm-sub"><span>{p.node.sub ?? ''}</span>{#if p.node.tag}<span class="mm-tag" class:now={p.node.tag === 'Working now'}>{p.node.tag}</span>{/if}</span>{/if}
          </button>
          {#if p.depth > 0 && p.node.children.length}
            <button class="mm-fold" type="button" aria-expanded={!p.folded} aria-label={`${p.folded ? 'Open' : 'Fold'} ${p.node.label}`} title={p.folded ? `Show ${p.hidden} more` : 'Fold'} onclick={() => (collapsed = toggle(collapsed, p.node.id))}>{p.folded ? `+${p.hidden}` : '−'}</button>
          {/if}
        </div>
      {/each}
    </div>
  </div>
</div>
