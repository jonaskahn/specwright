import { afterEach, describe, expect, it, vi } from 'vitest';
import { act, actable, missing, startFields, type ActOption } from '../src/lib/act.svelte';

const answer: ActOption = {
  action: 'q-answer',
  label: 'Answer',
  enabled: true,
  why: '',
  note: '',
  fields: [
    { name: 'answer', label: 'Answer', kind: 'long', required: true, choices: [], hint: '' },
    { name: 'effects', label: 'What it changes', kind: 'effects', required: true, choices: [], hint: '' },
  ],
};
const status: ActOption = {
  action: 'task-status',
  label: 'Set status',
  enabled: true,
  why: '',
  note: '',
  fields: [
    { name: 'state', label: 'Status', kind: 'choice', required: true, choices: ['planned', 'in-progress', 'blocked'], hint: '' },
    { name: 'reason', label: 'What is missing', kind: 'long', required: false, choices: [], hint: '' },
  ],
};

describe('console actions', () => {
  afterEach(() => vi.unstubAllGlobals());

  it('acts only on features, questions, tasks and decisions', () => {
    expect(['REF:FEAT-001', 'Q-003', 'API:TASK-002-1', 'DEC-010'].every(actable)).toBe(true);
    expect(['REF:AC-001-1', 'BR-001', '', null].some(actable)).toBe(false);
  });

  it('starts a form with one effect per feature the question names', () => {
    const fields = startFields(answer, { status: 'open', options: ['A'], affects: ['REF:FEAT-001', 'REF:FEAT-002'] });
    expect(fields.answer).toBe('');
    expect(fields.effects).toEqual([
      { feature: 'REF:FEAT-001', change: '', current: '', proposed: '' },
      { feature: 'REF:FEAT-002', change: '', current: '', proposed: '' },
    ]);
    expect(startFields(status).state).toBe('planned');
  });

  it('names what is missing before a check can run', () => {
    const fields = startFields(answer, { status: 'open', options: [], affects: ['REF:FEAT-001'] });
    expect(missing(answer, fields)).toEqual(['Answer is needed', 'REF:FEAT-001: choose no wording change or a wording change']);
    fields.answer = 'Include shipping';
    fields.effects = [{ feature: 'REF:FEAT-001', change: 'amend', current: 'old', proposed: '' }];
    expect(missing(answer, fields)).toEqual(['REF:FEAT-001: give the current and the new wording']);
    fields.effects = [{ feature: 'REF:FEAT-001', change: 'none', current: '', proposed: '' }];
    expect(missing(answer, fields)).toEqual([]);
  });

  it('asks for a reason only when a task is blocked', () => {
    expect(missing(status, { state: 'planned', reason: '' })).toEqual([]);
    expect(missing(status, { state: 'blocked', reason: ' ' })).toEqual(['Say what is missing']);
  });

  it('writes only with the session token and says why it could not', async () => {
    const calls: { url: string; init?: RequestInit }[] = [];
    vi.stubGlobal('fetch', async (url: string, init?: RequestInit) => {
      calls.push({ url, init });
      if (url === './api/session') return new Response(JSON.stringify({ edit: true, token: 't0k' }));
      return new Response(JSON.stringify({ ok: false, said: ['a blocking question is open'] }), { status: 409 });
    });
    await act.init();
    expect(act.edit).toBe(true);
    const result = await act.check('REF:FEAT-001', 'feature-accept', {});
    expect(result).toEqual({ ok: false, said: ['a blocking question is open'], changed: [], seen: undefined });
    const sent = calls[1].init!;
    expect(sent.method).toBe('POST');
    expect((sent.headers as Record<string, string>)['X-Specwright-Token']).toBe('t0k');
    expect(JSON.parse(String(sent.body))).toEqual({ step: 'check', key: 'REF:FEAT-001', action: 'feature-accept', fields: {} });
  });

  it('stays read-only when the server says so or is not there', async () => {
    vi.stubGlobal('fetch', async () => new Response(JSON.stringify({ edit: false, token: '' })));
    await act.init();
    expect(act.edit).toBe(false);
    vi.stubGlobal('fetch', async () => { throw new TypeError('offline'); });
    await act.init();
    expect(act.edit).toBe(false);
  });
});
