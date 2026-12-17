import { describe, expect, it } from 'vitest';
import { clampZoom, fit, isDrag, panBy, resized, wheelFactor, zoomAt, ZOOM } from '../src/lib/canvas';

describe('the map canvas view', () => {
  it('fits the whole map in the frame, centred, and never zooms text above its size', () => {
    const v = fit({ width: 1000, height: 400 }, { width: 532, height: 400 }, 16);
    expect(v.k).toBeCloseTo(0.5);
    expect(v.x).toBeCloseTo(16);
    expect(v.y).toBeCloseTo(100);
    const small = fit({ width: 100, height: 50 }, { width: 800, height: 600 });
    expect(small.k).toBe(1);
    expect(small).toMatchObject({ x: 350, y: 275 });
    expect(fit({ width: 100, height: 50 }, { width: 0, height: 0 })).toEqual({ x: 0, y: 0, k: 1 });
  });

  it('keeps the point under the pointer still when zooming, within limits', () => {
    const v = zoomAt({ x: 10, y: 20, k: 1 }, 2, 110, 120);
    expect(v.k).toBe(2);
    // the map point that was under (110, 120) is (100, 100); it stays under the pointer
    expect((110 - v.x) / v.k).toBeCloseTo(100);
    expect((120 - v.y) / v.k).toBeCloseTo(100);
    expect(zoomAt({ x: 0, y: 0, k: 2 }, 100, 0, 0).k).toBe(ZOOM.max);
    expect(clampZoom(0.01)).toBe(ZOOM.min);
  });

  it('pans, and tells a drag from a click', () => {
    expect(panBy({ x: 1, y: 2, k: 1 }, 10, -5)).toEqual({ x: 11, y: -3, k: 1 });
    expect(isDrag(2, 2)).toBe(false);
    expect(isDrag(6, 0)).toBe(true);
  });

  it('zooms in on a wheel turn up and out on a turn down', () => {
    expect(wheelFactor(-10)).toBeGreaterThan(1);
    expect(wheelFactor(10)).toBeLessThan(1);
    expect(wheelFactor(10_000)).toBe(wheelFactor(60));
  });

  it('refits only when the frame really changed size', () => {
    expect(resized(null, { width: 10, height: 10 })).toBe(true);
    expect(resized({ width: 10, height: 10 }, { width: 10.4, height: 10 })).toBe(false);
    expect(resized({ width: 10, height: 10 }, { width: 300, height: 10 })).toBe(true);
  });
});
