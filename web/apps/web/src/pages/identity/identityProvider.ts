// web/apps/web/src/pages/identity/identityProvider.ts
// 본인확인 업체의 갈래. 인증 서버에 꽂힌 업체(IDENTITY_PROVIDER)에 맞춰 빌드할 때 고른다(VITE_IDENTITY_PROVIDER). 순수한 함수다.
//
//   - fake(기본): 인증 서버의 가짜 업체에 맞춘 시험용 창. 글자는 fake:<사람 식별값> 이다. 생일은 가짜 업체가 정한다(F2)
//     (auth-server/accounts/identity_providers.py). 로컬과 CI 의 인증 서버가 가짜다. 운영의 인증 서버는 가짜를 쓰지 않는다
//   - none: 창을 띄우지 않고 지금은 본인인증을 할 수 없다고 알린다(실제 업체가 붙기 전의 운영)
// 실제 업체(NICE, KCB 같은 곳)는 계약한 뒤 더한다. 그때 이 갈래에 하나가 늘고, 글자를 내는 흐름(useVerifyIdentity)은 그대로다.

export type ProviderKind = 'fake' | 'none';

export function providerKind(value: string | undefined = import.meta.env.VITE_IDENTITY_PROVIDER as string | undefined): ProviderKind {
  if (value === undefined || value === '' || value === 'fake') return 'fake';
  return 'none';
}

/** 사람 식별값에 쓸 수 없는 글자(서버의 FAKE_TOKEN 은 영문, 숫자, + / = _ - 로 1~128 자) */
const DI_CHARS = /[^A-Za-z0-9+/=_-]/g;
const DI_MAX = 128;

/** 계정마다의 식별값. 같은 계정이면 늘 같아 한 사람 한 계정을 시험할 수 있다. 인증 서버의 set_fake_birth_date --user 와 같다 */
export function defaultFakeDi(publicId: string): string {
  return `dev-${publicId}`.replace(DI_CHARS, '').slice(0, DI_MAX);
}

/** 가짜 업체의 글자. 생일은 담지 않는다 */
export function fakeIdentityToken(di: string): string {
  return `fake:${di}`;
}
