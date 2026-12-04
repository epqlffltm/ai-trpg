// web/apps/web/src/payments/WebOnlyPurchase.tsx
// 크레딧을 사는 길(충전, 결제창과 카드 등록에서 돌아오는 주소)을 앱에서는 열지 않는다(storePolicy.ts).
// 단추는 감췄어도 주소로 바로 오거나(링크, 뒤로 가기) 남은 기록으로 올 수 있다. 그때는 지갑으로 보낸다.

import type { ReactNode } from 'react';
import { Navigate } from 'react-router';
import { sellsCredits } from './storePolicy';

export function WebOnlyPurchase({ children }: { children: ReactNode }) {
  if (!sellsCredits()) return <Navigate to="/wallet" replace />;
  return children;
}
