// web/apps/web/src/pages/chat/conversation/MessageContent.tsx
// 말의 글(F25). *지문* 은 흐린 기울임, "대사" 는 또렷하게, 나머지는 그대로 그린다(dialogueFormat.ts).
// 글자 조각으로만 그린다. 모델의 글을 HTML 로 넣지 않는다. 별표는 떼고, 따옴표는 남긴다(대사인 것이 글로도 읽힌다).
// 행동 말(action)은 서버가 쓴 글이라 나누지 않는다. 상대의 답과 내 말만 나눈다.

import type { ConversationMessage } from '../../../api/types';
import { formatSpans } from './dialogueFormat';

export function MessageContent({ text, role }: { text: string; role: ConversationMessage['role'] }) {
  if (role === 'action') return <p className="chat-message__content">{text}</p>;
  return (
    <p className="chat-message__content">
      {formatSpans(text).map((span, index) => {
        if (span.kind === 'action') {
          return (
            <em key={index} className="chat-format__action">
              {span.text}
            </em>
          );
        }
        if (span.kind === 'dialogue') {
          return (
            <span key={index} className="chat-format__dialogue">
              {span.text}
            </span>
          );
        }
        return span.text;
      })}
    </p>
  );
}
