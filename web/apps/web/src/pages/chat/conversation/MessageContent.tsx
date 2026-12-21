// web/apps/web/src/pages/chat/conversation/MessageContent.tsx
// 말의 글(F25). *지문* 은 흐린 기울임, "대사" 는 또렷하게, 나머지는 그대로 그린다(dialogueFormat.ts).
// 글 속의 {img:코드} 는 작품의 그림 목록에서 찾아 그 그림을 그린다(F28, components/images). 모르는 코드는 지운다.
// 글자 조각으로만 그린다. 모델의 글을 HTML 로 넣지 않는다. 별표는 떼고, 따옴표는 남긴다(대사인 것이 글로도 읽힌다).
// 행동 말(action)은 서버가 쓴 글이라 나누지 않는다. 상대의 답과 내 말만 나눈다. story 의 말 조각도 이것으로 그린다.

import type { ConversationMessage } from '../../../api/types';
import { InlineImage } from '../../../components/images/InlineImage';
import { splitImageTokens } from '../../../components/images/imageTokens';
import { formatSpans } from './dialogueFormat';

type Props = { text: string; role: ConversationMessage['role']; images?: Map<string, string> };

const NO_IMAGES = new Map<string, string>();

export function MessageContent({ text, role, images = NO_IMAGES }: Props) {
  if (role === 'action') return <p className="chat-message__content">{text}</p>;
  return (
    <p className="chat-message__content">
      {splitImageTokens(text, images).map((part, index) =>
        part.kind === 'image' ? <InlineImage key={index} imageId={part.imageId} /> : <FormattedText key={index} text={part.text} />,
      )}
    </p>
  );
}

function FormattedText({ text }: { text: string }) {
  return (
    <>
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
    </>
  );
}
