// web/apps/web/src/payments/storePolicy.ts
// 이 화면에서 크레딧을 사는 길(충전, 카드 등록, 자동 충전)을 열지 정한다. 순수한 함수다.
//
// 앱(Capacitor 로 감싼 화면, 구글 플레이)에서는 열지 않는다. 플레이 앱 안에서 디지털 재화(크레딧)를 팔려면
// 구글 결제를 써야 한다. 한국의 사용자 선택 결제로 토스를 함께 보이려면 따로 등록해야 한다(claude 문서의
// 모바일 결제 검토, #431). 둘 다 아직 없으므로, 앱에서는 충전으로 가는 단추를 감추고 길(라우트)도 막는다.
// 다른 곳에서 사라고 이끄는 글도 보이지 않는다(플레이의 외부 결제 유도 금지). 잔액, 원장, 주문, 청약철회, 쿠폰, 출석은 그대로다.
// 앱인지는 빌드할 때 정한다(VITE_AUTH_TRANSPORT=app, api/appAuth.ts). 기기를 묻지 않아 웹에서 연 앱 빌드도 같다.

import { usesAppAuth } from '../api/appAuth';

/** 이 화면에서 크레딧을 살 수 있는가. 앱 빌드면 아니다. 시험이 바꿀 수 있게 부를 때마다 읽는다 */
export function sellsCredits(): boolean {
  return !usesAppAuth();
}
