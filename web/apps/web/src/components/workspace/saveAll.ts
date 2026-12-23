// web/apps/web/src/components/workspace/saveAll.ts
// 작업 공간의 한 번에 저장(F6)에서 화면을 모르는 순수한 함수. 등록된 칸(탭의 폼) 가운데 저장할 것을 고르고, 결과를 글로 만든다.

/** 작업 공간에 등록된 칸 하나. 탭의 폼 틀(ScenarioForm, CharacterForm)이 등록한다 */
export type SaveEntry = {
  /** 칸의 이름(탭의 이름) */
  label: string;
  /** 저장한 뒤로 고쳤는가 */
  isDirty: () => boolean;
  /** 칸에 고칠 것이 있어 보낼 수 없는가 */
  isBlocked: () => boolean;
  /** 이 칸을 저장한다. 되면 참 */
  save: () => Promise<boolean>;
  /** 이 칸이 있는 탭을 열고 고칠 칸으로 간다(F35) */
  reveal: () => void;
};

/** 한 번 저장한 결과. 못 한 칸은 이름으로 적는다 */
export type SaveResult = { saved: number; failed: string[]; blocked: string[] };

/** 고친 칸의 수와, 그 가운데 고칠 것이 있어 보낼 수 없는 칸의 이름 */
export type DirtyCounts = { dirty: number; blocked: string[] };

export function countDirty(entries: SaveEntry[]): DirtyCounts {
  const dirty = dirtyEntries(entries);
  return { dirty: dirty.length, blocked: dirty.filter((entry) => entry.isBlocked()).map((entry) => entry.label) };
}

/** 고친 칸만, 등록한 차례로 */
export function dirtyEntries(entries: SaveEntry[]): SaveEntry[] {
  return entries.filter((entry) => entry.isDirty());
}

/** 고친 칸을 하나씩 차례로 저장한다. 고칠 것이 있는 칸은 보내지 않고 적어 둔다 */
export async function saveInOrder(entries: SaveEntry[]): Promise<SaveResult> {
  const result: SaveResult = { saved: 0, failed: [], blocked: [] };
  for (const entry of dirtyEntries(entries)) {
    if (entry.isBlocked()) {
      result.blocked.push(entry.label);
      continue;
    }
    if (await entry.save()) result.saved += 1;
    else result.failed.push(entry.label);
  }
  return result;
}

/** 저장 단추 옆의 글. blocked 는 고칠 것이 있는 칸의 이름이고(누르면 그 칸으로 간다), text 는 나머지 글이다 */
export type StatusParts = { blocked: string[]; text: string };

export function statusParts(counts: DirtyCounts, result: SaveResult | undefined): StatusParts {
  if (result && (result.failed.length > 0 || result.blocked.length > 0)) {
    return { blocked: result.blocked, text: result.failed.length > 0 ? `저장하지 못한 칸: ${result.failed.join(', ')}` : '' };
  }
  if (counts.blocked.length > 0) return { blocked: counts.blocked, text: '' };
  if (counts.dirty > 0) return { blocked: [], text: `저장하지 않은 칸 ${counts.dirty}곳` };
  if (result) return { blocked: [], text: result.saved > 0 ? '저장했습니다.' : '고친 것이 없습니다.' };
  return { blocked: [], text: '' };
}

/** 저장 단추 옆의 글을 한 줄로 */
export function statusText(counts: DirtyCounts, result: SaveResult | undefined): string {
  const parts = statusParts(counts, result);
  const blocked = parts.blocked.length > 0 ? `고칠 것이 있는 칸: ${parts.blocked.join(', ')}` : '';
  return [blocked, parts.text].filter(Boolean).join(' · ');
}

/** 고친 칸 가운데 그 이름이고 고칠 것이 있는 첫 칸 */
export function blockedEntry(entries: SaveEntry[], label: string): SaveEntry | undefined {
  return dirtyEntries(entries).find((entry) => entry.label === label && entry.isBlocked());
}
