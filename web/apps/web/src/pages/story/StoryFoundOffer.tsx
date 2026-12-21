// web/apps/web/src/pages/story/StoryFoundOffer.tsx
// 답이 제안한 즉흥 물건(F27). "낡은 회중시계를 소지품에 넣을까요? [넣기] [두기]". 가지의 끝인 답에만 보인다(서버도 그것만 받는다).
// 넣을지는 사람이 정한다. 모델의 글만으로는 소지품이 바뀌지 않는다. 답을 받는 중에는 누르지 못한다.

import { Button, Notice } from '@ai-trpg/ui';
import type { StoryMessage } from '../../api/story';
import { foundProblem, useFoundItems } from './useFoundItems';

/** 가지의 끝인 답의 고르지 않은 제안. 없으면 null */
export function offeredAt(messages: StoryMessage[]): { messageId: string; name: string; note: string } | null {
  const last = messages[messages.length - 1];
  const offer = last?.role === 'assistant' ? last.found_item : null;
  if (!last || !offer || offer.status !== 'offered') return null;
  return { messageId: last.id, name: offer.name, note: offer.note ?? '' };
}

export function StoryFoundOffer({ sessionId, messages, busy }: { sessionId: string; messages: StoryMessage[]; busy: boolean }) {
  const offer = offeredAt(messages);
  const { decide } = useFoundItems(sessionId);
  if (!offer) return null;
  const choose = (take: boolean) => decide.mutate({ messageId: offer.messageId, take });
  return (
    <section className="story-found" aria-label="주운 물건">
      <p>
        <strong>{offer.name}</strong>을(를) 소지품에 넣을까요?
        {offer.note ? <span className="hint"> ({offer.note})</span> : null}
      </p>
      <div className="form-actions">
        <Button busy={decide.isPending && decide.variables?.take === true} disabled={busy || decide.isPending} onClick={() => choose(true)}>
          넣기
        </Button>
        <Button variant="quiet" disabled={busy || decide.isPending} onClick={() => choose(false)}>
          두기
        </Button>
      </div>
      {decide.isError ? <Notice tone="error">{foundProblem(decide.error)}</Notice> : null}
    </section>
  );
}
