// web/apps/web/src/components/workspace/formSnapshot.ts
// 작업 공간의 한 번에 저장(F6)에서 폼의 칸 값을 한 줄로 찍는다(F33). 저장한 때의 줄과 지금의 줄이 같으면 고치지 않은 것이다.
// 글, 숫자, 고르기, 체크의 값만 본다. 파일 칸은 값이 아니라 올리기의 시작이라 뺀다(올린 결과는 다른 칸으로 그려진다).

/** 값을 찍지 않는 입력의 종류 */
const SKIPPED_TYPES = new Set(['file', 'button', 'submit', 'reset', 'image']);

type Field = HTMLInputElement | HTMLSelectElement | HTMLTextAreaElement;

function isField(element: Element): element is Field {
  return element instanceof HTMLInputElement || element instanceof HTMLSelectElement || element instanceof HTMLTextAreaElement;
}

/** 칸 하나의 값 */
function fieldValue(field: Field): string {
  if (field instanceof HTMLInputElement && (field.type === 'checkbox' || field.type === 'radio')) return field.checked ? '1' : '0';
  if (field instanceof HTMLSelectElement && field.multiple) {
    return [...field.selectedOptions].map((option) => option.value).join('\u001f');
  }
  return field.value;
}

/** 폼의 칸 값을 차례대로 한 줄로. 칸이 늘거나 줄어도 다르게 찍힌다 */
export function formSnapshot(form: HTMLFormElement): string {
  const values: string[] = [];
  for (const element of form.elements) {
    if (!isField(element)) continue;
    if (element instanceof HTMLInputElement && SKIPPED_TYPES.has(element.type)) continue;
    values.push(`${element.name}=${fieldValue(element)}`);
  }
  return JSON.stringify(values);
}
