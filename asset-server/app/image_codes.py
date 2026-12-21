# asset-server/app/image_codes.py

"""
작품의 그림 목록(이미지 코드, F28). chat 의 캐릭터와 story 의 세계관이 쓴다.

제작자가 그림을 올리고 목록에 넣으면 뜻 없는 자동 코드(CODE_LENGTH 자)를 붙인다.
원하면 이름(폴더/이름, 예 SA/E3)도 붙인다. 모델에게는 코드(또는 이름)와 설명만 보이고, 모델은 답에 {img:코드} 를 쓴다.
받는 서버(chat, story)가 이 작품의 목록에 있는 코드인지 보고, 화면이 그림으로 바꾼다.
외부 그림 주소는 받지 않는다(검열, 등급, 바꿔치기).

  - mode 가 auto 면 모델이 설명을 보고 고른다(카드에 목록이 간다). manual 이면 제작자가 글(인사말, 시작 상황,
    이벤트 장면)에 {img:코드} 를 직접 넣는다. 카드의 목록에는 가지 않는다
  - 코드는 작품 안에서 겹치지 않는다. 보낸 줄에 코드가 없으면 서버가 짓는다(고친 줄은 코드를 그대로 보낸다)
  - 이름도 겹치지 않고(대소문자 무시), 다른 줄의 코드와 같을 수 없다
DB 도 다른 서버도 모르는 순수한 모양이다.
"""

import secrets
import uuid
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

# 코드의 길이와 글자. 헷갈리는 글자(0, o, 1, l, i)는 쓰지 않는다
CODE_LENGTH = 5
CODE_ALPHABET = 'abcdefghjkmnpqrstuvwxyz23456789'
CODE_PATTERN = rf'^[{CODE_ALPHABET}]{{{CODE_LENGTH}}}$'
# 이름. 영문, 숫자, 한글, _, -, / 로 30자까지(폴더/이름)
NAME_PATTERN = r'^[A-Za-z0-9가-힣_/-]{0,30}$'
DESCRIPTION_MAX = 200
# 작품 하나의 그림 목록의 상한(수백 개, 유저 결정)
IMAGES_MAX = 300


class CodedImage(BaseModel):
    """그림 목록의 한 줄. code 가 없으면 서버가 짓는다."""

    model_config = ConfigDict(extra='forbid')

    code: Annotated[str, Field(pattern=CODE_PATTERN)] | None = None
    name: Annotated[str, Field(pattern=NAME_PATTERN)] = ''
    description: Annotated[str, Field(max_length=DESCRIPTION_MAX)] = ''
    image_id: uuid.UUID
    mode: Literal['auto', 'manual'] = 'auto'


def new_code(taken: set[str]) -> str:
    """겹치지 않는 새 코드."""
    while True:
        code = ''.join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))
        if code not in taken:
            return code


def assign_codes(images: list[CodedImage]) -> list[CodedImage]:
    """
    코드가 없는 줄에 코드를 짓는다.
    코드가 겹치거나, 이름이 겹치거나(대소문자 무시), 이름이 다른 줄의 코드와 같으면 거부한다.
    """
    codes = [image.code for image in images if image.code is not None]
    if len(codes) != len(set(codes)):
        raise ValueError('그림의 코드가 겹칩니다.')
    taken = set(codes)
    filled = []
    for image in images:
        code = image.code or new_code(taken)
        taken.add(code)
        filled.append(image.model_copy(update={'code': code}))
    names = [image.name.casefold() for image in filled if image.name]
    if len(names) != len(set(names)):
        raise ValueError('그림의 이름이 겹칩니다.')
    if set(names) & {code.casefold() for code in taken}:
        raise ValueError('그림의 이름이 다른 그림의 코드와 같습니다.')
    return filled


CodedImages = Annotated[list[CodedImage], Field(max_length=IMAGES_MAX), AfterValidator(assign_codes)]


class CodedImageDocument(BaseModel):
    """판에 굳힌 그림 목록의 한 줄. 코드는 늘 있다."""

    code: str
    name: str = ''
    description: str = ''
    image_id: uuid.UUID
    mode: Literal['auto', 'manual'] = 'auto'


def image_ids_of(images: list[CodedImage] | None) -> list[uuid.UUID]:
    """그림 목록이 가리키는 그림들. 자기 그림인지 볼 것들이다."""
    return [image.image_id for image in images or []]
