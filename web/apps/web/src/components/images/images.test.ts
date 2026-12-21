// web/apps/web/src/components/images/images.test.ts
// 이미지 코드(F28)의 순수한 함수. 자리표시 나누기(아는 코드·이름만 그림, 모르는 것과 주소는 지움), 그림 목록 칸의 모양과 검사.

import { describe, expect, it } from 'vitest';
import { libraryDraft, libraryHints, newRow, placeholderOf, toLibraryBody } from './imageLibrary';
import { imageLookup, splitImageTokens } from './imageTokens';

const LOOKUP = imageLookup([
  { code: 'ab2cd', name: 'face/smile', image_id: 'img-1' },
  { code: 'zz9yy', name: '', image_id: 'img-2' },
]);

describe('splitImageTokens', () => {
  it('아는 코드와 이름은 그림, 모르는 것과 주소는 지운다', () => {
    expect(splitImageTokens('안녕 {img:AB2CD}{img:face/smile} 끝{img:nope}{img:https://x.y/a.png}', LOOKUP)).toEqual([
      { kind: 'text', text: '안녕 ' },
      { kind: 'image', imageId: 'img-1', code: 'AB2CD' },
      { kind: 'image', imageId: 'img-1', code: 'face/smile' },
      { kind: 'text', text: ' 끝' },
    ]);
    expect(splitImageTokens('그냥 글', LOOKUP)).toEqual([{ kind: 'text', text: '그냥 글' }]);
    expect(splitImageTokens('{img:zz9yy}', imageLookup(undefined))).toEqual([]);
  });
});

describe('그림 목록의 칸', () => {
  it('있던 줄은 코드를 보내고 새 줄은 코드 없이 보낸다', () => {
    const rows = [...libraryDraft([{ code: 'ab2cd', name: 'face/smile', description: '웃음', image_id: 'img-1', mode: 'manual' }]), newRow('img-9')];

    expect(toLibraryBody(rows)).toEqual({
      images: [
        { code: 'ab2cd', name: 'face/smile', description: '웃음', image_id: 'img-1', mode: 'manual' },
        { name: '', description: '', image_id: 'img-9', mode: 'auto' },
      ],
    });
    expect(placeholderOf(rows[0] as (typeof rows)[number])).toBe('{img:face/smile}');
    expect(placeholderOf({ code: 'zz9yy', name: '' })).toBe('{img:zz9yy}');
  });

  it('이름의 모양, 겹친 이름, 설명의 길이를 알린다', () => {
    const rows = [newRow('a'), { ...newRow('b'), name: '이름 띄어쓰기' }, { ...newRow('c'), name: 'MAP' }, { ...newRow('d'), name: 'map' }, { ...newRow('e'), description: '가'.repeat(201) }];
    const hints = libraryHints(rows);

    expect(Object.keys(hints)).toEqual([rows[1]?.key, rows[3]?.key, rows[4]?.key]);
  });
});
