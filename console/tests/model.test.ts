import { describe, expect, it } from 'vitest';
import { loadAll } from '../src/lib/data/loader';
import { age, agentActive, agentHue, agentMark, buildModel, recentlyFinished, shortVerb, splitId, stageOf, summarize, taskTitle, whoWorked, type Feature, type Task } from '../src/lib/model';
import { serve, serveDemo } from './golden';

describe('the model of the trace project', async () => {
  const m = buildModel(await loadAll('./data/', serve('trace')));
  const f = (id: string) => m.byId.get(id) as Feature;

  it('reads each feature’s stage from its state and station', () => {
    expect(m.features.map((x) => [x.id, x.stage])).toEqual([
      ['REF:FEAT-001', 'review'],
      ['REF:FEAT-002', 'spec'],
      ['REF:FEAT-003', 'spec'],
    ]);
    expect(stageOf({ state: 'done', station: 'plan' })).toBe('done');
    expect(stageOf({ state: 'in-development', station: 'plan' })).toBe('build');
    expect(stageOf({ state: 'draft', station: 'shape' })).toBe('shape');
    expect(stageOf({ state: 'ready-to-publish', station: 'publish' })).toBe('plan'); // publishing is not done
    expect(stageOf({ state: 'in-development', station: 'publish' })).toBe('build');
  });

  it('ties tasks to their criteria and plans, and keeps why a task is blocked', () => {
    const t = (id: string) => m.byId.get(id) as Task;
    expect(t('REF:TASK-001-1').plan).toBe('REF:FEAT-001/FEAT-001.plan.md');
    expect(t('REF:TASK-001-3').plan).toBeNull();
    expect(t('REF:TASK-001-3').mood).toBe('block');
    expect(t('REF:TASK-001-3').why).toMatch(/refund window/);
    expect(t('REF:TASK-001-1').title).not.toMatch(/^\[/);
    expect(f('REF:FEAT-001').criteria).toEqual(['REF:AC-001-1', 'REF:AC-001-2']);
    expect(m.plans.map((p) => p.id)).toContain('REF:FEAT-001/FEAT-001.plan.md');
  });

  it('marks a criterion no task covers once the feature has tasks', () => {
    const gaps = m.criteria.filter((c) => c.gap).map((c) => c.id);
    for (const id of gaps) expect(f((m.byId.get(id) as { feature: string }).feature).tasks.length).toBeGreaterThan(0);
    expect(f('REF:FEAT-001').gaps.criteria).toBe(gaps.filter((g) => g.startsWith('REF:AC-001')).length);
  });

  it('puts blocked work first and lists what waits on a person', () => {
    expect(f('REF:FEAT-001').mood).toBe('block'); // a task of it is blocked
    const kinds = m.decisions.map((d) => d.kind);
    expect(kinds).toContain('answer');
    expect(kinds).toContain('accept');
    const accept = m.decisions.find((d) => d.kind === 'accept')!;
    expect(accept.action).toBe('feature-accept');
    expect(m.decisions.findIndex((d) => d.blocking)).toBeLessThanOrEqual(0);
  });

  it('knows every group of the project in work order', () => {
    expect(m.groups.map((g) => [g.name, g.order, g.current])).toEqual([
      ['general', 1, true],
      ['notify', 2, false],
    ]);
    expect(m.groupNames).toEqual(['general', 'notify']);
  });
});

describe('BA-local question presentation', () => {
  it('keeps a Dev question informational while the feature is in review', async () => {
    const data = await loadAll('./data/', serve('trace'));
    const row = data.data.features!.rows.find((r) => r.id === 'REF:FEAT-001')!;
    row.condition = 'in-progress';
    row.station = 'review';
    row.state = 'draft';
    const question = data.data.records!.rows.find((r) => r.kind === 'q')!;
    question.affects = [row.id];
    question.stage = 'dev';
    question.blocking = true;
    question.status = 'open';
    const model = buildModel(data);
    const feature = model.features.find((f) => f.id === row.id)!;
    expect(feature.openQuestions).toContain(question.id);
    expect(feature.blockingQuestion).toBeNull();
    expect(model.decisions.find((d) => d.kind === 'accept' && d.id === row.id)?.first).toBeNull();
    question.stage = 'spec';
    expect(buildModel(data).features.find((f) => f.id === row.id)!.blockingQuestion).toBe(question.id);
  });
});

describe('the model of the demo program', async () => {
  const m = buildModel(await loadAll('./data/', serveDemo()));

  it('keeps a change request inside its feature, never as its own feature or group round', () => {
    const [[feature, crs]] = [...m.changes.entries()];
    expect(crs.map((c) => c.id)).toEqual([`${feature.split(':')[0]}:CR-900`]);
    expect(m.features.some((x) => x.id === crs[0].id)).toBe(false);
    const f = m.byId.get(feature) as Feature;
    expect(f.stage).toBe('done');
    expect(m.groups.find((g) => g.key === f.groupKey)!.round).not.toBe('features');
  });

  it('loads three projects with their groups', () => {
    expect(m.projects.map((p) => [p.scope, p.hue])).toEqual([['API', 0], ['MOB', 1], ['WEB', 2]]);
    expect(m.groups.filter((g) => g.current).map((g) => g.key).sort()).toEqual(['API:refunds', 'MOB:order-history', 'WEB:refunds']);
  });

  it('says which waits cross projects and which are met', () => {
    const cross = m.features.flatMap((x) => x.waits.filter((w) => w.cross));
    expect(cross.length).toBeGreaterThan(0);
    for (const w of cross) expect(w.kind === 'contract only' || w.kind === 'built first').toBe(true);
    const target = m.features.find((x) => x.waits.some((w) => w.cross))!;
    const w = target.waits.find((x) => x.cross)!;
    expect((m.byId.get(w.id) as Feature).neededBy.some((n) => n.id === target.id)).toBe(true);
  });

  it('summarises one group name across the projects in view', () => {
    const all = summarize(m, 'refunds', () => true);
    expect(all.groups.map((g) => g.scope).sort()).toEqual(['API', 'MOB', 'WEB']);
    const api = summarize(m, 'refunds', (s) => s === 'API');
    expect(api.groups.map((g) => g.scope)).toEqual(['API']);
    expect(api.features.every((x) => x.scope === 'API')).toBe(true);
    expect(all.current).toBe(true);
  });

  it('puts the first stops of the rail in the inbox: agree a purpose, split an agreed idea', () => {
    const purpose = m.decisions.find((d) => d.kind === 'purpose')!;
    expect([purpose.id, purpose.action]).toEqual(['API:IDEA-loyalty', 'purpose-agree']);
    const shape = m.decisions.find((d) => d.kind === 'shape')!;
    expect([shape.id, shape.action, shape.ask]).toEqual(['MOB:IDEA-offline', null, 'accept the split of MOB:IDEA-offline']);
    expect(m.decisions.some((d) => d.id === 'API:IDEA-refunds')).toBe(false); // agreed and shaped
    expect((m.byId.get('API:IDEA-refunds') as { affects: string[] }).affects.length).toBeGreaterThan(0);
  });

  it('leads with the earliest stops of the rail', () => {
    expect(m.decisions.slice(0, 2).map((d) => d.kind)).toEqual(['purpose', 'shape']);
  });

  it('asks to mark a decision taken in where a feature has not yet', () => {
    const apply = m.decisions.filter((d) => d.kind === 'apply');
    expect(apply.length).toBeGreaterThan(0);
    for (const d of apply) {
      expect(d.action).toBe('dec-apply');
      expect(d.frees).toBe((m.byId.get(d.id) as { pendingIn: string[] }).pendingIn.length);
    }
  });

  it('orders decisions: blocking first, then what can be done now, then by impact', () => {
    const d = m.decisions;
    for (let i = 1; i < d.length; i++) {
      const a = d[i - 1];
      const b = d[i];
      if (a.blocking !== b.blocking) expect(a.blocking).toBe(true);
    }
  });
});

describe('agents and who did what in the demo program', async () => {
  const m = buildModel(await loadAll('./data/', serveDemo()));

  it('lists the agents that report themselves, working or quiet by the clock', () => {
    expect(m.agents.map((a) => [a.who, a.scope])).toEqual([['claude-code', 'API'], ['codex', 'MOB'], ['gemini-cli', 'WEB']]);
    const at = Date.parse('2026-12-06T11:40:00Z');
    expect(m.agents.map((a) => agentActive(a.last, at))).toEqual([true, true, false]);
  });

  it('says who worked on each step of a feature, tasks folded into their feature', () => {
    const lines = whoWorked(m, 'API:FEAT-009');
    expect(lines.map((l) => l.step)).toEqual(['feature', 'tasks', 'plan', 'build']);
    const plan = lines.find((l) => l.step === 'plan')!;
    expect(plan.people).toEqual([
      { who: 'claude-code', what: 'marked ready · TASK-009-1' },
      { who: 'codex', what: 'TASK-009-2' },
    ]);
    expect(lines.find((l) => l.step === 'feature')!.people.map((p) => [p.who, p.what])).toEqual([['claude-code', 'wrote'], ['you', 'accepted']]);
  });

  it('lists what was finished lately with everyone who did that step', () => {
    const done = recentlyFinished(m, () => true);
    expect(done[0].what).toBe('Accepted the feature');
    const plan = done.find((d) => d.row.mark === 'done')!;
    expect(plan.what).toBe('plan complete');
    expect(plan.people.map((p) => p.who)).toEqual(['claude-code', 'codex']);
    expect(done.some((d) => d.row.outcome !== 'ok')).toBe(false);
  });

  it('gives each agent a short mark and a stable colour', () => {
    expect([agentMark('claude-code'), agentMark('codex'), agentMark('you')]).toEqual(['CC', 'CO', 'YOU']);
    expect(agentHue('codex')).toBe(agentHue('codex'));
    expect(agentHue('codex')).toBeLessThan(4);
    expect(shortVerb('marked the plan ready for')).toBe('marked ready');
    expect(shortVerb('wrote the feature of')).toBe('wrote');
  });
});

describe('reading helpers', () => {
  it('drops the project prefix inside its own project only', () => {
    expect(splitId('API:FEAT-001', 'API')).toEqual({ prefix: null, rest: 'FEAT-001' });
    expect(splitId('API:FEAT-001', 'WEB')).toEqual({ prefix: 'API', rest: 'FEAT-001' });
    expect(splitId('API:FEAT-001', '*')).toEqual({ prefix: 'API', rest: 'FEAT-001' });
    expect(splitId('API:FEAT-001/FEAT-001.plan.md', 'API')).toEqual({ prefix: null, rest: 'FEAT-001.plan.md' });
  });

  it('says an age in words', () => {
    const today = new Date('2026-12-06T12:00:00');
    expect(age('2026-12-06', today)).toBe('today');
    expect(age('2026-12-05', today)).toBe('yesterday');
    expect(age('2026-12-01', today)).toBe('5 days ago');
    expect(age(null, today)).toBe('');
  });

  it('strips a layer tag from a task title', () => {
    expect(taskTitle('[backend] Record it')).toBe('Record it');
    expect(taskTitle('Record it')).toBe('Record it');
  });
});
