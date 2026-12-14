import { describe, expect, it } from 'vitest';
import { natural, naturalById } from '../src/lib/order';

describe('natural order of ids', () => {
  it('compares the numbers inside an id by value', () => {
    expect(['01', '010', '02', '03'].sort(natural)).toEqual(['01', '02', '03', '010']);
    expect(['TASK-001-10', 'TASK-001-2', 'TASK-001-1'].sort(natural)).toEqual(['TASK-001-1', 'TASK-001-2', 'TASK-001-10']);
    expect(['SESSION-10', 'SESSION-9', 'SESSION-1'].sort(natural)).toEqual(['SESSION-1', 'SESSION-9', 'SESSION-10']);
  });

  it('keeps the project prefix first, then the number', () => {
    expect(['WEB:AC-001-2', 'API:AC-001-10', 'API:AC-001-9'].sort(natural)).toEqual(['API:AC-001-9', 'API:AC-001-10', 'WEB:AC-001-2']);
  });

  it('sorts anything with an id the same way', () => {
    const rows = [{ id: 'CR-10' }, { id: 'CR-2' }];
    expect(rows.sort(naturalById).map((r) => r.id)).toEqual(['CR-2', 'CR-10']);
  });
});
