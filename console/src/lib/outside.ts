// Popups that close on a click outside them: the details drawer and the floating file preview.
// A click outside closes; a drag (of the map, or a text selection) does not; a click that opens
// another item or file switches the popup instead of closing it; a docked preview stays open.
// Anything marked `data-popup` (the popups themselves, dialogs over them) counts as inside.

import { isDrag } from './canvas';

export interface Press {
  /** The popup was open when the press began. */
  open: boolean;
  /** The press began or ended inside a popup. */
  inside: boolean;
  /** How far the pointer moved from press to release. */
  dx: number;
  dy: number;
  /** The popup is docked beside the page. */
  docked: boolean;
  /** The click opened something else in the popup. */
  switched: boolean;
}

/** Whether a press closes the popup. */
export const closes = (p: Press): boolean => p.open && !p.inside && !p.docked && !p.switched && !isDrag(p.dx, p.dy);

export interface Watch {
  /** What the popup shows now (an id or a file), or null when it is closed. */
  current: () => string | null;
  close: () => void;
  docked?: () => boolean;
}

const CAPTURE = { capture: true };

const insidePopup = (target: EventTarget | null): boolean => !!target && typeof (target as Element).closest === 'function' && !!(target as Element).closest('[data-popup]');

/**
 * Watches presses on the page for one popup and closes it by the rules above. The decision waits
 * for the click to run, so a click that opens another item is seen as a switch. Returns a stop.
 */
export function watchOutside(w: Watch, doc: EventTarget = document): () => void {
  let start: { x: number; y: number; inside: boolean; was: string } | null = null;
  const down = (e: Event) => {
    const p = e as PointerEvent;
    const was = w.current();
    start = p.button === 0 && was !== null ? { x: p.clientX, y: p.clientY, inside: insidePopup(p.target), was } : null;
  };
  const up = (e: Event) => {
    const s = start;
    start = null;
    if (!s) return;
    const p = e as PointerEvent;
    const press = { open: true, inside: s.inside || insidePopup(p.target), dx: p.clientX - s.x, dy: p.clientY - s.y, docked: w.docked?.() ?? false };
    setTimeout(() => {
      if (closes({ ...press, switched: w.current() !== s.was })) w.close();
    }, 0);
  };
  const cancel = () => (start = null);
  doc.addEventListener('pointerdown', down, CAPTURE);
  doc.addEventListener('pointerup', up, CAPTURE);
  doc.addEventListener('pointercancel', cancel, CAPTURE);
  return () => {
    doc.removeEventListener('pointerdown', down, CAPTURE);
    doc.removeEventListener('pointerup', up, CAPTURE);
    doc.removeEventListener('pointercancel', cancel, CAPTURE);
  };
}
