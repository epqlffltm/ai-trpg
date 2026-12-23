// web/apps/web/src/components/workspace/saveAll.test.ts
// 한 번에 저장(F6)의 순수한 함수: 고친 칸만 차례로 저장하고, 막힌 칸과 실패한 칸을 이름으로 알린다.

import { describe, expect, it } from 'vitest';
import { blockedEntry, countDirty, saveInOrder, statusParts, statusText, type SaveEntry } from './saveAll';

function entry(label: string, { dirty = true, blocked = false, ok = true, log = [] as string[] } = {}): SaveEntry {
  return {
    label,
    isDirty: () => dirty,
    isBlocked: () => blocked,
    save: async () => {
      log.push(label);
      return ok;
    },
    reveal: () => log.push(`reveal:${label}`),
  };
}

describe('한 번에 저장', () => {
  it('고친 칸만 등록한 차례로 하나씩 저장한다', async () => {
    const log: string[] = [];
    const result = await saveInOrder([entry('기본', { log }), entry('지도', { dirty: false, log }), entry('물건', { log })]);

    expect(log).toEqual(['기본', '물건']);
    expect(result).toEqual({ saved: 2, failed: [], blocked: [] });
  });

  it('막힌 칸은 보내지 않고, 실패한 칸은 이름으로 남긴다', async () => {
    const log: string[] = [];
    const result = await saveInOrder([entry('기본', { blocked: true, log }), entry('지도', { ok: false, log }), entry('물건', { log })]);

    expect(log).toEqual(['지도', '물건']);
    expect(result).toEqual({ saved: 1, failed: ['지도'], blocked: ['기본'] });
    expect(statusText({ dirty: 2, blocked: [] }, result)).toBe('고칠 것이 있는 칸: 기본 · 저장하지 못한 칸: 지도');
  });

  it('저장 단추 옆의 글', () => {
    expect(countDirty([entry('기본', { blocked: true }), entry('지도'), entry('물건', { dirty: false })])).toEqual({ dirty: 2, blocked: ['기본'] });
    expect(statusText({ dirty: 0, blocked: [] }, undefined)).toBe('');
    expect(statusText({ dirty: 3, blocked: [] }, undefined)).toBe('저장하지 않은 칸 3곳');
    expect(statusText({ dirty: 1, blocked: ['기본'] }, undefined)).toBe('고칠 것이 있는 칸: 기본');
    expect(statusText({ dirty: 0, blocked: [] }, { saved: 2, failed: [], blocked: [] })).toBe('저장했습니다.');
  });

  it('고칠 것이 있는 칸의 이름은 따로 낸다(누르면 그 칸으로 간다)', () => {
    expect(statusParts({ dirty: 2, blocked: ['기본'] }, undefined)).toEqual({ blocked: ['기본'], text: '' });
    expect(statusParts({ dirty: 2, blocked: [] }, { saved: 0, failed: ['지도'], blocked: ['기본'] })).toEqual({
      blocked: ['기본'],
      text: '저장하지 못한 칸: 지도',
    });
    expect(statusParts({ dirty: 0, blocked: [] }, undefined)).toEqual({ blocked: [], text: '' });
  });

  it('이름으로 고칠 것이 있는 칸을 찾는다. 고치지 않았거나 막히지 않은 칸은 아니다', () => {
    const entries = [entry('기본', { dirty: false, blocked: true }), entry('기본', { blocked: true }), entry('지도')];
    expect(blockedEntry(entries, '기본')).toBe(entries[1]);
    expect(blockedEntry(entries, '지도')).toBeUndefined();
  });
});
