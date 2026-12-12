<script lang="ts">
  import { act } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import { age, DECISION_ICON, DECISION_WORD, type Decision } from '../lib/model';
  import { sheet } from '../lib/sheet.svelte';
  import Icon from './Icon.svelte';
  import Ident from './Ident.svelte';
  import Mk from './Mk.svelte';

  let { d }: { d: Decision } = $props();
</script>

<article class="c" class:need={!d.first}>
  <div class="c-top"><Ident id={d.id} /><span class="spacer"></span>{#if d.blocking}<span class="pill bad"><Mk kind="block" />Blocking</span>{/if}</div>
  <div class="sub strong kind"><Icon name={DECISION_ICON[d.kind]} size="sm" />{DECISION_WORD[d.kind]}</div>
  <h3>{d.title}</h3>
  <div class="meta">
    <span>Holds back {d.frees} feature{d.frees > 1 ? 's' : ''}</span>
    {#if d.since}<span>Waiting since {age(d.since, app.today)}</span>{/if}
    {#if d.group}<span>{d.group}</span>{/if}
  </div>
  {#if d.first}<div class="sub"><Mk kind="block" /> First: {#if d.first.id}<Ident id={d.first.id} /><span aria-hidden="true">&nbsp;—&nbsp;</span>{/if}{d.first.text}</div>{/if}
  <div class="acts">
    {#if d.action && act.edit}
      <button class="btn sm" class:primary={!d.first} type="button" onclick={() => sheet.open(d.id, d.action!)}><Icon name="check" size="sm" />{d.verb}</button>
    {:else if !d.action && d.ask}
      <button class="btn sm" type="button" onclick={() => app.ask(d.ask!)}><Icon name="copy" size="sm" />Copy request for the agent</button>
    {/if}
    <button class="btn sm plain" type="button" onclick={() => (app.peek = d.id)}><Icon name="info" size="sm" />Details</button>
  </div>
</article>
