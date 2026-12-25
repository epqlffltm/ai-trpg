// web/apps/web/src/api/referenceCredits.ts
// 참고 자료의 출처 목록(#1338). 서술과 대화에 섞이는 바깥 자료(D&D SRD 5.1, 위키백과)가 어디서 왔는지다.
// 게임 서버가 내준다. chat 과 story 서버도 같은 데이터 파일을 넣으므로 하나만 부른다. 로그인하지 않아도 부른다.

import type { components as Trpg } from './generated/trpg';
import { apiRequest } from './http';

export type ReferenceCredits = Trpg['schemas']['ReferenceCredits'];
export type SourceCredit = Trpg['schemas']['SourceCreditItem'];
export type CreditedPage = Trpg['schemas']['CreditedPageItem'];

export function fetchReferenceCredits(signal?: AbortSignal): Promise<ReferenceCredits> {
  return apiRequest<ReferenceCredits>('/api/v1/game/references/credits', signal ? { signal } : {});
}
