// Ids carry numbers that are not always padded (TASK-001-2, TASK-001-10, SESSION-10, AC-001-12).
// Compare them by the value of each number, not letter by letter, so 2 comes before 10
// and 01, 02, 03 come before 010.

const collator = new Intl.Collator('en', { numeric: true });

/** Natural order for ids and names: numbers inside are compared as numbers. */
export const natural = (a: string, b: string): number => collator.compare(a, b);

/** The same order for anything that has an id. */
export const naturalById = <T extends { id: string }>(a: T, b: T): number => natural(a.id, b.id);
