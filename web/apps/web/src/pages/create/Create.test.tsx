// web/apps/web/src/pages/create/Create.test.tsx
// 만들기의 입구(Stitch 12번, F6): 서비스 셋을 섞은 "내 작품" 목록(최근에 고친 것부터, 종류 칩)과
// "+ 새로 만들기"로 펼치는 카드(작품 넷, 재료 셋)가 저마다 새로 만드는 화면으로 가는지 본다.
// JSON 으로 세계관 넣기는 없앴다(F10).

import { screen, within } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { describe, expect, it } from 'vitest';
import { REFRESH_PATH } from '../../api/refresh';
import { installFakeFetch, json, tokens } from '../../test/fakeFetch';
import { renderApp } from '../../test/renderApp';
import { mixWorks, toMixed } from './mixedWorks';

function base64Url(text: string): string {
  const bytes = new TextEncoder().encode(text);
  return btoa(String.fromCharCode(...bytes)).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
}

function accessToken(roles: string[]): string {
  return `${base64Url('{"alg":"RS256"}')}.${base64Url(JSON.stringify({ sub: 'u1', roles }))}.sig`;
}

const PAGE = { items: [], total: 0 };

function work(id: string, name: string, updated_at: string) {
  return { id, name, title: name, updated_at, visibility: 'private', latest_version: null, hidden_at: null, start_count: 0, heart_count: 0 };
}

function scenario(id: string, title: string, updated_at: string) {
  return { id, title, updated_at, start_count: 0, heart_count: 0, unlisted: false, published_at: '2026-12-01T00:00:00Z' };
}

function signedIn({ roles = [], mine = true }: { roles?: string[]; mine?: boolean } = {}) {
  installFakeFetch({
    [`POST ${REFRESH_PATH}`]: () => json(200, tokens(accessToken(roles))),
    'GET /api/v1/auth/me': () => json(200, { nickname: '모험가', public_id: 'u1' }),
    'GET /api/v1/billing/wallet': () => json(200, { paid: '0', free: '0', total: '0', next_expiry: null }),
    'GET /api/v1/notification/me/notifications/unread-count': () => json(200, { unread: 0 }),
    'GET /api/v1/asset/characters': () => json(200, mine ? { items: [work('c1', '하람', '2026-12-20T00:00:00Z')], total: 1 } : PAGE),
    'GET /api/v1/asset/worlds': () => json(200, mine ? { items: [work('w1', '소금 시장의 밤', '2026-12-21T00:00:00Z')], total: 1 } : PAGE),
    'GET /api/v1/game/scenarios': () => json(200, mine ? { items: [scenario('s1', '꺼진 등대', '2026-12-19T00:00:00Z')], total: 1 } : PAGE),
  });
}

async function openCards(name: string) {
  renderApp('/create');
  await userEvent.click(await screen.findByRole('button', { name: '+ 새로 만들기' }));
  return within(await screen.findByRole('list', { name }));
}

describe('만들기의 입구', () => {
  it('내 작품을 서비스를 섞어 최근에 고친 것부터 보인다', async () => {
    signedIn();
    renderApp('/create');

    const list = within(await screen.findByRole('list', { name: '내 작품 목록' }));
    expect(await list.findAllByRole('link', { name: /고치기/ })).toHaveLength(3);
    expect(list.getAllByRole('link').map((link) => link.getAttribute('aria-label'))).toEqual([
      '소금 시장의 밤 고치기',
      '하람 고치기',
      '꺼진 등대 고치기',
    ]);
    expect(list.getByRole('link', { name: '꺼진 등대 고치기' })).toHaveAttribute('href', '/trpg/studio/scenarios/s1');
  });

  it('종류 칩으로 거른다', async () => {
    signedIn();
    renderApp('/create');
    const list = within(await screen.findByRole('list', { name: '내 작품 목록' }));
    await list.findByRole('link', { name: '하람 고치기' });

    await userEvent.click(within(screen.getByRole('group', { name: '작품의 종류' })).getByRole('button', { name: '캐릭터' }));

    expect(list.getAllByRole('link').map((link) => link.getAttribute('aria-label'))).toEqual(['하람 고치기']);
  });

  it('작품이 없으면 그렇다고 하고 새로 만들기를 연다', async () => {
    signedIn({ mine: false });
    renderApp('/create');

    expect(await screen.findByText(/아직 만든 작품이 없어요/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole('button', { name: '새로 만들기' }));
    expect(await screen.findByRole('list', { name: '새로 만들 작품' })).toBeInTheDocument();
  });

  it('작품 카드 넷이 저마다 새로 만드는 화면으로 간다', async () => {
    signedIn();
    const works = await openCards('새로 만들 작품');
    expect(works.getAllByRole('link').map((link) => link.getAttribute('href'))).toEqual([
      '/trpg/studio/scenarios/new',
      '/trpg/studio/campaigns/new',
      '/chat/studio/characters/new',
      '/story/studio/worlds/new',
    ]);
  });

  it('재료 카드를 누르면 그 재료를 새로 만드는 화면이다', async () => {
    signedIn();
    const materials = await openCards('새로 만들 재료');
    await userEvent.click(materials.getByRole('link', { name: /로어북/ }));

    expect(await screen.findByRole('heading', { name: '새 로어북 만들기' })).toBeInTheDocument();
  });

  it('운영자에게도 JSON 으로 넣기는 없고, 내 작품 모두 보기로 가는 길이 있다', async () => {
    signedIn({ roles: ['operator'] });
    const works = await openCards('새로 만들 작품');
    expect(works.queryByRole('link', { name: 'JSON 으로 세계관 넣기' })).toBeNull();
    expect(screen.getByRole('link', { name: '내 작품 모두 보기' })).toHaveAttribute('href', '/me?tab=creator');
  });
});

describe('섞은 목록의 순수한 함수', () => {
  it('최근에 고친 것부터, 고른 종류만', () => {
    const base = { visibility: 'public' as const, latest_version: 1 };
    const a = toMixed('character', [{ ...base, id: 'a', name: 'A', updated_at: '2026-01-02' }], (id) => `/c/${id}`);
    const b = toMixed('world', [{ ...base, id: 'b', name: 'B', updated_at: '2026-01-03' }], (id) => `/w/${id}`);

    expect(mixWorks([a, b], undefined).map((item) => item.name)).toEqual(['B', 'A']);
    expect(mixWorks([a, b], 'character')).toEqual([{ kind: 'character', id: 'a', name: 'A', updatedAt: '2026-01-02', status: '공개 중', to: '/c/a' }]);
  });
});
