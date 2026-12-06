// Actions from the console: answer, accept, confirm, move. The server runs the kit's own script for
// each one (kitlib/console_act.py), so every rule the agent meets is met here too. This file only
// talks to the server and keeps the dialog's state; it decides nothing.

export type FieldKind = 'text' | 'long' | 'choice' | 'effects';

export interface ActField {
  name: string;
  label: string;
  kind: FieldKind;
  required: boolean;
  choices: string[];
  hint: string;
}

export interface ActOption {
  action: string;
  label: string;
  enabled: boolean;
  why: string;
  note: string;
  fields: ActField[];
  /** Where the page puts it: the next step, other actions, or going back. */
  step?: 'next' | 'more' | 'back';
}

export interface Question {
  status: string;
  options: string[];
  affects: string[];
  title?: string;
  /** The option sw-craft suggests: its letter (A, B…) or its own words; never applied. */
  suggested?: string | null;
  suggestedWhy?: string | null;
  blocking?: boolean;
}

export interface Idea {
  title: string;
  /** The Purpose card, line by line, as the person agrees to it. */
  card: string[];
  /** The brief's hash: the agreement is bound to exactly this text. */
  hash: string;
  agreement: 'none' | 'fresh' | 'stale';
  errors: string[];
  discuss: string[];
}

export interface Options {
  key: string;
  kind: 'feature' | 'question' | 'task' | 'decision' | 'idea';
  seen: string;
  actions: ActOption[];
  question?: Question;
  idea?: Idea;
}

export interface Result {
  action?: string;
  key?: string;
  ok: boolean;
  said: string[];
  changed?: string[];
  seen?: string;
}

export interface Effect {
  feature: string;
  change: 'none' | 'amend' | '';
  current: string;
  proposed: string;
}

export type Fields = Record<string, string | Effect[]>;

export interface Opened {
  key: string;
  option: ActOption;
  question?: Question;
}

/** Item kinds the console can act on, by ID prefix. */
export function actable(key: string | null | undefined): boolean {
  const id = (key ?? '').split(':').pop() ?? '';
  return /^(FEAT|Q|TASK|DEC)-\d+(-\d+)?$/.test(id) || /^IDEA-[a-z0-9-]+$/.test(id);
}

/** A form's fields with their starting values: empty text, the first choice, one effect per feature. */
export function startFields(option: ActOption, question?: Question): Fields {
  const out: Fields = {};
  for (const f of option.fields) {
    if (f.kind === 'effects') out[f.name] = (question?.affects ?? []).map((feature) => ({ feature, change: '', current: '', proposed: '' }));
    else if (f.kind === 'choice') out[f.name] = f.choices[0] ?? '';
    else out[f.name] = '';
  }
  return out;
}

/** What is still missing before a check can run; empty when the form is complete. */
export function missing(option: ActOption, fields: Fields): string[] {
  const out: string[] = [];
  for (const f of option.fields) {
    const value = fields[f.name];
    if (f.kind === 'effects') {
      for (const e of (value as Effect[]) ?? []) {
        if (!e.change) out.push(`${e.feature}: choose no wording change or a wording change`);
        else if (e.change === 'amend' && (!e.current.trim() || !e.proposed.trim())) out.push(`${e.feature}: give the current and the new wording`);
      }
    } else if (f.required && !String(value ?? '').trim()) {
      if (!(option.action === 'task-status' && f.name === 'reason')) out.push(`${f.label} is needed`);
    }
  }
  if (option.action === 'task-status' && fields.state === 'blocked' && !String(fields.reason ?? '').trim()) out.push('Say what is missing');
  return out;
}

class Act {
  /** The server lets this page write. False on a read-only console, a static copy or dev mode. */
  edit = $state(false);
  /** Bumped after each write, so open action lists ask the server again. */
  version = $state(0);
  opened = $state<Opened | null>(null);
  private token = '';

  async init(): Promise<void> {
    try {
      const res = await fetch('./api/session', { cache: 'no-store' });
      if (!res.ok) return;
      const body = (await res.json()) as { edit?: unknown; token?: unknown };
      this.token = typeof body.token === 'string' ? body.token : '';
      this.edit = body.edit === true && !!this.token;
    } catch {
      this.edit = false;
    }
  }

  async options(key: string): Promise<Options | null> {
    try {
      const res = await fetch(`./api/options?key=${encodeURIComponent(key)}`, { cache: 'no-store' });
      if (!res.ok) return null;
      return (await res.json()) as Options;
    } catch {
      return null;
    }
  }

  private async post(body: Record<string, unknown>): Promise<Result> {
    try {
      const res = await fetch('./api/act', {
        method: 'POST',
        cache: 'no-store',
        headers: { 'Content-Type': 'application/json', 'X-Specwright-Token': this.token },
        body: JSON.stringify(body),
      });
      const text = await res.text();
      try {
        const parsed = JSON.parse(text) as Result;
        return { ok: !!parsed.ok, said: Array.isArray(parsed.said) ? parsed.said : [], changed: parsed.changed ?? [], seen: parsed.seen };
      } catch {
        return { ok: false, said: [text || `The server answered ${res.status}.`] };
      }
    } catch {
      return { ok: false, said: ['The console server cannot be reached. Is view.py serve still running?'] };
    }
  }

  check(key: string, action: string, fields: Fields): Promise<Result> {
    return this.post({ step: 'check', key, action, fields });
  }

  async run(key: string, action: string, fields: Fields, seen: string): Promise<Result> {
    const result = await this.post({ step: 'do', key, action, fields, seen });
    if (result.ok) this.version += 1;
    return result;
  }

  open(key: string, option: ActOption, question?: Question): void {
    this.opened = { key, option, question };
  }

  close(): void {
    this.opened = null;
  }
}

export const act = new Act();
