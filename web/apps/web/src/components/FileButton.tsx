// web/apps/web/src/components/FileButton.tsx
// 그림 올리기의 단추 하나(F37). 브라우저 기본 파일 칸("파일 선택 / 선택된 파일 없음")을 숨기고 둘째 단추 모양의 글만 보인다.
// 파일 칸은 화면에서만 숨기고 키보드와 화면 읽기 프로그램에는 남긴다(.visually-hidden). 단추 글은 그 칸의 label 이다.
// 올리는 동안은 고른 파일의 이름을 보인다. 올리기와 검사는 쓰는 쪽(onFiles)이 한다.

import { useId, useState, type ChangeEvent } from 'react';

type Props = {
  /** 단추의 글. 파일 칸의 이름이기도 하다 */
  text: string;
  accept: string;
  /** 올리는 중이면 누르지 못한다 */
  busy: boolean;
  multiple?: boolean;
  /** 파일 칸의 id. 바깥의 label 이 이 칸을 가리킬 때 넘긴다 */
  id?: string;
  /** 고른 파일. 칸은 비운 뒤에 넘긴다(같은 파일을 다시 고를 수 있다) */
  onFiles: (files: File[]) => void;
};

export function FileButton({ text, accept, busy, multiple = false, id, onFiles }: Props) {
  const ownId = useId();
  const inputId = id ?? ownId;
  const [names, setNames] = useState('');

  function choose(event: ChangeEvent<HTMLInputElement>) {
    const files = [...(event.target.files ?? [])];
    event.target.value = '';
    if (files.length === 0) return;
    setNames(files.map((file) => file.name).join(', '));
    onFiles(files);
  }

  return (
    <span className="file-button">
      <input id={inputId} className="visually-hidden" type="file" accept={accept} multiple={multiple} disabled={busy} onChange={choose} />
      <label htmlFor={inputId} className="ui-button ui-button--secondary">
        {text}
      </label>
      {busy ? (
        <span className="hint" aria-busy="true">
          올리는 중{names ? `: ${names}` : ''}
        </span>
      ) : null}
    </span>
  );
}
