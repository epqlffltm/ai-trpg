// web/apps/web/src/pages/chat/conversation/DialogueFormat.test.tsx
// 대사·지문 형식(F25). 글을 조각으로 나누기, 별표로 감싸기, 대사창이 조각을 그리는 모양, 입력칸의 별표 단추.

import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { detail, ID, message, signedIn } from '../../../test/chatFixtures';
import { renderApp } from '../../../test/renderApp';
import { formatSpans, wrapInStars } from './dialogueFormat';

afterEach(() => {
  vi.restoreAllMocks();
});

describe('formatSpans', () => {
  it('별표는 지문, 큰따옴표는 대사, 나머지는 그대로다', () => {
    expect(formatSpans('*창밖을 본다* "비가 오네요." 그렇죠?')).toEqual([
      { kind: 'action', text: '창밖을 본다' },
      { kind: 'plain', text: ' ' },
      { kind: 'dialogue', text: '"비가 오네요."' },
      { kind: 'plain', text: ' 그렇죠?' },
    ]);
    expect(formatSpans('“어서 와.”')).toEqual([{ kind: 'dialogue', text: '“어서 와.”' }]);
  });

  it('기호가 없거나 짝이 없으면 나누지 않는다', () => {
    expect(formatSpans('그냥 말이에요.')).toEqual([{ kind: 'plain', text: '그냥 말이에요.' }]);
    expect(formatSpans('별 하나 * 남음 "닫지 않음')).toEqual([{ kind: 'plain', text: '별 하나 * 남음 "닫지 않음' }]);
    expect(formatSpans('**')).toEqual([{ kind: 'plain', text: '**' }]);
  });

  it('굵게는 별표만 떼고, 짝은 줄을 넘지 않는다', () => {
    expect(formatSpans('**중요** 해요')).toEqual([{ kind: 'plain', text: '중요 해요' }]);
    expect(formatSpans('*첫 줄\n둘째 줄*')).toEqual([{ kind: 'plain', text: '*첫 줄\n둘째 줄*' }]);
  });
});

describe('wrapInStars', () => {
  it('고른 글을 감싸고 그 글을 고른 채로 둔다', () => {
    expect(wrapInStars('웃는다 안녕', 0, 3)).toEqual({ text: '*웃는다* 안녕', selectionStart: 1, selectionEnd: 4 });
  });

  it('고른 것이 없으면 커서 자리에 ** 를 넣고 그 사이에 커서를 둔다', () => {
    expect(wrapInStars('안녕 ', 3, 3)).toEqual({ text: '안녕 **', selectionStart: 4, selectionEnd: 4 });
  });
});

describe('대사창의 형식', () => {
  it('답과 내 말은 지문과 대사를 나눠 그리고, 행동 말은 그대로다', async () => {
    const messages = [message(1, 'assistant', '*고개를 든다* "왔어요?"'), message(2, 'user', '*손을 흔든다*'), message(3, 'action', '*공원*에 갔다.')];
    signedIn({}, () => detail({ messages }));
    renderApp(`/chat/conversations/${ID}`);

    const answer = within((await screen.findByText('고개를 든다')).closest('li') as HTMLElement);
    expect(answer.getByText('고개를 든다').tagName).toBe('EM');
    expect(answer.getByText('"왔어요?"')).toHaveClass('chat-format__dialogue');
    expect(screen.getByText('손을 흔든다')).toHaveClass('chat-format__action');
    expect(screen.getByText('*공원*에 갔다.')).toHaveClass('chat-message__content');
  });

  it('별표 단추는 고른 글을 감싸고 입력칸으로 돌아간다', async () => {
    signedIn();
    renderApp(`/chat/conversations/${ID}`);

    const box = (await screen.findByRole('textbox', { name: '보낼 말' })) as HTMLTextAreaElement;
    await userEvent.type(box, '웃는다');
    box.setSelectionRange(0, 3);
    await userEvent.click(screen.getByRole('button', { name: '고른 글을 별표로 감싸기(지문)' }));

    expect(box).toHaveValue('*웃는다*');
    expect(box).toHaveFocus();
    expect([box.selectionStart, box.selectionEnd]).toEqual([1, 4]);
  });
});
