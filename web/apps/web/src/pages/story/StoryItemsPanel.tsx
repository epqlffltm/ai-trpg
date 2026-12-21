// web/apps/web/src/pages/story/StoryItemsPanel.tsx
// 소지품·건네기(D4, Stitch 22번의 왼쪽 열 창). 가진 물건과 수, 설명. 건네기는 장면의 인물을 눌러 한다(인물 메뉴, StoryCastRow).
// 즉흥 물건(F27, 키가 found:이름)은 "주운 물건"으로 표시하고 하나씩 버릴 수 있다. 판의 물건은 버리지 못한다.
// 물건의 그림(F28-a)을 이름 앞에 보인다. 즉흥 물건에는 내가 그림을 올려 붙인다(F28-b).

import { Button, Notice } from '@ai-trpg/ui';
import type { StoryState, StoryView } from '../../api/story';
import { ImagePicker } from '../../components/ImagePicker';
import { ItemThumb } from '../../components/images/ItemThumb';
import { heldItems } from './storyActions';
import { foundProblem, useFoundItems } from './useFoundItems';

type Props = { sessionId: string; view: StoryView; state: StoryState; disabled: boolean };

export function StoryItemsPanel({ sessionId, view, state, disabled }: Props) {
  const items = heldItems(view, state.items, state.found_images);
  const { drop, picture } = useFoundItems(sessionId);
  return (
    <>
      {items.length === 0 ? <p className="empty-state">가진 물건이 없습니다.</p> : null}
      <ul className="plain-list story-items" aria-label="가진 물건">
        {items.map((item) => (
          <li key={item.id}>
            <ItemThumb imageId={item.imageId} />
            <strong>{item.name}</strong> × {item.count}
            {item.found ? <span className="hint"> · 주운 물건</span> : null}
            {item.description ? <p className="hint">{item.description}</p> : null}
            {item.found && !disabled ? (
              <ImagePicker label={`${item.name} 그림`} imageId={item.imageId} onChange={(imageId) => picture.mutate({ item: item.id, imageId })} />
            ) : null}
            {item.found ? (
              <Button variant="quiet" aria-label={`${item.name} 하나 버리기`} disabled={disabled || drop.isPending} onClick={() => drop.mutate(item.id)}>
                버리기
              </Button>
            ) : null}
          </li>
        ))}
      </ul>
      {drop.isError ? <Notice tone="error">{foundProblem(drop.error)}</Notice> : null}
      {picture.isError ? <Notice tone="error">{foundProblem(picture.error)}</Notice> : null}
      <p className="hint">건네기는 장면의 인물을 눌러 합니다.</p>
    </>
  );
}
