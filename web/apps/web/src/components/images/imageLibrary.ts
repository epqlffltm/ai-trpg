// web/apps/web/src/components/images/imageLibrary.ts
// 작품의 그림 목록(이미지 코드, F28)을 고치는 칸의 모양. chat 의 캐릭터와 story 의 세계관이 함께 쓴다. 순수한 함수다.
// 코드는 서버가 짓는다(asset-server 의 app/image_codes.py). 새 줄은 코드 없이 보내고, 있던 줄은 코드를 그대로 보낸다.
// 이름(폴더/이름)은 고를 수 있고, 모드는 auto(모델이 설명을 보고 고름)나 manual(제작자가 글에 {img:코드} 를 직접 넣음)이다.

export const IMAGE_LIBRARY_MAX = 300;
export const IMAGE_NAME_MAX = 30;
export const IMAGE_DESCRIPTION_MAX = 200;
const NAME_PATTERN = /^[A-Za-z0-9가-힣_/-]*$/;

export type ImageMode = 'auto' | 'manual';
export type LibraryRow = { key: string; code: string | null; name: string; description: string; imageId: string; mode: ImageMode };
export type StoredImage = { code: string; name?: string; description?: string; image_id: string; mode?: string };
export type SentImage = { code?: string | null; name: string; description: string; image_id: string; mode: ImageMode };

let made = 0;
function newKey(): string {
  made += 1;
  return `new-${made}`;
}

export function libraryDraft(images: readonly StoredImage[] | undefined): LibraryRow[] {
  return (images ?? []).map((image) => ({
    key: image.code,
    code: image.code,
    name: image.name ?? '',
    description: image.description ?? '',
    imageId: image.image_id,
    mode: image.mode === 'manual' ? 'manual' : 'auto',
  }));
}

/** 새로 올린 그림의 줄. 코드는 저장할 때 서버가 짓는다 */
export function newRow(imageId: string): LibraryRow {
  return { key: newKey(), code: null, name: '', description: '', imageId, mode: 'auto' };
}

/** 보내기 전에 알릴 것. 줄의 key → 글. 목록 전체의 문제는 'list' 에 */
export function libraryHints(rows: readonly LibraryRow[]): Record<string, string> {
  const hints: Record<string, string> = {};
  if (rows.length > IMAGE_LIBRARY_MAX) hints.list = `그림은 ${IMAGE_LIBRARY_MAX}개까지입니다.`;
  const seen = new Map<string, string>();
  for (const row of rows) {
    const name = row.name.trim();
    if (name.length > IMAGE_NAME_MAX) hints[row.key] = `이름은 ${IMAGE_NAME_MAX}자까지입니다.`;
    else if (!NAME_PATTERN.test(name)) hints[row.key] = '이름에는 영문, 숫자, 한글, _ - / 만 씁니다(띄어쓰기 없이).';
    else if (row.description.length > IMAGE_DESCRIPTION_MAX) hints[row.key] = `설명은 ${IMAGE_DESCRIPTION_MAX}자까지입니다.`;
    else if (name && seen.has(name.toLowerCase())) hints[row.key] = '같은 이름의 그림이 있습니다.';
    if (name) seen.set(name.toLowerCase(), row.key);
  }
  return hints;
}

export function toLibraryBody(rows: readonly LibraryRow[]): { images: SentImage[] } {
  return {
    images: rows.map((row) => ({
      ...(row.code ? { code: row.code } : {}),
      name: row.name.trim(),
      description: row.description.trim(),
      image_id: row.imageId,
      mode: row.mode,
    })),
  };
}

/** 글에 넣을 자리표시. 이름이 있으면 이름으로 */
export function placeholderOf(row: Pick<LibraryRow, 'code' | 'name'>): string | null {
  const key = row.name.trim() || row.code;
  return key ? `{img:${key}}` : null;
}
