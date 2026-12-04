<script lang="ts">
  // One labelled progress line: "Stories accepted 2 of 3".
  let { label, n, total, tone = 'ok' }: { label: string; n: number; total: number; tone?: 'ok' | 'accent' } = $props();
  const pct = $derived(total ? Math.round((n / total) * 100) : 0);
</script>

<div class="meter" role="img" aria-label={`${label}: ${n} of ${total}`}>
  <span class="meter-l">{label}</span>
  <span class="meter-bar {tone}" aria-hidden="true"><i style:--w={`${pct}%`}></i></span>
  <span class="meter-n num">{n}<span class="muted">&nbsp;/&nbsp;{total}</span></span>
</div>
