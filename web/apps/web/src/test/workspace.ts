// web/apps/web/src/test/workspace.ts
// 작업 공간(F6)의 시험 도우미. 탭마다의 저장 단추 대신 위의 저장 하나를 찾는다.

import { screen, within } from '@testing-library/react';

/** 작업 공간 위의 저장 단추 */
export function saveButton(): HTMLElement {
  return within(screen.getByRole('group', { name: '저장' })).getByRole('button', { name: '저장' });
}

/** 저장 단추 옆의 글(저장하지 않은 칸, 결과) */
export function saveStatus(): HTMLElement {
  return within(screen.getByRole('group', { name: '저장' })).getByRole('status');
}
