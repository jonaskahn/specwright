<script lang="ts">
  // One action, in three steps: fill in, check (a dry run by the kit's own script), confirm.
  // Nothing is written before Confirm, and a refusal is the script's own words.
  import { act, missing, startFields, type Effect, type Fields, type Result } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import Icon from './Icon.svelte';

  type Step = 'form' | 'checking' | 'checked' | 'doing' | 'done';
  let dialog: HTMLDialogElement | undefined = $state();
  let step = $state<Step>('form');
  let fields = $state<Fields>({});
  let result = $state<Result | null>(null);
  let seen = '';

  const opened = $derived(act.opened);
  const option = $derived(opened?.option);
  const gaps = $derived(option ? missing(option, fields) : []);
  const effects = $derived((fields.effects as Effect[] | undefined) ?? []);

  $effect(() => {
    if (!dialog) return;
    if (opened && !dialog.open) {
      fields = startFields(opened.option, opened.question);
      result = null;
      step = 'form';
      dialog.showModal();
      if (!opened.option.fields.length) void check();
    } else if (!opened && dialog.open) dialog.close();
  });

  async function check() {
    if (!opened || gaps.length) return;
    step = 'checking';
    result = await act.check(opened.key, opened.option.action, $state.snapshot(fields));
    seen = result.seen ?? '';
    step = 'checked';
  }

  async function confirm() {
    if (!opened || !result?.ok) return;
    step = 'doing';
    result = await act.run(opened.key, opened.option.action, $state.snapshot(fields), seen);
    step = 'done';
    if (result.ok) void app.reload(true);
  }

  function back() {
    step = 'form';
    result = null;
  }

  function useOption(text: string) {
    fields.answer = text;
  }

  const shortKey = (k: string) => k.split(':').pop() ?? k;
</script>

<dialog class="act-dialog" bind:this={dialog} aria-labelledby="act-title" onclose={() => act.close()}>
  {#if opened && option}
    <header class="act-head">
      <div>
        <p class="sub mono">{opened.key}</p>
        <h2 id="act-title">{option.label}</h2>
      </div>
      <button class="btn icon-only ghost" type="button" aria-label="Close the dialog" onclick={() => act.close()}><Icon name="close" /></button>
    </header>
    {#if option.note}<p class="muted act-note">{option.note}</p>{/if}

    {#if step === 'form'}
      <form class="act-form stack-sm" onsubmit={(e) => { e.preventDefault(); void check(); }}>
        {#if opened.question?.title}<p class="act-q"><strong>{opened.question.title}</strong></p>{/if}
        {#each option.fields as f (f.name)}
          {#if f.kind === 'effects'}
            <fieldset class="act-effects">
              <legend>{f.label}</legend>
              {#if f.hint}<p class="sub">{f.hint}</p>{/if}
              {#each effects as e, i (e.feature)}
                <div class="act-effect stack-sm">
                  <span class="mono">{shortKey(e.feature)}</span>
                  <div class="seg" role="radiogroup" aria-label={`Change in ${e.feature}`}>
                    <button type="button" role="radio" aria-checked={e.change === 'none'} onclick={() => ((fields.effects as Effect[])[i].change = 'none')}>No wording change</button>
                    <button type="button" role="radio" aria-checked={e.change === 'amend'} onclick={() => ((fields.effects as Effect[])[i].change = 'amend')}>Change the wording</button>
                  </div>
                  {#if e.change === 'amend'}
                    <label class="act-field">Current text, exactly as in the story<textarea rows="2" bind:value={(fields.effects as Effect[])[i].current}></textarea></label>
                    <label class="act-field">New text<textarea rows="2" bind:value={(fields.effects as Effect[])[i].proposed}></textarea></label>
                  {/if}
                </div>
              {:else}
                <p class="muted">The question names no feature.</p>
              {/each}
            </fieldset>
          {:else if f.kind === 'choice'}
            <label class="act-field">{f.label}{f.required ? '' : ' (optional)'}
              <select bind:value={fields[f.name]}>
                {#each f.choices as c (c)}<option value={c}>{c === '' ? 'none' : f.name === 'to' ? shortKey(c) : c.replace(/-/g, ' ')}</option>{/each}
              </select>
            </label>
          {:else}
            {#if f.name === 'answer' && opened.question?.options.length}
              <div class="row-flex wrap" role="group" aria-label="Options">
                {#each opened.question.options as o (o)}<button class="chip-btn" type="button" aria-pressed={fields.answer === o} onclick={() => useOption(o)}>{o}</button>{/each}
              </div>
            {/if}
            {#if !(option.action === 'task-status' && f.name === 'reason' && fields.state !== 'blocked')}
              <label class="act-field">{f.label}{f.required ? '' : ' (optional)'}
                {#if f.kind === 'long'}<textarea rows="3" bind:value={fields[f.name]}></textarea>{:else}<input type="text" bind:value={fields[f.name]} />{/if}
              </label>
              {#if f.hint}<p class="sub">{f.hint}</p>{/if}
            {/if}
          {/if}
        {/each}
        {#if gaps.length}<ul class="act-gaps sub">{#each gaps as g (g)}<li>{g}</li>{/each}</ul>{/if}
        <div class="row-flex act-buttons">
          <button class="btn" type="button" onclick={() => act.close()}>Cancel</button>
          <button class="btn primary" type="submit" disabled={gaps.length > 0}>Check</button>
        </div>
      </form>
    {:else if step === 'checking' || step === 'doing'}
      <div class="stack-sm" aria-busy="true"><p>{step === 'checking' ? 'Checking with the kit…' : 'Writing…'}</p><div class="skeleton"></div></div>
    {:else if result}
      <div class="banner {result.ok ? (step === 'done' ? 'ok' : 'info') : 'danger'}" role={result.ok ? 'status' : 'alert'}>
        <Icon name={result.ok ? (step === 'done' ? 'quality' : 'eye') : 'warn'} />
        <div>
          <p><strong>{result.ok ? (step === 'done' ? 'Done.' : 'This will:') : step === 'done' ? 'Not written.' : 'Not allowed now.'}</strong></p>
          {#each result.said as line, n (n)}<p class="act-said">{line}</p>{/each}
        </div>
      </div>
      {#if result.changed?.length}
        <p class="sub">{step === 'done' ? 'Files changed' : 'Files it changes'}</p>
        <ul class="act-files mono">{#each result.changed as c (c)}<li>{c}</li>{/each}</ul>
      {/if}
      <div class="row-flex act-buttons">
        {#if step === 'checked' && result.ok}
          <button class="btn" type="button" onclick={back}>Back</button>
          <button class="btn primary" type="button" onclick={confirm}>Confirm</button>
        {:else if step === 'checked' || (step === 'done' && !result.ok)}
          {#if option.fields.length}<button class="btn" type="button" onclick={back}>Back</button>{/if}
          <button class="btn" type="button" onclick={() => act.close()}>Close</button>
        {:else}
          <button class="btn primary" type="button" onclick={() => act.close()}>Close</button>
        {/if}
      </div>
    {/if}
  {/if}
</dialog>
