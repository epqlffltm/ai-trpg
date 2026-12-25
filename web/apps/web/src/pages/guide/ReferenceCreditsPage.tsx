// web/apps/web/src/pages/guide/ReferenceCreditsPage.tsx
// 참고 자료의 출처(/guide/references, #1338). 이용 가이드의 "출처와 라이선스"와 참고 자료 켜기의 설명에서 온다.
// 서술과 대화에 섞이는 바깥 자료(D&D SRD 5.1, 위키백과)마다 출처 표시의 글과 라이선스를 보인다.
// 위키백과는 줄마다 원문이 달라, 문서의 제목에 원문의 주소를 걸어 접어 둔다. 로그인하지 않아도 열린다.

import { Button, Notice } from '@ai-trpg/ui';
import { useQuery } from '@tanstack/react-query';
import { Link } from 'react-router';
import { fetchReferenceCredits, type SourceCredit } from '../../api/referenceCredits';
import { licenseName, pageNote, pagesSummary, sourceName } from './referenceCreditsView';

function referenceCreditsQuery() {
  return {
    queryKey: ['trpg', 'references', 'credits'],
    queryFn: ({ signal }: { signal: AbortSignal }) => fetchReferenceCredits(signal),
    // 데이터 파일은 배포할 때만 바뀐다. 화면을 오가며 다시 읽지 않는다
    staleTime: Infinity,
  };
}

export function ReferenceCreditsPage() {
  const credits = useQuery(referenceCreditsQuery());
  return (
    <main className="page page--medium">
      <h1>참고 자료의 출처</h1>
      <p className="hint">
        참고 자료를 켠 판과 대화에는 아래의 바깥 자료에서 고른 글이 서술에 섞입니다. 글은 줄이고 한국어로 옮긴 것입니다.
      </p>
      {credits.isPending ? <p aria-busy="true">불러오는 중</p> : null}
      {credits.isError ? (
        <Notice tone="error">
          출처 목록을 불러오지 못했습니다.{' '}
          <Button variant="quiet" onClick={() => void credits.refetch()}>
            다시 시도
          </Button>
        </Notice>
      ) : null}
      {credits.data?.sources.map((credit) => (
        <SourceBlock key={credit.source} credit={credit} />
      ))}
      <p className="hint">
        <Link to="/guide">이용 가이드로</Link>
      </p>
    </main>
  );
}

function SourceBlock({ credit }: { credit: SourceCredit }) {
  const headingId = `credit-${credit.source}`;
  const summary = pagesSummary(credit);
  return (
    <section className="page-section" aria-labelledby={headingId}>
      <h2 id={headingId}>{sourceName(credit)}</h2>
      <p>라이선스: {licenseName(credit)}</p>
      <p lang="en">{credit.attribution}</p>
      {summary ? (
        <details className="guide-item">
          <summary>{summary}</summary>
          <ul className="plain-list">
            {credit.pages.map((page) => (
              <li key={page.url}>
                <a href={page.url} target="_blank" rel="noopener noreferrer">
                  {page.name}
                </a>{' '}
                <span className="hint">({pageNote(page)})</span>
              </li>
            ))}
          </ul>
        </details>
      ) : null}
    </section>
  );
}
