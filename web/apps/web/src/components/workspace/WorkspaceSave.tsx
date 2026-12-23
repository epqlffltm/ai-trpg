// web/apps/web/src/components/workspace/WorkspaceSave.tsx
// 작업 공간의 한 번에 저장(F6). 작품 하나를 고치는 화면(시나리오, 캐릭터, 세계관)이 WorkspaceSaveProvider 로 감싸면
// 탭의 폼 틀(ScenarioForm, CharacterForm)이 저마다의 저장 단추 대신 여기에 칸으로 등록하고, 위의 저장 하나가 고친 칸만 차례로 저장한다.
//   - 고쳤는지는 칸 값으로 본다(F33). 저장한 때의 값(formSnapshot)과 지금 값이 다르면 고친 것이다. 원래대로 되돌리면 고치지 않은 것이다.
//     단추 누름(줄 더하기, 그림 붙이기 같은 것)은 칸 값에 드러나지 않을 수 있어 누르면 저장할 때까지 고친 것으로 둔다
//   - 저장의 내용(무엇을 보내는지)은 탭이 그대로 맡는다. 실패는 탭의 위에 보이고, 위의 줄에는 그 칸의 이름이 나온다
//   - 고칠 것이 있는 칸의 이름을 누르거나, 그런 칸이 있는데 저장을 누르면 그 탭을 열고 고칠 칸으로 간다(F35)
//   - 고친 칸이 있는데 페이지를 떠나려 하면 브라우저가 묻는다
// 감싸지 않은 곳(따로 쓰는 폼)에서는 폼 틀이 예전처럼 저마다 저장한다.

import { Button } from '@ai-trpg/ui';
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useId,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
  type RefObject,
  type SyntheticEvent,
} from 'react';
import { formSnapshot } from './formSnapshot';
import { blockedEntry, countDirty, saveInOrder, statusParts, type DirtyCounts, type SaveEntry, type SaveResult } from './saveAll';

type Hub = {
  register: (id: string, entry: SaveEntry) => () => void;
  /** 어느 칸의 고침이 바뀌었다(저장 줄을 다시 그린다) */
  changed: () => void;
};

const HubContext = createContext<Hub | null>(null);

type BarState = {
  counts: DirtyCounts;
  busy: boolean;
  result: SaveResult | undefined;
  saveAll: () => void;
  reveal: (label: string) => void;
};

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

  const reveal = useCallback((label: string) => {
    blockedEntry([...entries.current.values()], label)?.reveal();
  }, []);

  const saveAll = useCallback(() => {
    setBusy(true);
    void saveInOrder([...entries.current.values()])
      .then((next) => {
        setResult(next);
        // 고칠 것이 있어 보내지 못한 칸이 있으면 첫 칸으로 간다
        const first = next.blocked[0];
        if (first !== undefined) blockedEntry([...entries.current.values()], first)?.reveal();
      })
      .finally(() => {
        setBusy(false);
        recount();
      });
  }, [recount]);

  useLeaveWarning(counts.dirty > 0);

  return (
    <HubContext.Provider value={hub}>
      <BarContext.Provider value={{ counts, busy, result, saveAll, reveal }}>{children}</BarContext.Provider>
    </HubContext.Provider>
  );
}

/** 위 줄의 저장 단추와 그 옆의 글. WorkspaceSaveProvider 안에 둔다 */
export function WorkspaceSaveBar() {
  const bar = useContext(BarContext);
  if (!bar) return null;
  const parts = statusParts(bar.counts, bar.result);
  // 고친 칸이 없거나, 고친 칸이 모두 고칠 것이 있어 보낼 수 없으면 누를 수 없다
  const nothingToSend = bar.counts.dirty === bar.counts.blocked.length;
  const shown = parts.blocked.length > 0 || parts.text !== '';
  return (
    <div className="workspace-save" role="group" aria-label="저장">
      <Button busy={bar.busy} disabled={nothingToSend} onClick={bar.saveAll}>
        저장
      </Button>
      {shown ? (
        <span className="hint" role="status">
          {parts.blocked.length > 0 ? <BlockedLabels labels={parts.blocked} reveal={bar.reveal} /> : null}
          {parts.blocked.length > 0 && parts.text ? ' · ' : null}
          {parts.text}
        </span>
      ) : null}
    </div>
  );
}

/** "고칠 것이 있는 칸: 기본, 지도". 이름을 누르면 그 칸으로 간다 */
function BlockedLabels({ labels, reveal }: { labels: string[]; reveal: (label: string) => void }) {
  return (
    <>
      고칠 것이 있는 칸:{' '}
      {labels.map((label, index) => (
        <span key={`${label}-${index}`}>
          {index > 0 ? ', ' : null}
          <button type="button" className="workspace-save__goto" onClick={() => reveal(label)}>
            {label}
          </button>
        </span>
      ))}
    </>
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

/** 폼이 있는 탭을 열고(숨은 탭이면 그 탭의 단추를 누른다) 고칠 칸(aria-invalid)으로 간다 */
export function revealForm(form: HTMLFormElement) {
  const panel = form.closest<HTMLElement>('[role="tabpanel"]');
  if (panel?.hidden) {
    const tabId = panel.getAttribute('aria-labelledby');
    if (tabId) document.getElementById(tabId)?.click();
  }
  // 탭이 열린 다음 그리기 뒤에 간다
  window.setTimeout(() => {
    const target = form.querySelector<HTMLElement>('[aria-invalid="true"]');
    (target ?? form).scrollIntoView?.({ block: 'center' });
    target?.focus();
  }, 0);
}

type FormOptions = {
  label: string;
  blocked: boolean;
  /** 실패. 저장한 뒤 이것이 비어 있으면 된 것이다 */
  problem: unknown;
  onSubmit: () => void | Promise<unknown>;
  /** 이 칸의 폼. 칸 값을 찍고(F33) 고칠 칸으로 갈 때(F35) 쓴다 */
  form: RefObject<HTMLFormElement | null>;
  /** 폼 아래의 이 폼 자신의 단추 자리(지우기 같은 것). 그 누름은 고침이 아니다 */
  own: RefObject<HTMLElement | null>;
};

/** 이 칸의 고침. sticky 는 단추를 눌러 저장할 때까지 고친 것, values 는 칸 값이 저장한 때와 다른 것 */
type Edits = { baseline: string | null; touched: boolean; sticky: boolean; values: boolean };

function isDirty(edits: Edits): boolean {
  return edits.sticky || edits.values;
}

/**
 * 탭의 폼 틀이 쓴다. 작업 공간 안이면 칸으로 등록하고, 폼에 달 고침 받기(touched)를 준다.
 * 작업 공간 밖이면 inWorkspace 가 거짓이고 아무것도 하지 않는다.
 */
export function useWorkspaceForm({ label, blocked, problem, onSubmit, form, own }: FormOptions) {
  const hub = useContext(HubContext);
  const id = useId();
  const edits = useRef<Edits>({ baseline: null, touched: false, sticky: false, values: false });
  const latest = useRef({ label, blocked, problem, onSubmit });
  // 등록한 칸은 늘 가장 새 값(막힘, 실패, 보내기)을 본다
  useLayoutEffect(() => {
    latest.current = { label, blocked, problem, onSubmit };
  });

  /** 칸 값을 다시 견주고, 고침이 바뀌었으면 저장 줄에 알린다 */
  function compare() {
    const element = form.current;
    if (!hub || !element) return;
    const current = edits.current;
    const before = isDirty(current);
    const snapshot = formSnapshot(element);
    if (!current.touched && !current.sticky) {
      // 사람이 손대기 전에는 그려진 값(읽어 온 값, 다듬은 값)이 저장한 때의 값이다
      current.baseline = snapshot;
      return;
    }
    current.values = snapshot !== current.baseline;
    if (isDirty(current) !== before) hub.changed();
  }

  // 그릴 때마다(칸이 늘거나 올린 그림이 붙은 뒤에도) 견준다
  useLayoutEffect(() => {
    compare();
  });

  useEffect(() => {
    if (!hub) return undefined;
    return hub.register(id, {
      label: latest.current.label,
      isDirty: () => isDirty(edits.current),
      isBlocked: () => latest.current.blocked,
      save: async () => {
        await latest.current.onSubmit();
        // 실패(problem)는 다음 그리기에 들어온다
        await new Promise((resolve) => setTimeout(resolve, 0));
        const ok = latest.current.problem === undefined;
        if (ok) {
          const element = form.current;
          edits.current = { baseline: element ? formSnapshot(element) : null, touched: false, sticky: false, values: false };
        }
        return ok;
      },
      reveal: () => {
        if (form.current) revealForm(form.current);
      },
    });
  }, [hub, id, form]);

  /** 폼 안의 입력, 바꿈, 단추 누름. 입력과 바꿈은 칸 값으로 견주고, 단추 누름은 저장할 때까지 고친 것으로 둔다 */
  function touched(event: SyntheticEvent<HTMLFormElement>) {
    if (!hub) return;
    const target = event.target as HTMLElement;
    if (event.type === 'click') {
      // 단추가 아닌 곳의 누름과, 아래의 이 폼 자신의 단추(지우기 같은 것)는 고침이 아니다
      if (!target.closest('button') || own.current?.contains(target)) return;
      if (!edits.current.sticky) {
        edits.current.sticky = true;
        hub.changed();
      }
      return;
    }
    edits.current.touched = true;
    compare();
    // 탭이 값을 다듬어 다시 그린 뒤(숫자만 받기 같은 것)에도 견준다
    window.setTimeout(compare, 0);
  }

  // 고칠 것이 생기거나 사라지면 저장 줄을 다시 센다
  useEffect(() => {
    if (hub && isDirty(edits.current)) hub.changed();
  }, [hub, blocked]);

  return { inWorkspace: hub !== null, touched };
}
