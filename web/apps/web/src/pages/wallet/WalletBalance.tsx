// web/apps/web/src/pages/wallet/WalletBalance.tsx
// 지갑의 잔액(Stitch 22번). 골드와 실버의 큰 카드 둘, 합, 곧 사라질 실버, 충전(A7)과 주문 내역(A8)의 단추, 출석(A9)으로 가는 띠.
// 서버가 준 글자를 그대로 보인다.

import { Button, Notice } from '@ai-trpg/ui';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router';
import { formatDateTime } from '../../format/dateTime';
import { useNow } from '../../hooks/useNow';
import { walletProblemText } from './walletProblem';
import { walletQuery } from './walletQueries';
import { expiryText } from './walletView';
import { sellsCredits } from '../../payments/storePolicy';

const MINUTE_MS = 60_000;

export function WalletBalance() {
  const wallet = useQuery(walletQuery());
  const now = useNow(MINUTE_MS);
  return (
    <section className="page-section wallet-balance" aria-labelledby="balance-heading">
      <h2 id="balance-heading">잔액</h2>
      {wallet.isPending ? <p aria-busy="true">불러오는 중</p> : null}
      {wallet.isError ? (
        <Notice tone="error">
          {walletProblemText(wallet.error)}{' '}
          <Button variant="quiet" onClick={() => void wallet.refetch()}>
            다시 시도
          </Button>
        </Notice>
      ) : null}
      {wallet.data ? (
        <>
          <dl className="balance">
            <div className="balance__item balance__item--gold">
              <dt>골드</dt>
              <dd>
                {wallet.data.paid}
                <span className="balance__unit" aria-hidden="true">
                  G
                </span>
              </dd>
            </div>
            <div className="balance__item balance__item--silver">
              <dt>실버</dt>
              <dd>
                {wallet.data.free}
                <span className="balance__unit" aria-hidden="true">
                  S
                </span>
              </dd>
            </div>
            <div className="balance__item balance__item--total">
              <dt>합</dt>
              <dd>{wallet.data.total}</dd>
            </div>
          </dl>
          {wallet.data.next_expiry ? (
            <p className="hint">
              곧 사라질 {expiryText(wallet.data, now)}({formatDateTime(wallet.data.next_expiry.expires_at)})
            </p>
          ) : null}
          <p className="wallet-balance__actions">
            {sellsCredits() ? (
              <Link className="ui-button ui-button--primary" to="/wallet/charge">
                충전하기
              </Link>
            ) : null}
            <Link className="ui-button ui-button--secondary" to="/wallet/orders">
              주문 내역
            </Link>
          </p>
          <Link className="wallet-attendance" to="/wallet/attendance" aria-label="출석">
            <span className="wallet-attendance__title">출석</span>
            <span className="wallet-attendance__line">매일 출석하고 실버를 받으세요</span>
          </Link>
        </>
      ) : null}
    </section>
  );
}
