// Motion helpers shared by the graph views. Every duration passes through `ms`, so a person who
// asked their system for reduced motion gets the same state changes with no movement.

import { cubicOut } from 'svelte/easing';
import { flip } from 'svelte/animate';
import { fade, fly, slide, type FadeParams, type FlyParams, type SlideParams } from 'svelte/transition';

export const calm = (): boolean => typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches;
export const ms = (n: number): number => (calm() ? 0 : n);

/**
 * An `animate:` function for items inside a scaled drawing: it slides an item from where it was
 * to where it is, counting the zoom, because the browser reports screen pixels and the drawing
 * moves in its own units. (`flip` assumes the two are the same.)
 */
export function glide(_node: Element, { from, to }: { from: DOMRect; to: DOMRect }, { zoom = 1, duration = 260 }: { zoom?: number; duration?: number } = {}) {
  const dx = (from.left - to.left) / zoom;
  const dy = (from.top - to.top) / zoom;
  return {
    duration: ms(duration),
    easing: cubicOut,
    css: (_t: number, u: number) => `transform: translate(${dx * u}px, ${dy * u}px);`,
  };
}

// Svelte's own transitions and animations, with this app's timing. Each reads `ms` when it runs,
// so a system set to reduced motion gets the same change with no movement.

/** A page or a switched view arrives: a short rise and fade. */
export const arrive = (node: Element, p: FlyParams = {}) => fly(node, { y: 10, duration: ms(240), easing: cubicOut, ...p });
/** Something enters or leaves in place: a plain fade. */
export const soft = (node: Element, p: FadeParams = {}) => fade(node, { duration: ms(160), ...p });
/** A sheet or menu opens from its edge. */
export const drop = (node: Element, p: FlyParams = {}) => fly(node, { y: -12, duration: ms(200), easing: cubicOut, ...p });
/** A block grows open and shuts. */
export const fold = (node: Element, p: SlideParams = {}) => slide(node, { duration: ms(200), easing: cubicOut, ...p });
/** A keyed row that changed place slides to its new one (`animate:`). */
export const move = (node: Element, rects: { from: DOMRect; to: DOMRect }, p: { delay?: number; duration?: number } = {}) => flip(node, rects, { duration: ms(260), ...p });
/** A spring settle, damping about 0.8: it overshoots by a few percent and rests. */
export const spring = (t: number): number => (t <= 0 ? 0 : t >= 1 ? 1 : 1 - Math.exp(-8 * t) * Math.cos(8 * t));
/** A side panel enters from the right edge with a spring and leaves the same way, cleanly. */
export const slideIn = (node: Element, p: FlyParams = {}) => fly(node, { x: 56, duration: ms(340), easing: spring, ...p });
