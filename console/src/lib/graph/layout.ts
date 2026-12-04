// The colour of each kind of item on the trace map.

export const KIND_HUE: Record<string, number> = {
  feat: 25, ac: 55, task: 150, group: 262, bo: 192, idea: 225, q: 78, dec: 8, cr: 40, amendment: 330,
  src: 110, snapshot: 110, risk: 20, br: 280, nfr: 300, fr: 300, stk: 170, plan: 205, tracker: 240,
};

export function hue(kind: string): number {
  return KIND_HUE[kind] ?? 250;
}
