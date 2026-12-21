// web/apps/web/src/components/images/imageTokens.ts
// 글 속의 그림 자리표시 {img:코드}(이미지 코드, F28). 작품의 그림 목록으로 그림의 id 를 찾고, 글과 그림의 조각으로 나눈다. 순수한 함수다.
// 서버가 저장할 때 모르는 코드를 지우지만(conversation_core/images.py), 흘려 받는 중의 글에는 남아 있을 수 있어 여기서도 모르는 것은 버린다.
// 주소(외부 그림)는 그리지 않는다.

export type CodedImageRef = { code: string; name?: string | null; image_id: string };
export type TextPart = { kind: 'text'; text: string } | { kind: 'image'; imageId: string; code: string };

const TOKEN = /\{img:([^{}\n]{0,200})\}/g;

/** 코드와 이름(대소문자 무시) → 그림의 id */
export function imageLookup(images: readonly CodedImageRef[] | undefined): Map<string, string> {
  const found = new Map<string, string>();
  for (const image of images ?? []) {
    found.set(image.code.toLowerCase(), image.image_id);
    if (image.name && !found.has(image.name.toLowerCase())) found.set(image.name.toLowerCase(), image.image_id);
  }
  return found;
}

/** 글을 글과 그림의 조각으로. 모르는 자리표시는 지운다. 그림이 없으면 글 하나다 */
export function splitImageTokens(text: string, lookup: Map<string, string>): TextPart[] {
  const parts: TextPart[] = [];
  let last = 0;
  for (const match of text.matchAll(TOKEN)) {
    const before = text.slice(last, match.index);
    if (before) parts.push({ kind: 'text', text: before });
    const code = (match[1] ?? '').trim();
    const imageId = lookup.get(code.toLowerCase());
    if (imageId) parts.push({ kind: 'image', imageId, code });
    last = match.index + match[0].length;
  }
  const rest = text.slice(last);
  if (rest) parts.push({ kind: 'text', text: rest });
  return parts;
}
