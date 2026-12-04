// web/apps/web/src/payments/StorePolicy.test.tsx
// 앱 빌드(VITE_AUTH_TRANSPORT=app)에서는 크레딧을 사는 길을 열지 않는다(storePolicy.ts). 구글 플레이 앱 안에서
// 토스 결제창을 보이면 안 된다(#431 전까지). 단추를 감추고, 주소로 와도 지갑으로 보내고, 잔액·쿠폰·주문은 그대로다.
// 웹 빌드는 그대로 연다.

import { screen, within } from '@testing-library/react';
import { afterEach, describe, expect, it, vi } from 'vitest';
import type { AppAuthPlugin } from '../api/appAuth';
import { installFakeFetch, json, tokens } from '../test/fakeFetch';
import { openAccountMenu } from '../test/accountMenu';
import { renderApp } from '../test/renderApp';
import { sellsCredits } from './storePolicy';

type CapacitorGlobal = { Capacitor?: { Plugins?: { AppAuth?: Partial<AppAuthPlugin> } } };

const BALANCE = { paid: '80', free: '10', total: '90', next_expiry: null };

function signedInApp() {
  vi.stubEnv('VITE_AUTH_TRANSPORT', 'app');
  // 앱에서는 갱신을 네이티브 플러그인이 한다
  (globalThis as CapacitorGlobal).Capacitor = {
    Plugins: { AppAuth: { refresh: () => Promise.resolve({ status: 200, body: tokens('a1') }) } },
  };
  return installFakeFetch({
    'GET /api/v1/auth/me': () => json(200, { nickname: '모험가', public_id: '00000000-0000-4000-8000-000000000001' }),
    'GET /api/v1/billing/wallet': () => json(200, BALANCE),
    'GET /api/v1/billing/wallet/entries': () => json(200, { entries: [], next_before: null }),
  });
}

afterEach(() => {
  vi.unstubAllEnvs();
  delete (globalThis as CapacitorGlobal).Capacitor;
});

describe('앱에서는 크레딧을 사는 길을 열지 않는다', () => {
  it('앱 빌드면 팔지 않고, 웹 빌드면 판다', () => {
    expect(sellsCredits()).toBe(true);
    vi.stubEnv('VITE_AUTH_TRANSPORT', 'app');
    expect(sellsCredits()).toBe(false);
  });

  it('지갑에는 잔액과 쿠폰이 있고 충전 단추와 자동 충전은 없다. 내 메뉴에도 충전이 없다', async () => {
    const { seen } = signedInApp();
    renderApp('/wallet');

    const balance = within(await screen.findByRole('region', { name: '잔액' }));
    expect(await balance.findByText('90')).toBeInTheDocument();
    expect(balance.getByRole('link', { name: '주문 내역' })).toBeInTheDocument();
    expect(screen.queryByRole('link', { name: '충전하기' })).toBeNull();
    expect(screen.getByRole('textbox', { name: /쿠폰/ })).toBeInTheDocument();
    // 자동 충전(카드 등록과 자동 결제)은 그리지도 부르지도 않는다
    expect(seen.some((request) => request.url.includes('/billing/auto-charge'))).toBe(false);

    const menu = await openAccountMenu();
    expect(menu.getByRole('link', { name: '출석' })).toBeInTheDocument();
    expect(menu.queryByRole('link', { name: '충전' })).toBeNull();
  });

  it.each(['/wallet/charge', '/wallet/charge/return?orderId=x', '/wallet/card/return'])('주소로 와도(%s) 지갑으로 보낸다', async (path) => {
    const { seen } = signedInApp();
    renderApp(path);

    expect(await screen.findByRole('heading', { name: '지갑', level: 1 })).toBeInTheDocument();
    // 상품표나 결제창을 부르지 않는다
    expect(seen.some((request) => request.url.includes('/billing/products') || request.url.includes('/billing/orders'))).toBe(false);
  });
});
