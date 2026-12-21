// web/apps/web/src/pages/guardian/guardianPresets.ts
// 보호자의 시험용 본인확인 창(A4)의 식별값. 회원의 것(A3)과 달라야 회원 본인으로 막히지 않는다.
// 보호자의 나이는 가짜 업체가 정한다(기본 성인). 성년 전 보호자는 인증 서버의 set_fake_birth_date --di dev-guardian 로 시험한다.

export const GUARDIAN_FAKE_DI = 'dev-guardian';
