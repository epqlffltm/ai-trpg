// web/apps/web/src/pages/story/StoryFoundItems.test.tsx
// 즉흥 물건(F27). 가지의 끝인 답의 제안에 [넣기]·[두기], 실패면 서버의 글, 소지품에 "주운 물건"과 버리기. 순수한 함수.

import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { afterEach, describe, expect, it, vi } from 'vitest';
import { REFRESH_PATH } from '../../api/refresh';
import type { StoryMessage, StorySession, StoryState } from '../../api/story';
import { installFakeFetch, json, tokens, type SeenRequest } from '../../test/fakeFetch';
import { renderApp } from '../../test/renderApp';
import { castOut, storyView } from '../../test/storyFixtures';
import { foundItemName, heldItems } from './storyActions';
import { offeredAt } from './StoryFoundOffer';

const SESSION = '00000000-0000-4000-8000-00000000ab01';
const WORLD = '00000000-0000-4000-8000-00000000bb01';
const M = (n: number) => `00000000-0000-4000-8000-0000000fb0${n}`;
const AT = '2026-10-27T03:00:00Z';
const STORY = '/api/v1/story';

const VIEW = storyView({ cast: [castOut('mina', '미나')], slots: [{ id: 'evening', name: '저녁', start_hour: 18 }], places: [{ id: 'park', name: '공원', description: '', image_id: null, backgrounds: {} }] });

function state(items: Record<string, number> = {}): StoryState {
  return { minutes: 0, day: 1, slot: 'evening', place: 'park', items, affection: {}, companions: [], choosing: null, ending: null, cast: ['mina'] };
}

function message(n: number, role: string, extra: Partial<StoryMessage> = {}): StoryMessage {
  return { id: M(n), parent_id: n === 1 ? null : M(n - 1), role, content: '', status: 'complete', segments: [], cast: [], created_at: AT, edited: false, alternatives: [M(n)], ...extra };
}

const OFFER = { name: '낡은 회중시계', note: '벤치 위에서', status: 'offered' as const };
const ANSWER = message(2, 'assistant', { segments: [{ speaker: 'mina', text: '그거 예쁘네.' }], found_item: OFFER });

function session(messages: StoryMessage[], items: Record<string, number> = {}): StorySession {
  return {
    id: SESSION,
    title: '여름 학교',
    world: { id: WORLD, version: 1, name: '여름 학교', image_id: null, rating: 'all', genre: 'fantasy', document: {} },
    view: VIEW,
    model: { slug: 'luna', display_name: 'Luna', vendor: 'openai', grade: 'standard', retires_on: null, usable: true },
    messages,
    state: state(items),
    references_allowed: false,
    references_enabled: false,
    created_at: AT,
    updated_at: AT,
  } as StorySession;
}

function signedIn(current: () => StorySession, routes: Record<string, (request: SeenRequest) => Response> = {}) {
  return installFakeFetch({
    [`POST ${REFRESH_PATH}`]: () => json(200, tokens('a1')),
    'GET /api/v1/auth/me': () => json(200, { nickname: '모험가' }),
    'GET /api/v1/billing/wallet': () => json(200, { paid: '0', free: '0', total: '0', next_expiry: null }),
    'GET /api/v1/notification/me/notifications/unread-count': () => json(200, { unread: 0 }),
    [`GET ${STORY}/conversations`]: () => json(200, { items: [], total: 0 }),
    [`GET ${STORY}/conversations/${SESSION}`]: () => json(200, current()),
    ...routes,
  });
}

function bodies(seen: SeenRequest[], method: string, url: string): unknown[] {
  return seen.filter((request) => request.method === method && request.url === url).map((request) => request.body);
}

afterEach(() => {
  vi.restoreAllMocks();
});

describe('즉흥 물건', () => {
  it('끝의 답의 제안을 넣으면 보내고 세션을 다시 읽는다', async () => {
    let taken = false;
    const { seen } = signedIn(
      () => (taken ? session([message(1, 'user'), { ...ANSWER, found_item: { ...OFFER, status: 'taken' } }], { 'found:낡은 회중시계': 1 }) : session([message(1, 'user'), ANSWER])),
      {
        [`POST ${STORY}/messages/${M(2)}/found-item`]: () => {
          taken = true;
          return json(200, { found_item: { ...OFFER, status: 'taken' }, state: state({ 'found:낡은 회중시계': 1 }) });
        },
      },
    );
    renderApp(`/story/sessions/${SESSION}`);

    const offer = await screen.findByRole('region', { name: '주운 물건' });
    expect(within(offer).getByText('낡은 회중시계')).toBeInTheDocument();
    await userEvent.click(within(offer).getByRole('button', { name: '넣기' }));

    expect(bodies(seen, 'POST', `${STORY}/messages/${M(2)}/found-item`)).toEqual([{ take: true }]);
    await vi.waitFor(() => expect(screen.queryByRole('region', { name: '주운 물건' })).toBeNull());
  });

  it('넣지 못하면 서버의 글을 보인다', async () => {
    signedIn(() => session([message(1, 'user'), ANSWER]), {
      [`POST ${STORY}/messages/${M(2)}/found-item`]: () => json(422, { detail: '소지품이 가득 찼습니다. 버리거나 건넨 뒤에 주울 수 있습니다.', code: 'found_full' }),
    });
    renderApp(`/story/sessions/${SESSION}`);

    await userEvent.click(await screen.findByRole('button', { name: '넣기' }));

    expect(await screen.findByText('소지품이 가득 찼습니다. 버리거나 건넨 뒤에 주울 수 있습니다.')).toBeInTheDocument();
  });

  it('소지품에 주운 물건을 표시하고 하나씩 버린다', async () => {
    const { seen } = signedIn(() => session([message(1, 'user')], { 'found:조약돌': 2 }), {
      [`POST ${STORY}/conversations/${SESSION}/found-items/drop`]: () => json(200, state({ 'found:조약돌': 1 })),
    });
    renderApp(`/story/sessions/${SESSION}`);

    await userEvent.click((await screen.findAllByRole('button', { name: '소지품·건네기' }))[0] as HTMLElement);
    const items = screen.getByRole('list', { name: '가진 물건' });
    expect(within(items).getByText('조약돌')).toBeInTheDocument();
    expect(within(items).getByText(/주운 물건/)).toBeInTheDocument();
    await userEvent.click(within(items).getByRole('button', { name: '조약돌 하나 버리기' }));

    expect(bodies(seen, 'POST', `${STORY}/conversations/${SESSION}/found-items/drop`)).toEqual([{ item: 'found:조약돌' }]);
  });
});

describe('즉흥 물건의 순수한 함수', () => {
  it('끝의 답의 고르지 않은 제안만 고르고, 이름에서 앞머리를 뗀다', () => {
    expect(offeredAt([message(1, 'user'), ANSWER])).toEqual({ messageId: M(2), name: '낡은 회중시계', note: '벤치 위에서' });
    expect(offeredAt([ANSWER, message(3, 'user')])).toBeNull();
    expect(offeredAt([message(1, 'user'), { ...ANSWER, found_item: { ...OFFER, status: 'left' } }])).toBeNull();
    expect(foundItemName('found:시계')).toBe('시계');
    expect(heldItems({ items: [] }, { 'found:시계': 1, odd: 2 })).toEqual([
      { id: 'found:시계', name: '시계', count: 1, description: '', found: true, imageId: null },
      { id: 'odd', name: 'odd', count: 2, description: '', found: false, imageId: null },
    ]);
  });
});
