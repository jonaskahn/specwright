<script lang="ts">
  const paths: Record<string, string> = {
    overview: 'M3 3h7v7H3zM14 3h7v7h-7zM14 14h7v7h-7zM3 14h7v7H3z',
    features: 'M5 4h14v16H5zM9 9h6M9 13h6M9 17h3',
    tasks: 'M9 6h12M9 12h12M9 18h12M3 6l1.5 1.5L7 5M3 12l1.5 1.5L7 11M3 18l1.5 1.5L7 17',
    board: 'M4 4h5v16H4zM10 4h5v10h-5zM16 4h4v13h-4z',
    tree: 'M12 3v6M12 9H6v4M12 9h6v4M6 13v4M18 13v4M4 21h4M16 21h4',
    graph: 'M6 6a2 2 0 1 0 0 .01M18 6a2 2 0 1 0 0 .01M12 18a2 2 0 1 0 0 .01M8 7l3 9M16 7l-3 9M8 6h8',
    query: 'M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM20 20l-4-4',
    records: 'M5 4h14v16H5zM9 8h6M9 12h6M9 16h4',
    quality: 'M12 3l8 3v6c0 5-3.5 8-8 9-4.5-1-8-4-8-9V6zM9 12l2 2 4-4',
    refresh: 'M3 12a9 9 0 0 1 15.5-6.2L21 8M21 3v5h-5M21 12a9 9 0 0 1-15.5 6.2L3 16M3 21v-5h5',
    appearance: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 3v18',
    fold: 'M3 4h18v16H3zM9 4v16',
    menu: 'M4 7h16M4 12h16M4 17h16',
    close: 'M6 6l12 12M18 6L6 18',
    chevron: 'M9 6l6 6-6 6',
    eye: 'M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z',
    warn: 'M12 3l10 18H2zM12 10v5M12 18v.01',
    copy: 'M8 8h12v12H8zM16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3',
    help: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.6.3-1 .8-1 1.5v.2M12 17v.01',
    lintfail: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM9 9l6 6M15 9l-6 6',
    gap: 'M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 8v8M8 12h8',
    foldup: 'M7 5l5 5 5-5M7 19l5-5 5 5',
    unfold: 'M7 15l5 5 5-5M7 9l5-5 5 5',
    home: 'M4 11 12 4l8 7v8a1 1 0 0 1-1 1h-4v-6h-6v6H5a1 1 0 0 1-1-1z',
    inbox: 'M4 13 6.5 5h11L20 13v6H4zM4 13h5l1 2h4l1-2h5',
    trace: 'M3 4h5v16H3zM10 4h5v16h-5zM17 8h4M17 12h4M17 16h4',
    search: 'M11 5a6 6 0 1 0 0 12 6 6 0 0 0 0-12zM20 20l-4.5-4.5',
    moon: 'M20 14A8 8 0 1 1 10 4a6.5 6.5 0 0 0 10 10z',
    sidebar: 'M3 4h18v16H3zM9 4v16',
    stack: 'M12 4l9 5-9 5-9-5zM3 14l9 5 9-5',
    left: 'M15 6l-6 6 6 6',
    file: 'M6 3h9l4 4v14H6zM14 3v5h5',
  };
  let { name, size = '' }: { name: string; size?: string } = $props();
</script>

<svg class="icon {size}" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d={paths[name] ?? paths.overview} /></svg>
