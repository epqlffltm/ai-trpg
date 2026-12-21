# shared/conversation-core/src/conversation_core/images.py

"""
작품의 그림 목록(이미지 코드, F28)을 모델에 알리고, 모델이 쓴 {img:코드} 를 거르는 규칙. DB 도 모델도 모른다.

asset 서버가 그림마다 뜻 없는 코드(5자)와 제작자가 붙인 이름(폴더/이름)을 둔다(asset-server 의 app/image_codes.py).
  - 카드: auto 인 그림만 "{img:코드} 설명" 으로 알린다(instruction). manual 인 그림은 제작자가 글에 직접 넣는다
  - 답: 모델이 쓴 {img:…} 가운데 이 작품의 코드나 이름인 것만 남기고 코드로 바꾼다. 나머지는 지운다(keep_known)
    주소(외부 그림)는 받지 않는다. 화면은 {img:코드} 를 그 작품의 그림으로 바꾼다
"""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

# {img:…} 의 모양. 안은 무엇이든 받아 본다(주소를 쓴 것도 지우려고). 아는 코드나 이름만 남는다
TOKEN = re.compile(r'\{img:([^{}\n]{0,200})\}')
# 카드에 알리는 그림의 수의 상한(카드가 길어지지 않게)
LISTED_MAX = 40


@dataclass(frozen=True)
class CodedImage:
    """그림 목록의 한 줄. 판의 문서에서 읽는다."""

    code: str
    name: str = ''
    description: str = ''
    mode: str = 'auto'


def read_images(rows: Iterable[Mapping]) -> tuple[CodedImage, ...]:
    """판의 문서의 images 칸을 읽는다. 코드가 없는 줄은 버린다."""
    return tuple(
        CodedImage(
            code=str(row['code']),
            name=str(row.get('name') or ''),
            description=str(row.get('description') or ''),
            mode=str(row.get('mode') or 'auto'),
        )
        for row in rows
        if isinstance(row, Mapping) and row.get('code')
    )


def lookup(images: Iterable[CodedImage]) -> dict[str, str]:
    """코드와 이름(대소문자 무시) → 코드."""
    found: dict[str, str] = {}
    for image in images:
        found[image.code.casefold()] = image.code
        if image.name:
            found.setdefault(image.name.casefold(), image.code)
    return found


def instruction(images: Iterable[CodedImage]) -> str | None:
    """카드에 넣는 [그림] 블록. auto 인 그림이 없으면 None."""
    listed = [image for image in images if image.mode == 'auto'][:LISTED_MAX]
    if not listed:
        return None
    lines = [f'{{img:{image.code}}} {image.description or image.name}'.rstrip() for image in listed]
    return '\n'.join(
        [
            '[그림]',
            '장면에 꼭 맞는 그림이 있으면 그 자리에 {img:코드} 를 한 줄로 쓴다.',
            '아래 목록의 코드만 쓴다. 맞는 것이 없으면 쓰지 않는다.',
            '그림 주소나 다른 모양은 쓰지 않는다. 한 답에 하나까지만 쓴다.',
            *lines,
        ]
    )


def keep_known(text: str, known: Mapping[str, str]) -> str:
    """{img:…} 가운데 아는 코드나 이름만 남기고 코드로 바꾼다. 모르는 것은 지운다."""

    def replace(match: re.Match[str]) -> str:
        code = known.get(match.group(1).strip().casefold())
        return f'{{img:{code}}}' if code else ''

    return TOKEN.sub(replace, text)
