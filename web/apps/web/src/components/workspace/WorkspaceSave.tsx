// web/apps/web/src/components/workspace/WorkspaceSave.tsx
// 작업 공간의 한 번에 저장(F6). 작품 하나를 고치는 화면(시나리오, 캐릭터, 세계관)이 WorkspaceSaveProvider 로 감싸면
// 탭의 폼 틀(ScenarioForm, CharacterForm)이 저마다의 저장 단추 대신 여기에 칸으로 등록하고, 위의 저장 하나가 고친 칸만 차례로 저장한다.
//   - 고쳤는지는 폼 안의 입력(input, change)과 단추 누름으로 안다. 저장이 되면 다시 고치지 않은 것이 된다
//   - 저장의 내용(무엇을 보내는지)은 탭이 그대로 맡는다. 실패는 탭의 위에 보이고, 위의 줄에는 그 칸의 이름이 나온다
//   - 고친 칸이 있는데 페이지를 떠나려 하면 브라우저가 묻는다
// 감싸지 않은 곳(따로 쓰는 폼)에서는 폼 틀이 예전처럼 저마다 저장한다.

import { Button } from '@ai-trpg/ui';
import { createContext, useCallback, useContext, useEffect, useId, useLayoutEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { countDirty, saveInOrder, statusText, type DirtyCounts, type SaveEntry, type SaveResult } from './saveAll';

type Hub = {
  register: (id: string, entry: SaveEntry) => () => void;
  /** 어느 칸의 고침이 바뀌었다(저장 줄을 다시 그린다) */
  changed: () => void;
};

const HubContext = createContext<Hub | null>(null);

type BarState = { counts: DirtyCounts; busy: boolean; result: SaveResult | undefined; saveAll: () => void };

const BarContext = createContext<BarState | null>(null);

export function WorkspaceSaveProvider({ children }: { children: ReactNode }) {
  const entries = useRef(new Map<string, SaveEntry>());
  const [counts, setCounts] = useState<DirtyCounts>({ dirty: 0, blocked: [] });
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<SaveResult | undefined>(undefined);

  const recount = useCallback(() => {
    setCounts(countDirty([...entries.current.values()]));
  }, []);
  const changed = useCallback(() => {
    recount();
    setResult(undefined);
  }, [recount]);
  const register = useCallback((id: string, entry: SaveEntry) => {
    entries.current.set(id, entry);
    const all = entries.current;
    return () => {
      all.delete(id);
    };
  }, []);
  const hub = useMemo(() => ({ register, changed }), [register, changed]);

  const saveAll = useCallback(() => {
    setBusy(true);
    void saveInOrder([...entries.current.values()])
      .then((next) => setResult(next))
      .finally(() => {
        setBusy(false);
        recount();
      });
  }, [recount]);

  useLeaveWarning(counts.dirty > 0);

  return (
    <HubContext.Provider value={hub}>
      <BarContext.Provider value={{ counts, busy, result, saveAll }}>{children}</BarContext.Provider>
    </HubContext.Provider>
  );
}

/** 위 줄의 저장 단추와 그 옆의 글. WorkspaceSaveProvider 안에 둔다 */
export function WorkspaceSaveBar() {
  const bar = useContext(BarContext);
  if (!bar) return null;
  const text = statusText(bar.counts, bar.result);
  // 고친 칸이 없거나, 고친 칸이 모두 고칠 것이 있어 보낼 수 없으면 누를 수 없다
  const nothingToSend = bar.counts.dirty === bar.counts.blocked.length;
  return (
    <div className="workspace-save" role="group" aria-label="저장">
      <Button busy={bar.busy} disabled={nothingToSend} onClick={bar.saveAll}>
        저장
      </Button>
      {text ? (
        <span className="hint" role="status">
          {text}
        </span>
      ) : null}
    </div>
  );
}

/** 고친 칸이 있을 때 페이지를 떠나려 하면 브라우저가 묻게 한다 */
function useLeaveWarning(dirty: boolean) {
  useEffect(() => {
    if (!dirty) return undefined;
    const warn = (event: BeforeUnloadEvent) => event.preventDefault();
    window.addEventListener('beforeunload', warn);
    return () => window.removeEventListener('beforeunload', warn);
  }, [dirty]);
}

type FormOptions = {
  label: string;
  blocked: boolean;
  /** 실패. 저장한 뒤 이것이 비어 있으면 된 것이다 */
  problem: unknown;
  onSubmit: () => void | Promise<unknown>;
};

/**
 * 탭의 폼 틀이 쓴다. 작업 공간 안이면 칸으로 등록하고, 폼에 달 고침 표시(markDirty)를 준다.
 * 작업 공간 밖이면 inWorkspace 가 거짓이고 아무것도 하지 않는다.
 */
export function useWorkspaceForm({ label, blocked, problem, onSubmit }: FormOptions) {
  const hub = useContext(HubContext);
  const id = useId();
  const dirty = useRef(false);
  const latest = useRef({ label, blocked, problem, onSubmit });
  // 등록한 칸은 늘 가장 새 값(막힘, 실패, 보내기)을 본다
  useLayoutEffect(() => {
    latest.current = { label, blocked, problem, onSubmit };
  });

  useEffect(() => {
    if (!hub) return undefined;
    return hub.register(id, {
      label: latest.current.label,
      isDirty: () => dirty.current,
      isBlocked: () => latest.current.blocked,
      save: async () => {
        await latest.current.onSubmit();
        // 실패(problem)는 다음 그리기에 들어온다
        await new Promise((resolve) => setTimeout(resolve, 0));
        const ok = latest.current.problem === undefined;
        if (ok) dirty.current = false;
        return ok;
      },
    });
  }, [hub, id]);

  const markDirty = useCallback(() => {
    if (!hub || dirty.current) return;
    dirty.current = true;
    hub.changed();
  }, [hub]);

  // 고칠 것이 생기거나 사라지면 저장 줄을 다시 센다
  useEffect(() => {
    if (hub && dirty.current) hub.changed();
  }, [hub, blocked]);

  return { inWorkspace: hub !== null, markDirty };
}
