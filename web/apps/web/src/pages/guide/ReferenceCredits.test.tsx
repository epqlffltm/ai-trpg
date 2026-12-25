// web/apps/web/src/pages/guide/ReferenceCredits.test.tsx
// 참고 자료의 출처(/guide/references, #1338). 로그인하지 않아도 열리고, 자료마다 라이선스와 출처 표시의 글을 보인다.
// 위키백과는 문서마다 원문으로 가는 링크를 접어 둔다. 이용 가이드와 참고 자료 켜기에서 이 화면으로 온다.

import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import type { ReferenceCredits } from '../../api/referenceCredits';
import { REFRESH_PATH } from '../../api/refresh';
import { installFakeFetch, json } from '../../test/fakeFetch';
import { renderApp } from '../../test/renderApp';
import { licenseName, pageNote, pagesSummary, sourceName } from './referenceCreditsView';

const CREDITS_PATH = '/api/v1/game/references/credits';
const SRD = { source: 'srd51', license: 'CC-BY-4.0', attribution: 'This work includes material taken from the SRD 5.1.', pages: [] };
const CARRACK = { name: 'Carrack', lang: 'en', url: 'https://en.wikipedia.org/wiki/Carrack', revision_id: 1380000001 };
const SAILING_SHIP = { name: '범선', lang: 'ko', url: 'https://ko.wikipedia.org/wiki/%EB%B2%94%EC%84%A0', revision_id: 40000002 };
const WIKIPEDIA = {
  source: 'wikipedia',
  license: 'CC-BY-SA-4.0',
  attribution: 'This work includes text adapted from Wikipedia articles.',
  pages: [CARRACK, SAILING_SHIP],
};
const CREDITS: ReferenceCredits = { sources: [SRD, WIKIPEDIA] };

function signedOut(credits: () => Response) {
  return installFakeFetch({
    [`POST ${REFRESH_PATH}`]: () => json(401, { detail: 'no cookie' }),
    [`GET ${CREDITS_PATH}`]: credits,
  });
}

describe('참고 자료의 출처', () => {
  it('로그인하지 않아도 자료마다 라이선스와 출처 표시의 글이 보인다', async () => {
    signedOut(() => json(200, CREDITS));
    renderApp('/guide/references');

    expect(await screen.findByRole('heading', { level: 1, name: '참고 자료의 출처' })).toBeInTheDocument();
    const srd = within(await screen.findByRole('region', { name: 'D&D SRD 5.1' }));
    expect(srd.getByText('라이선스: CC BY 4.0')).toBeInTheDocument();
    expect(srd.getByText(SRD.attribution)).toBeInTheDocument();
    // SRD 는 문서 하나라 원문의 목록이 없다
    expect(srd.queryByRole('link')).toBeNull();

    const wikipedia = within(screen.getByRole('region', { name: '위키백과' }));
    expect(wikipedia.getByText('라이선스: CC BY-SA 4.0')).toBeInTheDocument();
    expect(wikipedia.getByText(WIKIPEDIA.attribution)).toBeInTheDocument();
  });

  it('위키백과는 문서마다 원문으로 가는 링크를 접어 두고, 새 창으로 연다', async () => {
    signedOut(() => json(200, CREDITS));
    renderApp('/guide/references');

    const wikipedia = within(await screen.findByRole('region', { name: '위키백과' }));
    const first = wikipedia.getByRole('link', { name: 'Carrack', hidden: true });
    expect(first).not.toBeVisible();
    await userEvent.click(wikipedia.getByText('원문 2개 보기'));
    expect(first).toBeVisible();
    expect(wikipedia.getAllByRole('link').map((link) => [link.textContent, link.getAttribute('href')])).toEqual(
      WIKIPEDIA.pages.map((page) => [page.name, page.url]),
    );
    expect(first).toHaveAttribute('target', '_blank');
    expect(first).toHaveAttribute('rel', 'noopener noreferrer');
    expect(wikipedia.getByText('(영어판, 판 1380000001)')).toBeInTheDocument();
    expect(wikipedia.getByText('(한국어판, 판 40000002)')).toBeInTheDocument();
  });

  it('불러오지 못하면 알리고, 다시 시도하면 읽는다', async () => {
    let calls = 0;
    signedOut(() => {
      calls += 1;
      return calls === 1 ? json(503, { detail: 'down' }) : json(200, CREDITS);
    });
    renderApp('/guide/references');

    expect(await screen.findByText(/출처 목록을 불러오지 못했습니다/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: '다시 시도' }));
    expect(await screen.findByRole('region', { name: '위키백과' })).toBeInTheDocument();
  });

  it('이용 가이드에서 이 화면으로 온다', async () => {
    signedOut(() => json(200, CREDITS));
    renderApp('/guide');

    const link = await screen.findByRole('link', { name: '참고 자료의 출처' });
    expect(link).toHaveAttribute('href', '/guide/references');
    await userEvent.click(link);
    expect(await screen.findByRole('heading', { level: 1, name: '참고 자료의 출처' })).toBeInTheDocument();
  });
});

describe('출처 화면의 글', () => {
  it('아는 자료와 라이선스는 읽는 말로, 모르는 것은 받은 이름 그대로 보인다', () => {
    expect([sourceName(SRD), licenseName(SRD)]).toEqual(['D&D SRD 5.1', 'CC BY 4.0']);
    expect([sourceName(WIKIPEDIA), licenseName(WIKIPEDIA)]).toEqual(['위키백과', 'CC BY-SA 4.0']);
    const other = { ...SRD, source: 'other', license: 'CC0-1.0' };
    expect([sourceName(other), licenseName(other)]).toEqual(['other', 'CC0-1.0']);
  });

  it('원문의 꼬리말은 언어판과 받은 판이고, 원문이 없으면 여는 줄도 없다', () => {
    expect(pageNote(CARRACK)).toBe('영어판, 판 1380000001');
    expect(pageNote({ ...CARRACK, lang: 'ja' })).toBe('ja, 판 1380000001');
    expect([pagesSummary(SRD), pagesSummary(WIKIPEDIA)]).toEqual([null, '원문 2개 보기']);
  });
});
