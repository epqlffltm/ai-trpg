// web/apps/web/src/pages/create/MixedWorksSection.tsx
// 만들기 입구(F6)의 "내 작품": TRPG 시나리오, 캐릭터, 스토리 세계를 한 목록으로 섞어 최근에 고친 것부터 보인다.
// 위에 종류 칩(TRPG, 캐릭터, 스토리. 고르지 않으면 전체). 줄마다 종류, 이름, 공개 상태, 고친 때, "고치기"(그 작품의 작업 공간).
// 서비스마다 최근에 고친 앞의 한 쪽만 읽는다. 다 보려면 마이페이지의 내 작품으로 간다.

import { Button, ChipGroup, Notice } from '@ai-trpg/ui';
import { useInfiniteQuery, useQuery } from '@tanstack/react-query';
import { useState } from 'react';
import { Link } from 'react-router';
import { formatDate } from '../../format/dateTime';
import { characterPath } from '../chat/studio/characters/characterPaths';
import { myCharactersQuery } from '../chat/studio/characters/characterQueries';
import { myTabPath } from '../me/myTabs';
import { scenarioWork } from '../me/works/myWorksView';
import { worldPath } from '../story/studio/worldPaths';
import { myWorldsQuery } from '../story/studio/worldQueries';
import { myScenariosQuery } from '../trpg/studio/scenarios/scenarioQueries';
import { studioPath } from '../trpg/studio/studioKinds';
import { KIND_CHIPS, KIND_LABELS, mixWorks, toMixed, type MixedWork, type WorkKind } from './mixedWorks';

export function MixedWorksSection({ onCreate }: { onCreate: () => void }) {
  const [kind, setKind] = useState<WorkKind | undefined>(undefined);
  const characters = useInfiniteQuery(myCharactersQuery('updated'));
  const worlds = useQuery(myWorldsQuery('updated'));
  const scenarios = useQuery(myScenariosQuery('updated'));
  const queries = [characters, worlds, scenarios];
  const pending = queries.some((query) => query.isPending);
  const failed = queries.some((query) => query.isError);
  const lists = [
    toMixed('scenario', (scenarios.data?.items ?? []).map(scenarioWork), (id) => studioPath('scenarios', id)),
    toMixed('character', characters.data?.pages[0]?.items ?? [], characterPath),
    toMixed('world', worlds.data?.items ?? [], worldPath),
  ];
  const works = mixWorks(lists, kind);
  const empty = !pending && !failed && mixWorks(lists, undefined).length === 0;

  return (
    <section aria-labelledby="create-mine" className="mixed-works">
      <h2 id="create-mine" className="create-page__title">
        내 작품
      </h2>
      <ChipGroup label="작품의 종류" chips={KIND_CHIPS} selected={kind} onChange={setKind} />
      {pending ? <p aria-busy="true">불러오는 중</p> : null}
      {failed ? (
        <Notice tone="error">
          내 작품을 다 불러오지 못했습니다.{' '}
          <Button variant="quiet" onClick={() => queries.forEach((query) => void query.refetch())}>
            다시 시도
          </Button>
        </Notice>
      ) : null}
      {empty ? (
        <p className="empty-state">
          아직 만든 작품이 없어요.{' '}
          <Button variant="quiet" onClick={onCreate}>
            새로 만들기
          </Button>
        </p>
      ) : null}
      {!pending && !empty && works.length === 0 ? <p className="empty-state">이 종류의 작품이 없습니다.</p> : null}
      <ul className="plain-list mixed-works__list" aria-label="내 작품 목록">
        {works.map((work) => (
          <MixedWorkRow key={`${work.kind}-${work.id}`} work={work} />
        ))}
      </ul>
      <p>
        <Link to={myTabPath('creator')}>내 작품 모두 보기</Link>
      </p>
    </section>
  );
}

function MixedWorkRow({ work }: { work: MixedWork }) {
  return (
    <li className="mixed-works__row">
      <span className={`mixed-works__kind mixed-works__kind--${work.kind}`}>{KIND_LABELS[work.kind]}</span>
      <span className="mixed-works__name">{work.name}</span>
      <span className="hint mixed-works__meta">
        {work.status} · <time dateTime={work.updatedAt}>{formatDate(work.updatedAt)}</time> 고침
      </span>
      <Link to={work.to} className="ui-button ui-button--secondary" aria-label={`${work.name} 고치기`}>
        고치기
      </Link>
    </li>
  );
}
