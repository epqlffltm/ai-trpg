// web/apps/web/src/pages/story/studio/WorldImagesTab.tsx
// 세계관의 그림 코드 탭(D7, 이미지 코드 F28). 세션에 쓸 그림을 올리고 이름·설명·고르는 방식을 정한다.
// 모델은 말 조각에 {img:코드} 를 쓰고 화면이 그 그림을 그린다. 직접이면 이벤트 장면 글에 자리표시를 넣는다.

import { useState } from 'react';
import type { StoryWorldDetail } from '../../../api/storyWorlds';
import { ImageLibraryEditor } from '../../../components/images/ImageLibraryEditor';
import { libraryDraft, libraryHints, toLibraryBody, type LibraryRow } from '../../../components/images/imageLibrary';
import { CharacterForm as StudioForm } from '../../chat/studio/characters/CharacterForm';
import { useWorldSave } from './useWorldSave';

export function WorldImagesTab({ world }: { world: StoryWorldDetail }) {
  const [rows, setRows] = useState<LibraryRow[]>(() => libraryDraft(world.images));
  const saving = useWorldSave(world.id);
  const hints = libraryHints(rows);

  async function submit() {
    const saved = await saving.save(toLibraryBody(rows));
    if (saved) setRows(libraryDraft(saved.images));
  }

  return (
    <StudioForm label="그림 코드" busy={saving.busy} problem={saving.problem} saved={saving.saved} blocked={Object.keys(hints).length > 0} onSubmit={submit}>
      <ImageLibraryEditor rows={rows} hints={hints} onChange={setRows} />
    </StudioForm>
  );
}
