// web/apps/web/src/pages/create/mixedWorks.ts
// 만들기 입구(F6)의 "내 작품" 목록을 보이기 전의 순수한 함수. 서비스 셋(TRPG 시나리오, 캐릭터, 스토리 세계)의 내 작품을
// 한 목록으로 섞고, 최근에 고친 것부터 늘어놓고, 종류 칩으로 거른다. 서비스를 섞은 목록은 서버에 없어 화면이 섞는다.

import { workStatus, statusLabel, type StatusSource } from '../me/works/myWorksView';

export type WorkKind = 'scenario' | 'character' | 'world';

/** 섞은 목록의 한 줄 */
export type MixedWork = { kind: WorkKind; id: string; name: string; updatedAt: string; status: string; to: string };

/** 서비스마다의 내 작품 한 줄(이름, 고친 때, 공개 상태) */
export type KindWork = StatusSource & { id: string; name: string; updated_at: string };

export const KIND_LABELS: Record<WorkKind, string> = { scenario: 'TRPG', character: '캐릭터', world: '스토리' };

/** 종류 칩. 아무것도 고르지 않으면 전체다 */
export const KIND_CHIPS: { value: WorkKind; label: string }[] = (['scenario', 'character', 'world'] as const).map((value) => ({
  value,
  label: KIND_LABELS[value],
}));

/** 서비스 하나의 내 작품을 섞을 모양으로 */
export function toMixed(kind: WorkKind, works: KindWork[], pathOf: (id: string) => string): MixedWork[] {
  return works.map((work) => ({
    kind,
    id: work.id,
    name: work.name,
    updatedAt: work.updated_at,
    status: statusLabel(workStatus(work)),
    to: pathOf(work.id),
  }));
}

/** 여러 서비스의 목록을 섞어 최근에 고친 것부터. 고른 종류가 있으면 그것만 */
export function mixWorks(lists: MixedWork[][], kind: WorkKind | undefined): MixedWork[] {
  return lists
    .flat()
    .filter((work) => kind === undefined || work.kind === kind)
    .sort((a, b) => b.updatedAt.localeCompare(a.updatedAt));
}
