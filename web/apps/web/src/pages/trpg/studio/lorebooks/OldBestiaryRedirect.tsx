// web/apps/web/src/pages/trpg/studio/lorebooks/OldBestiaryRedirect.tsx
// 예전 몬스터 모음의 주소(/trpg/studio/bestiaries/…)를 로어북으로 보낸다(F9). 몬스터 모음은 같은 id 의 로어북이 되었다.
// 북마크와 예전 링크가 404 가 되지 않게 한다.

import { Navigate, useParams } from 'react-router';
import { studioPath } from '../studioKinds';

export function OldBestiaryRedirect() {
  const { bestiaryId } = useParams();
  return <Navigate to={studioPath('lorebooks', bestiaryId === undefined ? undefined : encodeURIComponent(bestiaryId))} replace />;
}
