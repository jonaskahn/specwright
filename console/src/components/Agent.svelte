<script lang="ts">
  import { agentHue, agentMark } from '../lib/model';

  /** An agent (or "you") as a small square mark and, unless `bare`, its name. */
  let { who, dot = null, bare = false, size = 'sm' }: { who: string; dot?: 'live' | 'quiet' | null; bare?: boolean; size?: 'sm' | 'md' } = $props();
</script>

<span class="agent" title={bare ? who : undefined}>
  <span class="av {size} {who === 'you' ? 'you' : `ag-${agentHue(who)}`}" aria-hidden="true">{agentMark(who)}{#if dot}<i class="dot {dot}"></i>{/if}</span>
  {#if !bare}<b>{who}</b>{:else}<span class="sr-only">{who}</span>{/if}
</span>
