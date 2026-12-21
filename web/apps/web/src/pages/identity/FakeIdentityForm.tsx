// web/apps/web/src/pages/identity/FakeIdentityForm.tsx
// 시험용 본인확인 창(VITE_IDENTITY_PROVIDER=fake). 인증 서버의 가짜 업체에 맞춘다. 실제 휴대폰 인증이 아니다.
// "인증하기" 단추 하나다(F2). 사용자가 생일이나 식별값을 고르지 못한다. 나이를 속이거나 계정을 늘리지 못하게 한다.
// 식별값은 쓰는 곳이 정한다(회원의 본인인증 A3 은 계정마다의 값, 보호자의 동의 A4 는 보호자의 값). 생일은 가짜 업체가 정하고
// 기본은 성인이다. 다른 나이는 운영자가 인증 서버의 관리 명령(set_fake_birth_date)으로만 적는다.
// 실제 업체도 마지막에 글자 하나를 넘긴다(받는 쪽은 같다).

import { Button } from '@ai-trpg/ui';
import { fakeIdentityToken } from './identityProvider';

type Props = {
  di: string;
  /** 창의 한 줄 설명 */
  note: string;
  submitLabel: string;
  busy: boolean;
  onToken: (token: string) => void;
};

export function FakeIdentityForm({ di, note, submitLabel, busy, onToken }: Props) {
  return (
    <section className="checkout" aria-label="시험용 본인확인">
      <h3>시험용 본인확인</h3>
      <p className="hint">{note}</p>
      <div className="form-actions">
        <Button busy={busy} onClick={() => onToken(fakeIdentityToken(di))}>
          {submitLabel}
        </Button>
      </div>
    </section>
  );
}
