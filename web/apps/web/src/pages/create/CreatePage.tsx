// web/apps/web/src/pages/create/CreatePage.tsx
// 만들기의 입구(Stitch 12번, F6). 왼쪽 메뉴 열의 "만들기"와 아래 탭 바의 "만들기"가 여기로 온다.
// 위에 "내 작품"(서비스 셋을 섞은 목록, MixedWorksSection). 오른쪽 위 "+ 새로 만들기"를 누르면 만들 것의 카드가 펼쳐진다:
// 작품의 카드 넷(TRPG 시나리오, TRPG 캠페인, 캐릭터, 스토리 세계), 그 아래 TRPG 의 재료 카드 셋(룰북, 세계관, 로어북).
// 카드를 누르면 그것을 새로 만드는 화면으로 간다.

import { Button } from '@ai-trpg/ui';
import { useState } from 'react';
import { Link } from 'react-router';
import { MATERIAL_CARDS, WORK_CARDS, type CreateCard } from './createTargets';
import { MixedWorksSection } from './MixedWorksSection';

export function CreatePage() {
  const [creating, setCreating] = useState(false);
  return (
    <main className="page create-page">
      <div className="create-page__head">
        <h1>만들기</h1>
        <Button aria-expanded={creating} aria-controls="create-new" onClick={() => setCreating((open) => !open)}>
          + 새로 만들기
        </Button>
      </div>
      {creating ? <NewCards /> : null}
      <MixedWorksSection onCreate={() => setCreating(true)} />
    </main>
  );
}

/** 새로 만들 것의 카드(작품과 재료) */
function NewCards() {
  return (
    <div id="create-new">
      <section aria-labelledby="create-works">
        <h2 id="create-works" className="create-page__title">
          새로 만들기
        </h2>
        <ul className="create-cards" aria-label="새로 만들 작품">
          {WORK_CARDS.map((card) => (
            <CreateCardItem key={card.key} card={card} />
          ))}
        </ul>
      </section>
      <section aria-labelledby="create-materials">
        <h2 id="create-materials" className="create-page__title">
          시나리오의 재료
        </h2>
        <ul className="create-cards" aria-label="새로 만들 재료">
          {MATERIAL_CARDS.map((card) => (
            <CreateCardItem key={card.key} card={card} />
          ))}
        </ul>
      </section>
    </div>
  );
}

function CreateCardItem({ card }: { card: CreateCard }) {
  return (
    <li className={`create-card create-card--${card.service}`}>
      <Link to={card.to} className="create-card__link">
        <span className="create-card__mark" aria-hidden="true">
          {card.title.slice(0, 1)}
        </span>
        <span className="create-card__tag" aria-hidden="true">
          {card.tag}
        </span>
        <span className="create-card__title">{card.title}</span>
        <span className="create-card__line">{card.line}</span>
      </Link>
    </li>
  );
}
