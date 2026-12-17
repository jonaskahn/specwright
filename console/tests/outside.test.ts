import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest';
import { closes, watchOutside, type Press } from '../src/lib/outside';

const base: Press = { open: true, inside: false, dx: 0, dy: 0, docked: false, switched: false };

describe('when a popup closes on a click outside', () => {
  it('closes on a still click outside it', () => {
    expect(closes(base)).toBe(true);
  });

  it('stays open for a click inside, a drag, a docked preview, a switch, or when it was closed', () => {
    expect(closes({ ...base, inside: true })).toBe(false);
    expect(closes({ ...base, dx: 40, dy: 3 })).toBe(false);
    expect(closes({ ...base, dx: 2, dy: 2 })).toBe(true); // a small wobble is still a click
    expect(closes({ ...base, docked: true })).toBe(false);
    expect(closes({ ...base, switched: true })).toBe(false);
    expect(closes({ ...base, open: false })).toBe(false);
  });
});

describe('watching presses on the page', () => {
  const page = { closest: () => null };
  const popup = { closest: (s: string) => (s === '[data-popup]' ? popup : null) };
  let doc: EventTarget;
  let shown: string | null;
  let docked: boolean;
  let stop: () => void;
  const close = vi.fn(() => (shown = null));

  const press = (type: string, x: number, y: number, target: object, button = 0) => {
    const e = Object.assign(new Event(type), { clientX: x, clientY: y, button });
    Object.defineProperty(e, 'target', { value: target });
    doc.dispatchEvent(e);
  };
  const click = (target: object, from = [10, 10], to = from, during?: () => void) => {
    press('pointerdown', from[0], from[1], target);
    press('pointerup', to[0], to[1], target);
    during?.();
    vi.runAllTimers();
  };

  beforeEach(() => {
    vi.useFakeTimers();
    doc = new EventTarget();
    shown = 'REF:FEAT-001';
    docked = false;
    close.mockClear();
    stop = watchOutside({ current: () => shown, close, docked: () => docked }, doc);
  });
  afterEach(() => {
    stop();
    vi.useRealTimers();
  });

  it('closes on a click on the page', () => {
    click(page);
    expect(close).toHaveBeenCalledOnce();
  });

  it('stays open while the map is dragged', () => {
    click(page, [10, 10], [120, 60]);
    expect(close).not.toHaveBeenCalled();
  });

  it('switches instead of closing when the click opens another file', () => {
    click(page, [10, 10], [10, 10], () => (shown = 'REF/records/Q-001.md'));
    expect(close).not.toHaveBeenCalled();
    expect(shown).toBe('REF/records/Q-001.md');
  });

  it('stays open for a click inside it or in a dialog over it, and when docked', () => {
    click(popup);
    docked = true;
    click(page);
    expect(close).not.toHaveBeenCalled();
  });

  it('ignores presses that began while it was closed, and other buttons', () => {
    shown = null;
    click(page);
    shown = 'REF:FEAT-001';
    press('pointerdown', 0, 0, page, 2);
    press('pointerup', 0, 0, page, 2);
    vi.runAllTimers();
    expect(close).not.toHaveBeenCalled();
  });

  it('stops watching once stopped', () => {
    stop();
    click(page);
    expect(close).not.toHaveBeenCalled();
  });
});
