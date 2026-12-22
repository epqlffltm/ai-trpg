// web/apps/web/src/components/LongHint.tsx
// 긴 안내문(F8). 첫 줄(lead)만 보이고, 나머지는 "자세히"를 눌러야 펼쳐진다. 탭마다 머리에 붙던 긴 설명을 짧게 한다.

import type { ReactNode } from 'react';

type Props = { lead: string; children: ReactNode };

export function LongHint({ lead, children }: Props) {
  return (
    <div className="long-hint">
      <p className="hint">{lead}</p>
      <details className="long-hint__more">
        <summary>자세히</summary>
        <p className="hint">{children}</p>
      </details>
    </div>
  );
}
