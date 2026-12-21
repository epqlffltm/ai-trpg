// web/apps/web/src/components/images/InlineImage.tsx
// 글 속의 그림 하나(이미지 코드, F28). 작품에 올린 그림만 그린다(id 로 받는다). 받는 동안과 받지 못했을 때는 자리를 비운다.

import { useImageUrl } from '../../hooks/useImageUrl';

export function InlineImage({ imageId, label = '그림' }: { imageId: string; label?: string }) {
  const { url } = useImageUrl(imageId);
  if (!url) return null;
  return <img className="inline-image" src={url} alt={label} loading="lazy" />;
}
