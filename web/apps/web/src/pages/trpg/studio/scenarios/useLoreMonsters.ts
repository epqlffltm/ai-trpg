// web/apps/web/src/pages/trpg/studio/scenarios/useLoreMonsters.ts
// 시나리오에 붙인 로어북들의 몬스터 항목(B9 몬스터 탭, F9). 로어북마다 항목을 읽어(entriesQuery) 몬스터 항목만 모은다.
// 저장된 로어북 목록을 따른다. 네임드(unique)는 판 전체에 한 마리만 둘 수 있다.

import { useQueries } from '@tanstack/react-query';
import type { LoreEntry } from '../../../../api/types';
import { entriesQuery } from '../lorebooks/lorebookQueries';

export type MonsterChoice = { id: string; name: string; unique: boolean };

/** 로어북들의 항목에서 몬스터 항목만. 붙인 차례, 로어북 안의 차례를 지킨다 */
export function monstersOf(lists: (LoreEntry[] | undefined)[]): MonsterChoice[] {
  return lists.flatMap((entries) =>
    (entries ?? []).filter((entry) => entry.kind === 'monster').map(({ id, name, unique }) => ({ id, name, unique: unique ?? false })),
  );
}

export function useLoreMonsters(lorebookIds: string[]) {
  const results = useQueries({ queries: lorebookIds.map((lorebookId) => entriesQuery(lorebookId)) });
  return {
    monsters: monstersOf(results.map((result) => result.data)),
    pending: results.some((result) => result.isPending),
    failed: results.some((result) => result.isError),
  };
}

/** 몬스터의 이름. 붙인 로어북에 없으면(뗐거나 지웠거나 종류를 바꿨다) 그렇다고 적는다 */
export function monsterNameOf(monsters: MonsterChoice[]): (monsterId: string) => string {
  return (monsterId) => monsters.find((monster) => monster.id === monsterId)?.name ?? '(붙인 로어북에 없는 몬스터)';
}
