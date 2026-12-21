// web/apps/web/src/pages/story/useFoundItems.ts
// 즉흥 물건(F27)의 [넣기]·[두기]와 버리기, 그림 붙이기(F28-b). 모델을 부르지 않고 청구하지 않는다. 마치면 세션을 다시 읽는다(상태와 답의 제안).
// 실패의 글은 서버의 detail 이다(소지품이 가득 찼습니다…). 닿지 못했으면 연결을 확인하라고 한다.

import { useMutation, useQueryClient } from '@tanstack/react-query';
import { ApiError } from '../../api/errors';
import { decideStoryFoundItem, dropStoryFoundItem, pictureStoryFoundItem } from '../../api/story';
import { storySessionKey } from './storyQueries';

/** 실패의 한 줄 */
export function foundProblem(error: unknown): string {
  if (error instanceof ApiError) return error.message;
  return '서버에 닿지 못했습니다. 연결을 확인하고 다시 시도하세요.';
}

export function useFoundItems(sessionId: string) {
  const queryClient = useQueryClient();
  const reread = () => queryClient.invalidateQueries({ queryKey: storySessionKey(sessionId) });
  const decide = useMutation({
    mutationFn: ({ messageId, take }: { messageId: string; take: boolean }) => decideStoryFoundItem(messageId, take),
    onSettled: reread,
  });
  const drop = useMutation({ mutationFn: (item: string) => dropStoryFoundItem(sessionId, item), onSettled: reread });
  const picture = useMutation({
    mutationFn: ({ item, imageId }: { item: string; imageId: string | null }) => pictureStoryFoundItem(sessionId, item, imageId),
    onSettled: reread,
  });
  return { decide, drop, picture };
}
