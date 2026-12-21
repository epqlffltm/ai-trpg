// web/apps/web/src/pages/story/studio/worldBasicsForm.ts
// 세계관의 기본 탭(이름, 장르, 태그, 등급, 공개 범위, 대표 그림, 참고 자료의 허용)의 입력. 순수한 함수다.
// 장르는 반드시 하나다(비울 수 없다). 장면과 소개 화면의 테마를 정한다.
// 상한은 서버와 같다(asset-server/app/worlds/models.py 의 이름과 태그는 캐릭터와 같다). 태그는 쉼표로 나눠 한 칸에 적는다.

import type { StoryWorldDetail, StoryWorldUpdate } from '../../../api/storyWorlds';
import type { AssetGenre } from '../../../api/types';
import { NAME_MAX, parseTags, TAG_MAX, TAGS_MAX } from '../../chat/studio/characters/basicsForm';

export { NAME_MAX };

export type WorldRating = StoryWorldDetail['rating'];
export type WorldVisibility = StoryWorldDetail['visibility'];

// referencesAllowed: 세션에 참고 자료(SRD 5.1, 위키백과)를 켜게 해도 되는가(#1338). 게시한 판에 굳는다
// foundItemsAllowed: 사용자가 판에 없는 소품을 주워 소지품에 넣게 해도 되는가(즉흥 물건, F27). 처음에는 켜져 있다
export type WorldBasicsDraft = {
  name: string;
  genre: AssetGenre;
  tags: string;
  rating: WorldRating;
  visibility: WorldVisibility;
  imageId: string | null;
  referencesAllowed: boolean;
  foundItemsAllowed: boolean;
};

export function worldBasicsDraft(world: StoryWorldDetail): WorldBasicsDraft {
  return {
    name: world.name,
    genre: world.genre,
    tags: world.tags.join(', '),
    rating: world.rating,
    visibility: world.visibility,
    imageId: world.image_id ?? null,
    referencesAllowed: world.references_allowed,
    foundItemsAllowed: world.found_items_allowed,
  };
}

/** 이름의 문제. 없으면 undefined */
export function worldNameHint(name: string): string | undefined {
  const trimmed = name.trim();
  if (trimmed === '') return '이름을 적어 주세요.';
  return trimmed.length > NAME_MAX ? `이름은 ${NAME_MAX}자까지입니다.` : undefined;
}

/** 보내기 전에 알릴 것. 칸 이름(서버의 칸 이름) → 글 */
export function worldBasicsHints(draft: WorldBasicsDraft): Record<string, string> {
  const hints: Record<string, string> = {};
  const name = worldNameHint(draft.name);
  if (name) hints.name = name;
  const tags = parseTags(draft.tags);
  if (tags.length > TAGS_MAX) hints.tags = `태그는 ${TAGS_MAX}개까지입니다.`;
  else if (tags.some((tag) => tag.length > TAG_MAX)) hints.tags = `태그 하나는 ${TAG_MAX}자까지입니다.`;
  return hints;
}

/** 기본 탭의 칸만 보낸다. 힌트가 없을 때만 부른다 */
export function toWorldBasicsBody(draft: WorldBasicsDraft): StoryWorldUpdate {
  return {
    name: draft.name.trim(),
    genre: draft.genre,
    tags: parseTags(draft.tags),
    rating: draft.rating,
    visibility: draft.visibility,
    image_id: draft.imageId,
    references_allowed: draft.referencesAllowed,
    found_items_allowed: draft.foundItemsAllowed,
  };
}
