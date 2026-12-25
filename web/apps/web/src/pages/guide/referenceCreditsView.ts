// web/apps/web/src/pages/guide/referenceCreditsView.ts
// 참고 자료의 출처 화면이 쓰는 글. 순수한 함수다. 서버가 준 자료의 이름과 라이선스의 이름을 사람이 읽는 말로 바꾼다.

import type { CreditedPage, SourceCredit } from '../../api/referenceCredits';

const SOURCE_NAMES: Record<string, string> = {
  srd51: 'D&D SRD 5.1',
  wikipedia: '위키백과',
};

const LICENSE_NAMES: Record<string, string> = {
  'CC-BY-4.0': 'CC BY 4.0',
  'CC-BY-SA-4.0': 'CC BY-SA 4.0',
};

const EDITION_NAMES: Record<string, string> = {
  ko: '한국어판',
  en: '영어판',
};

/** 자료의 이름. 모르는 자료면 서버가 준 이름 그대로다 */
export function sourceName(credit: SourceCredit): string {
  return SOURCE_NAMES[credit.source] ?? credit.source;
}

/** 라이선스의 이름. 모르는 것이면 서버가 준 이름 그대로다 */
export function licenseName(credit: SourceCredit): string {
  return LICENSE_NAMES[credit.license] ?? credit.license;
}

/** 원문 하나의 꼬리말. 언어판과 받은 판의 번호다 */
export function pageNote(page: CreditedPage): string {
  const edition = EDITION_NAMES[page.lang] ?? page.lang;
  return `${edition}, 판 ${page.revision_id}`;
}

/** 원문의 목록을 여는 줄. 문서가 없으면(SRD) null 이다 */
export function pagesSummary(credit: SourceCredit): string | null {
  return credit.pages.length > 0 ? `원문 ${credit.pages.length}개 보기` : null;
}
