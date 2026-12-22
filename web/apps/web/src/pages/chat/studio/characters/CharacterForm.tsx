// web/apps/web/src/pages/chat/studio/characters/CharacterForm.tsx
// 캐릭터의 탭 하나의 폼 틀(C6). 위에 실패, 아래에 저장 단추와 "저장했습니다."를 둔다. 칸과 보내기는 탭이 맡는다.
// 작업 공간(WorkspaceSaveProvider) 안이면 저장 단추 대신 칸으로 등록하고, 위의 저장 하나가 고친 칸만 저장한다(F6).
// 시나리오 고치기(B9)의 폼 틀과 같은 모양이다.

import { Button } from '@ai-trpg/ui';
import { useRef, type FormEvent, type ReactNode, type SyntheticEvent } from 'react';
import type { FormProblem } from '../../../../auth/problem';
import { ProblemNotice } from '../../../../components/ProblemNotice';
import { useWorkspaceForm } from '../../../../components/workspace/WorkspaceSave';

type Props = {
  /** 폼의 이름(탭의 이름) */
  label: string;
  busy: boolean;
  problem: FormProblem | undefined;
  saved: boolean;
  /** 칸에 고칠 것이 있어 보내지 않는다 */
  blocked: boolean;
  onSubmit: () => void | Promise<unknown>;
  children: ReactNode;
  /** 저장 옆의 단추(지우기 같은 것) */
  actions?: ReactNode;
};

export function CharacterForm({ label, busy, problem, saved, blocked, onSubmit, children, actions }: Props) {
  const workspace = useWorkspaceForm({ label, blocked, problem, onSubmit });
  const own = useRef<HTMLDivElement>(null);

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!blocked) void onSubmit();
  }

  // 작업 공간 안에서는 입력과 단추 누름을 고침으로 센다(저장은 위의 저장 하나가 한다)
  function touched(event: SyntheticEvent<HTMLFormElement>) {
    const target = event.target as HTMLElement;
    // 단추가 아닌 곳의 누름과, 아래의 이 폼 자신의 단추(지우기 같은 것)는 고침이 아니다
    if (event.type === 'click' && (!target.closest('button') || own.current?.contains(target))) return;
    workspace.markDirty();
  }

  return (
    <form onSubmit={submit} onInputCapture={touched} onChangeCapture={touched} onClickCapture={touched} noValidate aria-label={label}>
      <ProblemNotice problem={problem} />
      {children}
      <div className="form-actions" ref={own}>
        {workspace.inWorkspace ? null : (
          <Button type="submit" busy={busy} disabled={blocked}>
            저장
          </Button>
        )}
        {actions}
        {saved ? (
          <span className="hint" role="status">
            저장했습니다.
          </span>
        ) : null}
      </div>
    </form>
  );
}
