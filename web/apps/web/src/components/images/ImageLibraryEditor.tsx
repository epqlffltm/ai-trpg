// web/apps/web/src/components/images/ImageLibraryEditor.tsx
// 작품의 그림 목록(이미지 코드, F28)을 고치는 칸. 그림을 올리면 줄이 하나 생기고, 저장하면 서버가 코드를 짓는다.
// 줄마다 작은 그림, 코드(저장 뒤), 글에 넣을 자리표시, 이름, 설명, 고르는 방식(자동·직접), 빼기.
// 자동이면 모델이 설명을 보고 고른다. 직접이면 제작자가 시작 상황이나 이벤트 글에 자리표시를 넣는다(모델의 목록에 가지 않는다).

import { Button, SelectField, TextField } from '@ai-trpg/ui';
import { useId, useState, type ChangeEvent } from 'react';
import { uploadImage } from '../../api/images';
import type { FormProblem } from '../../auth/problem';
import { describeUploadProblem, IMAGE_ACCEPT, imageFileProblem } from '../imageFile';
import { ProblemNotice } from '../ProblemNotice';
import { ItemThumb } from './ItemThumb';
import { IMAGE_LIBRARY_MAX, newRow, placeholderOf, type ImageMode, type LibraryRow } from './imageLibrary';

type Props = { rows: LibraryRow[]; hints: Record<string, string>; onChange: (rows: LibraryRow[]) => void };

export function ImageLibraryEditor({ rows, hints, onChange }: Props) {
  const inputId = useId();
  const [busy, setBusy] = useState(false);
  const [problem, setProblem] = useState<FormProblem | undefined>();

  async function add(event: ChangeEvent<HTMLInputElement>) {
    const files = Array.from(event.target.files ?? []);
    event.target.value = '';
    const early = files.map(imageFileProblem).find(Boolean);
    if (early) {
      setProblem({ message: early });
      return;
    }
    setBusy(true);
    setProblem(undefined);
    try {
      const added: LibraryRow[] = [];
      for (const file of files) added.push(newRow((await uploadImage(file)).id));
      onChange([...rows, ...added]);
    } catch (error) {
      setProblem(describeUploadProblem(error));
    } finally {
      setBusy(false);
    }
  }

  const change = (key: string, patch: Partial<LibraryRow>) => onChange(rows.map((row) => (row.key === key ? { ...row, ...patch } : row)));

  return (
    <div className="image-library">
      <p className="hint">
        그림을 올리면 저장할 때 코드가 붙습니다. 자동은 모델이 설명을 보고 고르고, 직접은 시작 상황이나 이벤트 글에 자리표시를 넣습니다. {IMAGE_LIBRARY_MAX}개까지입니다.
      </p>
      {hints.list ? <p className="ui-field__error">{hints.list}</p> : null}
      {rows.length === 0 ? <p className="empty-state">아직 그림이 없습니다.</p> : null}
      <ul className="plain-list image-library__rows" aria-label="그림 목록">
        {rows.map((row, index) => (
          <li key={row.key} className="image-library__row">
            <ItemThumb imageId={row.imageId} />
            <div className="image-library__fields">
              <p className="hint">{row.code ? `코드 ${row.code} · 글에는 ${placeholderOf(row)}` : '저장하면 코드가 붙습니다'}</p>
              <TextField label={`${index + 1}번 그림의 이름`} value={row.name} onChange={(event) => change(row.key, { name: event.target.value })} error={hints[row.key]} />
              <TextField label={`${index + 1}번 그림의 설명`} value={row.description} onChange={(event) => change(row.key, { description: event.target.value })} />
              <SelectField label={`${index + 1}번 그림을 고르는 방식`} value={row.mode} onChange={(event) => change(row.key, { mode: event.target.value as ImageMode })}>
                <option value="auto">자동(모델이 설명을 보고 고름)</option>
                <option value="manual">직접(글에 자리표시를 넣음)</option>
              </SelectField>
              <Button variant="quiet" aria-label={`${index + 1}번 그림 빼기`} onClick={() => onChange(rows.filter((entry) => entry.key !== row.key))}>
                빼기
              </Button>
            </div>
          </li>
        ))}
      </ul>
      <label className="ui-field__label" htmlFor={inputId}>
        그림 더하기
      </label>
      <input id={inputId} type="file" accept={IMAGE_ACCEPT} multiple disabled={busy} onChange={(event) => void add(event)} />
      {busy ? <span aria-busy="true"> 올리는 중</span> : null}
      <ProblemNotice problem={problem} />
    </div>
  );
}
