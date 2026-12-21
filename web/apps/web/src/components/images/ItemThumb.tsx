// web/apps/web/src/components/images/ItemThumb.tsx
// 소지품의 물건 그림(F28-a). 제작자가 물건에 붙인 그림이나 사용자가 즉흥 물건에 붙인 그림. 없으면 아무것도 그리지 않는다.
// 이름이 옆에 있으므로 그림은 꾸밈이다(alt 를 비운다).

import { useImageUrl } from '../../hooks/useImageUrl';

export function ItemThumb({ imageId }: { imageId: string | null | undefined }) {
  const { url } = useImageUrl(imageId ?? null);
  if (!url) return null;
  return <img className="item-thumb" src={url} alt="" />;
}
