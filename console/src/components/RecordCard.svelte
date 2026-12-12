<script lang="ts">
  import { act } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import type { Rec } from '../lib/model';
  import { sheet } from '../lib/sheet.svelte';
  import { label } from '../lib/status';
  import { kindWords } from '../lib/vocabulary';
  import Icon from './Icon.svelte';
  import Ident from './Ident.svelte';

  let { r }: { r: Rec } = $props();
  const ICON: Record<string, string> = { q: 'help', dec: 'link', idea: 'flag', cr: 'edit' };
  const tone = $derived(r.open ? 'warn' : ['recorded', 'accepted', 'answered', 'applied', 'agreed'].includes(r.status ?? '') ? 'ok' : '');
</script>

<article class="c">
  <div class="c-top"><Ident id={r.id} /><span class="sub kind"><Icon name={ICON[r.kind] ?? 'records'} size="sm" />{kindWords(r.kind)}</span><span class="spacer"></span><span class="pill {tone}">{label(r.status)}{r.blocking && r.open ? ' · blocking' : ''}</span></div>
  <h3>{r.title}</h3>
  {#if r.affects.length}
    <div class="meta"><span>{r.kind === 'dec' ? 'Reaches' : 'Affects'}</span></div>
    <div class="row-flex wrap">{#each r.affects as a (a)}<Ident id={a} />{/each}</div>
  {/if}
  {#if r.kind === 'dec' && r.pendingIn.length}
    <div class="meta"><span>Not taken in yet by</span></div>
    <div class="row-flex wrap">{#each r.pendingIn as a (a)}<Ident id={a} />{/each}</div>
  {/if}
  {#if r.kind === 'idea'}
    <div class="meta"><span>{r.slices ?? 0} proposed slice{r.slices === 1 ? '' : 's'}</span>{#if !r.ready && r.agreement !== 'fresh'}<span>the brief is not complete yet: sw-craft is on it</span>{/if}</div>
  {/if}
  {#if act.edit && r.kind === 'idea' && r.ready && r.agreement !== 'fresh'}
    <div class="acts"><button class="btn sm primary" type="button" onclick={() => sheet.open(r.id, 'purpose-agree')}><Icon name="check" size="sm" />Read and agree</button><button class="btn sm plain" type="button" onclick={() => (app.peek = r.id)}><Icon name="info" size="sm" />Details</button></div>
  {:else if act.edit && r.kind === 'q' && r.open}
    <div class="acts"><button class="btn sm primary" type="button" onclick={() => sheet.open(r.id, 'q-answer')}><Icon name="edit" size="sm" />Answer</button><button class="btn sm plain" type="button" onclick={() => (app.peek = r.id)}><Icon name="info" size="sm" />Details</button></div>
  {:else if act.edit && r.kind === 'dec' && r.pendingIn.length}
    <div class="acts"><button class="btn sm" type="button" onclick={() => sheet.open(r.id, 'dec-apply')}><Icon name="check" size="sm" />Mark as taken in</button></div>
  {/if}
</article>
