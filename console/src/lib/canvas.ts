// The view of a map canvas: where it is panned to and how far it is zoomed. Plain arithmetic, so
// fitting, zooming around a point and telling a drag from a click can be tested without a page.

export interface View {
  /** Pan, in screen pixels, and zoom (1 = map units are pixels). */
  x: number;
  y: number;
  k: number;
}

export const ZOOM = { min: 0.2, max: 2.5, step: 1.25 };
/** A press that moves farther than this is a drag, not a click. */
export const DRAG_PX = 5;

export const clampZoom = (k: number): number => Math.min(ZOOM.max, Math.max(ZOOM.min, k));

/** The view that shows the whole map, centred, never zoomed in past 1 so text stays its size. */
export function fit(map: { width: number; height: number }, frame: { width: number; height: number }, pad = 16): View {
  if (frame.width <= 0 || frame.height <= 0 || map.width <= 0 || map.height <= 0) return { x: 0, y: 0, k: 1 };
  const k = clampZoom(Math.min((frame.width - pad * 2) / map.width, (frame.height - pad * 2) / map.height, 1));
  return { x: (frame.width - map.width * k) / 2, y: (frame.height - map.height * k) / 2, k };
}

/** Zoom by a factor around a point on the frame, so the point under the pointer stays put. */
export function zoomAt(v: View, factor: number, px: number, py: number): View {
  const k = clampZoom(v.k * factor);
  const ratio = k / v.k;
  return { x: px - (px - v.x) * ratio, y: py - (py - v.y) * ratio, k };
}

export const panBy = (v: View, dx: number, dy: number): View => ({ ...v, x: v.x + dx, y: v.y + dy });

/** Whether a press moved far enough to count as a drag. */
export const isDrag = (dx: number, dy: number): boolean => Math.hypot(dx, dy) > DRAG_PX;

/** How much a wheel turn zooms: a trackpad pinch sends small steps, a mouse wheel large ones. */
export const wheelFactor = (deltaY: number): number => Math.exp(-Math.max(-60, Math.min(60, deltaY)) * 0.01);

/** Whether a frame's size changed enough to refit (sub-pixel jitter is ignored). */
export const resized = (a: { width: number; height: number } | null, b: { width: number; height: number }): boolean => !a || Math.abs(a.width - b.width) >= 1 || Math.abs(a.height - b.height) >= 1;
