// web/apps/web/src/pages/chat/conversation/MessageMenu.tsx
// 말의 메뉴("…", F26). 자주 쓰지 않는 일을 말마다 단추로 늘어놓지 않고 여기에 접어 둔다. 지금은 책갈피(#982)가 든다.
// chat 의 말과 story 의 말이 함께 쓴다.
// 단추를 누르면 펼치고 다시 누르면 접는다. 항목을 고르거나, Esc 를 누르거나, 메뉴 밖을 누르면 접는다.
// Esc 로 접으면 초점을 "…" 단추로 돌린다. 항목은 보통의 단추라 Tab 으로 옮겨 다닌다(화살표 키의 메뉴가 아니다).

import { Button } from '@ai-trpg/ui';
import { useEffect, useId, useRef, useState, type KeyboardEvent, type ReactNode } from 'react';

type Props = {
  /** 단추의 이름. 누구의 말인지 읽히게 한다(예: "미아의 말 메뉴") */
  label: string;
  /** 항목들. 받은 close 를 항목이 일을 마친 뒤에 부른다 */
  children: (close: () => void) => ReactNode;
};

export function MessageMenu({ label, children }: Props) {
  const [open, setOpen] = useState(false);
  const listId = useId();
  const root = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    if (!open) return;
    function closeOutside(event: PointerEvent) {
      if (!root.current?.contains(event.target as Node)) setOpen(false);
    }
    document.addEventListener('pointerdown', closeOutside);
    return () => document.removeEventListener('pointerdown', closeOutside);
  }, [open]);

  function closeOnEscape(event: KeyboardEvent) {
    if (event.key !== 'Escape') return;
    event.stopPropagation();
    setOpen(false);
    trigger.current?.focus();
  }

  return (
    <div ref={root} className="message-menu" onKeyDown={open ? closeOnEscape : undefined}>
      <Button
        ref={trigger}
        variant="quiet"
        aria-label={label}
        aria-expanded={open}
        aria-controls={open ? listId : undefined}
        onClick={() => setOpen((was) => !was)}
      >
        …
      </Button>
      {open ? (
        <div id={listId} className="message-menu__list" role="group" aria-label={label}>
          {children(() => setOpen(false))}
        </div>
      ) : null}
    </div>
  );
}
