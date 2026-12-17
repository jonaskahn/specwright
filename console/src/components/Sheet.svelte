<script lang="ts">
  // One action, in three steps: fill in, check (the kit's script on a throwaway copy), confirm.
  // Suggestions come only from real data: the options sw-craft wrote when it asked, the open
  // questions and waits of the task's feature. A refusal is the script's own words.
  import { act, missing, startFields, type ActOption, type Effect, type Fields, type Options, type Result } from '../lib/act.svelte';
  import { app } from '../lib/data/store.svelte';
  import { drop, soft } from '../lib/motion';
  import type { Feature, Task } from '../lib/model';
  import { preview } from '../lib/preview.svelte';
  import { sheet } from '../lib/sheet.svelte';
  import Icon from './Icon.svelte';
  import Ident from './Ident.svelte';

  type Step = 'loading' | 'form' | 'checking' | 'checked' | 'doing' | 'done' | 'none';
  let step = $state<Step>('loading');
  let offered = $state<Options | null>(null);
  let option = $state<ActOption | null>(null);
  let fields = $state<Fields>({});
  let result = $state<Result | null>(null);
  let picked = $state('');
  let seen = '';
  let box: HTMLElement | undefined = $state();

  const key = $derived(sheet.key);
  const question = $derived(offered?.question);
  const gaps = $derived(option ? missing(option, fields) : []);
  const effects = $derived((fields.effects as Effect[] | undefined) ?? []);
  const shown = (name: string) => option?.fields.some((f) => f.name === name) ?? false;
  const who = $derived(option?.fields.filter((f) => ['role', 'name', 'evidence_kind', 'evidence'].includes(f.name)) ?? []);
  const plainFields = $derived(option?.fields.filter((f) => !['answer', 'effects', 'state', 'reason', 'role', 'name', 'evidence_kind', 'evidence', 'hash'].includes(f.name)) ?? []);

  /** Options as written, with the suggested one marked: by its letter, or as its own line. */
  const choices = $derived.by(() => {
    const opts = (question?.options ?? []).map((text, i) => ({ text, rec: question?.suggested === String.fromCharCode(65 + i), why: '' }));
    const s = question?.suggested;
    if (s && s.length > 1 && !opts.some((o) => o.text === s)) opts.push({ text: s, rec: true, why: '' });
    for (const o of opts) if (o.rec) o.why = question?.suggestedWhy ?? '';
    return opts;
  });

  /** For a blocked task: the open questions and unmet waits of its feature, as ready words. */
  const reasons = $derived.by(() => {
    if (!key || option?.action !== 'task-status') return [] as { label: string; text: string }[];
    const t = app.model.byId.get(key) as Task | undefined;
    const f = t ? (app.model.byId.get(t.feature) as Feature | undefined) : undefined;
    if (!f) return [];
    const short = (id: string) => (id.split(':')[0] === f.scope ? id.split(':').slice(1).join(':') : id);
    const qs = f.openQuestions.map((q) => ({ label: `Waits for ${short(q)}`, text: `Waits for ${q}: ${(app.model.byId.get(q) as { title: string })?.title ?? ''}` }));
    const ws = f.waits.filter((w) => !w.met).map((w) => ({ label: `Waits for ${short(w.id)} · ${w.kind}`, text: `Waits for ${w.id} (${w.kind})` }));
    return [...qs, ...ws];
  });

  $effect(() => {
    const k = sheet.key;
    const action = sheet.action;
    if (!k || !action) return;
    step = 'loading';
    result = null;
    picked = '';
    void act.options(k).then((o) => {
      if (sheet.key !== k) return;
      offered = o;
      option = o?.actions.find((a) => a.action === action) ?? null;
      if (!option) {
        step = 'none';
        return;
      }
      fields = startFields(option, o?.question);
      if (o?.idea) fields.hash = o.idea.hash;
      if (option.action === 'dec-apply') {
        const pending = (app.model.byId.get(k) as { pendingIn?: string[] } | undefined)?.pendingIn ?? [];
        const bare = pending.map((p) => p.split(':').pop() ?? p);
        const to = option.fields.find((f) => f.name === 'to')?.choices.find((c) => bare.includes(c));
        if (to) fields.to = to;
      }
      step = 'form';
      if (option.enabled && !option.fields.length) void check();
    });
  });

  $effect(() => {
    if (step === 'form') box?.querySelector<HTMLElement>('input, textarea, button.btn.primary')?.focus();
  });

  async function check() {
    if (!key || !option || gaps.length) return;
    step = 'checking';
    result = await act.check(key, option.action, $state.snapshot(fields));
    seen = result.seen ?? '';
    step = 'checked';
  }

  async function confirm() {
    if (!key || !option || !result?.ok) return;
    step = 'doing';
    result = await act.run(key, option.action, $state.snapshot(fields), seen);
    step = 'done';
    if (result.ok) {
      app.say(`${option.label}: done`);
      void app.reload(true);
    }
  }

  function close() {
    sheet.close();
    offered = null;
    option = null;
  }

  function pick(text: string) {
    picked = text;
    fields.answer = text;
  }
</script>

<svelte:window onkeydown={(e) => { if (e.key === 'Escape' && key) close(); }} />

{#if key}
  <div class="modal" data-popup transition:soft role="presentation" onclick={(e) => { if (e.target === e.currentTarget) close(); }}>
    <div class="dlg" transition:drop role="dialog" aria-modal="true" aria-labelledby="sheet-title" bind:this={box}>
      <div class="dlg-h">
        <span class="sub"><Ident id={key} plain /></span>
        <h2 id="sheet-title">{option?.label ?? 'Action'}</h2>
        {#if option?.note}<p class="sub">{option.note}</p>{/if}
      </div>
      <div class="dlg-b">
        {#if step === 'loading' || step === 'checking' || step === 'doing'}
          <p class="sub" aria-busy="true">{step === 'loading' ? 'Asking the console server…' : step === 'checking' ? 'Checking with the kit, on a copy…' : 'Writing…'}</p>
          <div class="skeleton" style:block-size="3rem"></div>
        {:else if step === 'none' || !option}
          <div class="refuse"><Icon name="warn" /><div>This action is not offered for <Ident id={key} plain /> right now.</div></div>
        {:else if !option.enabled}
          <div class="refuse"><Icon name="warn" /><div><b>Not now.</b><br />{option.why}</div></div>
          {#if question?.blocking === false}<p class="sub">A non-blocking question does not hold its features back.</p>{/if}
        {:else if step === 'form'}
          {#if question?.title}<p class="strong">{question.title}</p>{/if}
          {#if offered?.idea}
            <div class="fld">
              <div class="lbl">Purpose card of {offered.idea.title}</div>
              <div class="card-quote">{#each offered.idea.card as line, i (i)}<p>{line.replace(/^-\s+/, '• ')}</p>{/each}</div>
              <div class="src">You agree to the whole brief as it is now (hash <span class="mono">{offered.idea.hash}</span>). If it changes, the agreement no longer holds. <button class="more" type="button" onclick={() => { const k = key; close(); if (k) preview.openKey(k); }}>Read the whole brief</button></div>
            </div>
            {#if offered.idea.discuss.length}<div class="fld"><div class="lbl">Worth a word with sw-craft first</div><ul class="gaps-list">{#each offered.idea.discuss as d (d)}<li>{d}</li>{/each}</ul></div>{/if}
          {/if}
          {#if shown('answer')}
            {#if choices.length}
              <div class="fld">
                <div class="lbl">Pick an answer</div>
                <div class="sugg">
                  {#each choices as c (c.text)}
                    <label class="sopt"><input type="radio" name="sug" checked={picked === c.text} onchange={() => pick(c.text)} /><span><b>{c.text}</b>{#if c.rec}<span class="rec">Suggested</span>{/if}{#if c.why}<small>{c.why}</small>{/if}</span></label>
                  {/each}
                </div>
                <div class="src">Options from <Ident id={key} plain />, written when the question was asked. A suggestion is never applied for you.</div>
              </div>
            {/if}
            <div class="fld">
              <div class="lbl">{choices.length ? 'Or write your own' : 'Answer'}</div>
              <textarea rows="3" bind:value={fields.answer} placeholder={choices.length ? 'Pick above, or type here. You can edit a picked answer.' : 'Type the answer'}></textarea>
            </div>
          {/if}
          {#if shown('effects')}
            <div class="fld">
              <div class="lbl">What it changes in each feature</div>
              {#each effects as e, i (e.feature)}
                {@const f = app.model.byId.get(e.feature.includes(':') ? e.feature : `${key.split(':')[0]}:${e.feature}`) as Feature | undefined}
                <div class="eff">
                  <div class="row-flex wrap">
                    <Ident id={f?.id ?? e.feature} plain /><span class="sub">{f?.title ?? ''}</span><span class="spacer"></span>
                    <span class="seg" role="radiogroup" aria-label={`Change in ${e.feature}`}>
                      <button type="button" role="radio" aria-checked={e.change === 'none'} onclick={() => ((fields.effects as Effect[])[i].change = 'none')}>No wording change</button>
                      <button type="button" role="radio" aria-checked={e.change === 'amend'} onclick={() => ((fields.effects as Effect[])[i].change = 'amend')}>Change wording</button>
                    </span>
                  </div>
                  {#if e.change === 'amend'}
                    <textarea rows="2" aria-label="Current text, exactly as in the feature" placeholder="Current text, exactly as in the feature" bind:value={(fields.effects as Effect[])[i].current}></textarea>
                    <textarea rows="2" aria-label="New text" placeholder="New text" bind:value={(fields.effects as Effect[])[i].proposed}></textarea>
                  {/if}
                </div>
              {:else}
                <p class="sub">The question names no feature.</p>
              {/each}
              <div class="src">A wording change waits for sw-craft to apply it, and needs a fresh accept.</div>
            </div>
          {/if}
          {#if shown('state')}
            <div class="fld">
              <div class="lbl">Status</div>
              <div class="seg" role="radiogroup" aria-label="Status">
                {#each [['planned', 'Planned'], ['in-progress', 'In progress'], ['blocked', 'Blocked']] as [v, l] (v)}<button type="button" role="radio" aria-checked={fields.state === v} onclick={() => (fields.state = v)}>{l}</button>{/each}
              </div>
            </div>
            {#if fields.state === 'blocked'}
              <div class="fld">
                <div class="lbl">What is missing</div>
                {#if reasons.length}<div class="src">From the open questions and waits of its feature.</div><div class="qchips">{#each reasons as r (r.text)}<button class="qchip" type="button" aria-pressed={fields.reason === r.text} onclick={() => (fields.reason = r.text)}>{r.label}</button>{/each}</div>{/if}
                <textarea rows="2" bind:value={fields.reason} placeholder="Say what is missing"></textarea>
              </div>
            {/if}
          {:else if shown('reason')}
            <div class="fld"><div class="lbl">Reason</div><textarea rows="2" bind:value={fields.reason}></textarea></div>
          {/if}
          {#each plainFields as f (f.name)}
            <div class="fld">
              <div class="lbl">{f.label}{#if !f.required}<span class="opt"> (optional)</span>{/if}</div>
              {#if f.kind === 'choice'}
                <select bind:value={fields[f.name]}>{#each f.choices as c (c)}<option value={c}>{c || 'none'}</option>{/each}</select>
              {:else if f.kind === 'long'}
                <textarea rows="3" bind:value={fields[f.name]}></textarea>
              {:else}
                <input class="input" type="text" bind:value={fields[f.name]} />
              {/if}
              {#if f.hint}<div class="src">{f.hint}</div>{/if}
            </div>
          {/each}
          {#if who.length}
            <details class="more-f">
              <summary>Sign-off details (only if your process needs them)</summary>
              <div class="inner">
                {#each who as f (f.name)}
                  <div class="fld">
                    <div class="lbl">{f.label}<span class="opt"> (optional)</span></div>
                    {#if f.name === 'role'}<div class="qchips">{#each ['PO', 'BA', 'Tech lead'] as r (r)}<button class="qchip" type="button" aria-pressed={fields.role === r} onclick={() => (fields.role = r)}>{r}</button>{/each}</div>{/if}
                    {#if f.kind === 'choice'}
                      <select bind:value={fields[f.name]}>{#each f.choices as c (c)}<option value={c}>{c || 'none'}</option>{/each}</select>
                    {:else}
                      <input class="input" type="text" bind:value={fields[f.name]} />
                    {/if}
                  </div>
                {/each}
              </div>
            </details>
          {/if}
          {#if gaps.length}<ul class="gaps-list">{#each gaps as g (g)}<li>{g}</li>{/each}</ul>{/if}
        {:else if result}
          <div class={result.ok ? 'okbox' : 'refuse'} role={result.ok ? 'status' : 'alert'}>
            <Icon name={result.ok ? 'quality' : 'warn'} />
            <div>
              <b>{result.ok ? (step === 'done' ? 'Done.' : 'This will:') : step === 'done' ? 'Not written.' : 'Not allowed now.'}</b>
              {#each result.said as line, n (n)}<p class="said">{line}</p>{/each}
            </div>
          </div>
          {#if result.changed?.length}
            <div class="fld"><div class="lbl">{step === 'done' ? 'Files changed' : 'What will change'}</div><div class="diff">{#each result.changed as c (c)}<span class="f">{c}</span>{/each}</div></div>
          {/if}
          {#if step === 'checked' && result.ok}<p class="src">Nothing is committed for you. The next agent session sees what you did.</p>{/if}
        {/if}
      </div>
      <div class="dlg-f">
        {#if step === 'form' && option?.enabled}
          <button class="btn" type="button" onclick={close}>Cancel</button>
          <button class="btn primary" type="button" disabled={gaps.length > 0} onclick={check}>Check</button>
        {:else if step === 'checked' && result?.ok}
          {#if option?.fields.length}<button class="btn" type="button" onclick={() => (step = 'form')}>Back</button>{/if}
          <button class="btn primary" type="button" onclick={confirm}>Confirm</button>
        {:else if step === 'checked' && option?.fields.length}
          <button class="btn" type="button" onclick={() => (step = 'form')}>Back</button>
          <button class="btn" type="button" onclick={close}>Close</button>
        {:else}
          <button class="btn" class:primary={step === 'done'} type="button" onclick={close}>Close</button>
        {/if}
      </div>
    </div>
  </div>
{/if}
