// web/apps/web/src/pages/chat/studio/characters/CodesTab.tsx
// 캐릭터의 그림 코드 탭(C6, 이미지 코드 F28). 대화에 쓸 그림을 올리고 이름·설명·고르는 방식을 정한다.
// 모델은 답에 {img:코드} 를 쓰고 화면이 그 그림을 그린다. 표정 그림(캐릭터 그림 탭)과는 따로다.

import { useState } from 'react';
import type { AssetCharacterDetail } from '../../../../api/types';
import { ImageLibraryEditor } from '../../../../components/images/ImageLibraryEditor';
import { libraryDraft, libraryHints, toLibraryBody, type LibraryRow } from '../../../../components/images/imageLibrary';
import { CharacterForm } from './CharacterForm';
import { useCharacterSave } from './useCharacterSave';

export function CodesTab({ character }: { character: AssetCharacterDetail }) {
  const [rows, setRows] = useState<LibraryRow[]>(() => libraryDraft(character.images));
  const saving = useCharacterSave(character.id);
  const hints = libraryHints(rows);

  async function submit() {
    const saved = await saving.save(toLibraryBody(rows));
    if (saved) setRows(libraryDraft(saved.images));
  }

  return (
    <CharacterForm label="그림 코드" busy={saving.busy} problem={saving.problem} saved={saving.saved} blocked={Object.keys(hints).length > 0} onSubmit={submit}>
      <ImageLibraryEditor rows={rows} hints={hints} onChange={setRows} />
    </CharacterForm>
  );
}
