<script lang="ts">
  import { act } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import type { Rec } from '../lib/model';
  import { sheet } from '../lib/sheet.svelte';
  import { label } from '../lib/status';
  import { kindWords } from '../lib/vocabulary';
  import Ident from './Ident.svelte';

  let { r }: { r: Rec } = $props();
  const tone = $derived(r.open ? 'warn' : ['recorded', 'accepted', 'answered', 'applied'].includes(r.status ?? '') ? 'ok' : '');
</script>

<article class="c">
  <div class="c-top"><Ident id={r.id} /><span class="sub">{kindWords(r.kind)}</span><span class="spacer"></span><span class="pill {tone}">{label(r.status)}{r.blocking && r.open ? ' · blocking' : ''}</span></div>
  <h3>{r.title}</h3>
  {#if r.affects.length}
    <div class="meta"><span>{r.kind === 'dec' ? 'Reaches' : 'Affects'}</span></div>
    <div class="row-flex wrap">{#each r.affects as a (a)}<Ident id={a} />{/each}</div>
  {/if}
  {#if act.edit && r.kind === 'q' && r.open}
    <div class="acts"><button class="btn sm primary" type="button" onclick={() => sheet.open(r.id, 'q-answer')}>Answer</button><button class="btn sm plain" type="button" onclick={() => (app.peek = r.id)}>Details</button></div>
  {:else if act.edit && r.kind === 'dec'}
    <div class="acts"><button class="btn sm" type="button" onclick={() => sheet.open(r.id, 'dec-apply')}>Apply to a feature</button></div>
  {/if}
</article>
