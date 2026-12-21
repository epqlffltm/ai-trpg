// web/apps/web/src/pages/story/studio/WorldBasicsTab.tsx
// 세계관의 기본 탭(D7): 이름, 장르, 태그, 등급, 공개 범위, 대표 그림, 참고 자료의 허용. 지우기도 여기에 둔다.

import { Checkbox, SelectField, TextField } from '@ai-trpg/ui';
import { ShareAddress } from '../../../components/ShareAddress';
import { useState } from 'react';
import type { StoryWorldDetail } from '../../../api/storyWorlds';
import { ImagePicker } from '../../../components/ImagePicker';
import { CharacterForm as StudioForm } from '../../chat/studio/characters/CharacterForm';
import { GenreSelect } from '../../chat/studio/characters/GenreSelect';
import { DeleteWorldButton } from './DeleteWorldButton';
import { useWorldSave } from './useWorldSave';
import { NAME_MAX, toWorldBasicsBody, worldBasicsDraft, worldBasicsHints, type WorldBasicsDraft, type WorldRating, type WorldVisibility } from './worldBasicsForm';

const RATINGS: Record<WorldRating, string> = { all: '전체 이용가', adult: '성인용' };
const VISIBILITIES: Record<WorldVisibility, string> = {
  private: '비공개(나만 시작한다)',
  public: '공개(게시한 판으로 누구나 시작한다)',
  unlisted: '링크 공개(목록에 없고 주소를 아는 사람이 시작한다)',
};

export function WorldBasicsTab({ world }: { world: StoryWorldDetail }) {
  const [draft, setDraft] = useState<WorldBasicsDraft>(() => worldBasicsDraft(world));
  const saving = useWorldSave(world.id);
  const hints = worldBasicsHints(draft);
  const fields = saving.problem?.fields ?? {};

  function update(changes: Partial<WorldBasicsDraft>) {
    setDraft((current) => ({ ...current, ...changes }));
  }

  async function submit() {
    const saved = await saving.save(toWorldBasicsBody(draft));
    if (saved) setDraft(worldBasicsDraft(saved));
  }

  return (
    <StudioForm
      label="기본"
      busy={saving.busy}
      problem={saving.problem}
      saved={saving.saved}
      blocked={Object.keys(hints).length > 0}
      onSubmit={() => void submit()}
      actions={<DeleteWorldButton worldId={world.id} name={world.name} />}
    >
      <TextField label="이름" name="name" maxLength={NAME_MAX} value={draft.name} onChange={(event) => update({ name: event.target.value })} error={hints.name} />
      <GenreSelect value={draft.genre} error={fields.genre} onChange={(genre) => update({ genre })} where="장면" />
      <TextField label="태그(쉼표로 나눈다)" name="tags" value={draft.tags} onChange={(event) => update({ tags: event.target.value })} error={hints.tags} />
      <SelectField
        label="등급"
        name="rating"
        value={draft.rating}
        onChange={(event) => update({ rating: event.target.value as WorldRating })}
        error={fields.rating}
        hint="성인용은 본인인증으로 성인 확인을 한 사람만 고를 수 있습니다. 전체 이용가 세계관에는 성인 등급 캐릭터를 넣지 못합니다."
      >
        {Object.entries(RATINGS).map(([rating, label]) => (
          <option key={rating} value={rating}>
            {label}
          </option>
        ))}
      </SelectField>
      <SelectField
        label="공개 범위"
        name="visibility"
        value={draft.visibility}
        onChange={(event) => update({ visibility: event.target.value as WorldVisibility })}
        error={fields.visibility}
        hint="공개해도 게시한 판이 있어야 목록에 나옵니다. 링크 공개는 목록과 검색에 나오지 않습니다. 지금은 운영자만 공개나 링크 공개로 둘 수 있습니다."
      >
        {Object.entries(VISIBILITIES).map(([visibility, label]) => (
          <option key={visibility} value={visibility}>
            {label}
          </option>
        ))}
      </SelectField>
      {world.visibility === 'unlisted' && world.latest_version !== null ? <ShareAddress path={`/story/worlds/${world.id}`} /> : null}
      <ImagePicker label="대표 그림" imageId={draft.imageId} onChange={(imageId) => update({ imageId })} hint="목록과 소개에 나오는 그림입니다. 저장해야 붙습니다." />
      <Checkbox
        label="참고 자료를 켤 수 있게 하기"
        description="세션을 하는 사람이 바깥 자료(D&D SRD, 위키백과)를 장면에 함께 쓰게 켤 수 있습니다. 게시해야 판에 들어갑니다. 이 세계관에 맞지 않는 자료라면 꺼 두세요."
        checked={draft.referencesAllowed}
        onChange={(event) => update({ referencesAllowed: event.target.checked })}
      />
      <Checkbox
        label="주운 물건을 소지품에 넣게 하기"
        description="이야기 속에서 집어 든 소품(시계, 조약돌 같은 것)을 사용자가 소지품에 넣을 수 있습니다. 이야기의 물건과 같은 이름은 막고, 조건과 엔딩에는 쓰이지 않습니다."
        checked={draft.foundItemsAllowed}
        onChange={(event) => update({ foundItemsAllowed: event.target.checked })}
      />
    </StudioForm>
  );
}
