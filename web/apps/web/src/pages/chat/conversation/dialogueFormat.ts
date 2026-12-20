// web/apps/web/src/pages/chat/conversation/dialogueFormat.ts
// 대사·지문 형식(F25). 말의 글을 조각으로 나누고(formatSpans), 입력칸의 고른 글을 별표로 감싼다(wrapInStars).
// 국내 서비스처럼 *별표* 는 지문(행동·묘사·속마음), 큰따옴표("…", “…”)는 대사다. 나머지는 그대로다.
// HTML 로 바꾸지 않는다. 화면은 조각을 글자로만 그린다(MessageContent).
//   - 짝은 한 줄 안에서만 찾는다. 짝이 없는 별표·따옴표는 글자 그대로다
//   - **굵게** 는 별표만 떼고 보통 글로 둔다(모델이 마크다운을 섞어 쓰는 일이 있다)
//   - 기호가 없는 글은 짐작해서 나누지 않는다. 지문 안의 따옴표는 따로 나누지 않는다

export type SpanKind = 'plain' | 'action' | 'dialogue';
export type FormatSpan = { kind: SpanKind; text: string };

// 굵게(**…**), 지문(*…*), 대사("…", “…”). 앞의 것이 먼저다. 줄바꿈은 넘지 않는다
const MARKS = /\*\*([^*\n]+?)\*\*|\*([^*\n]+?)\*|("[^"\n]+")|(“[^”\n]+”)/g;

/** 글을 조각으로. 이웃한 보통 글은 하나로 붙인다 */
export function formatSpans(text: string): FormatSpan[] {
  const spans: FormatSpan[] = [];
  let last = 0;
  for (const match of text.matchAll(MARKS)) {
    const at = match.index;
    push(spans, 'plain', text.slice(last, at));
    const [, bold, action, straight, curly] = match;
    if (bold !== undefined) push(spans, 'plain', bold);
    else if (action !== undefined) push(spans, 'action', action);
    else push(spans, 'dialogue', (straight ?? curly) as string);
    last = at + match[0].length;
  }
  push(spans, 'plain', text.slice(last));
  return spans;
}

function push(spans: FormatSpan[], kind: SpanKind, text: string) {
  if (text === '') return;
  const previous = spans[spans.length - 1];
  if (kind === 'plain' && previous?.kind === 'plain') previous.text += text;
  else spans.push({ kind, text });
}

export type Wrapped = { text: string; selectionStart: number; selectionEnd: number };

/**
 * 입력칸의 고른 글을 *…* 로 감싼다. 감싼 뒤에도 그 글을 고른 채로 둔다.
 * 고른 것이 없으면 커서 자리에 ** 를 넣고 커서를 그 사이에 둔다.
 */
export function wrapInStars(text: string, start: number, end: number): Wrapped {
  const from = Math.min(start, end);
  const to = Math.max(start, end);
  const wrapped = `${text.slice(0, from)}*${text.slice(from, to)}*${text.slice(to)}`;
  return { text: wrapped, selectionStart: from + 1, selectionEnd: to + 1 };
}
