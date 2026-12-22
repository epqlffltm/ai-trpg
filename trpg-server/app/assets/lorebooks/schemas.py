# trpg-server/app/assets/lorebooks/schemas.py

"""
로어북 API 가 받는 입력과 내보내는 응답의 모양.

로어북 자신은 공통 칸(제목, 메모)만 가진다. 그래서 공통 모양(app/assets/schemas.py)을 그대로 쓴다.
여기에는 항목의 모양이 있다. 몬스터 항목(F9)은 타입(monster_kind)과 네임드인지(unique)를 더 갖는다.
"""

import uuid
from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.assets.copies import CopiedFrom
from app.assets.models import (
    LORE_ENTRY_CONTENT_MAX_LENGTH,
    LORE_ENTRY_MAX_KEYWORDS,
    LORE_ENTRY_MAX_TRUE_NAMES,
    LORE_ENTRY_NAME_MAX_LENGTH,
    LORE_KEYWORD_MAX_LENGTH,
    LORE_TRUE_NAME_MAX_LENGTH,
    LoreKind,
)
from app.assets.schemas import AssetCreate, AssetUpdate
from app.engine.monster_kinds import MonsterKind


class LorebookCreate(AssetCreate):
    """로어북을 만들 때 받는 값. 공통 칸뿐이다. 항목은 만든 뒤에 하나씩 더한다."""


class LorebookUpdate(AssetUpdate):
    """로어북을 고칠 때 받는 값. 공통 칸뿐이다."""


def reject_duplicates(keywords: list[str]) -> list[str]:
    """같은 낱말(키워드, 지목할 이름)이 두 번 있으면 거부한다. 대소문자만 다른 것도 같은 것으로 본다."""
    folded = [keyword.casefold() for keyword in keywords]
    if len(set(folded)) != len(folded):
        raise ValueError('같은 낱말이 두 번 있습니다.')
    return keywords


EntryName = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LORE_ENTRY_NAME_MAX_LENGTH)
]
EntryContent = Annotated[str, StringConstraints(max_length=LORE_ENTRY_CONTENT_MAX_LENGTH)]

# 키워드 하나. 앞뒤 공백을 떼고, 그러고도 한 글자 이상이어야 한다
Keyword = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LORE_KEYWORD_MAX_LENGTH)]
Keywords = Annotated[list[Keyword], Field(max_length=LORE_ENTRY_MAX_KEYWORDS), AfterValidator(reject_duplicates)]

# 지목할 때 맞다고 받는 이름 하나와 그 목록. 같은 이름이 두 번 있으면 거부한다
TrueName = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=LORE_TRUE_NAME_MAX_LENGTH)]
TrueNames = Annotated[list[TrueName], Field(max_length=LORE_ENTRY_MAX_TRUE_NAMES), AfterValidator(reject_duplicates)]


class EntryCreate(BaseModel):
    """
    항목을 만들 때 받는 값. 이름만 필수다. 종류를 적지 않으면 기타다.

    true_names 는 인물을 지목할 때 맞다고 받는 이름들이다. 비우면 항목의 이름 하나다. 인물 항목에만 뜻이 있다.
    monster_kind 와 unique 는 몬스터 항목만 받는다. 몬스터 항목의 타입을 적지 않으면 기타다.
    """

    model_config = ConfigDict(extra='forbid')

    name: EntryName
    keywords: Keywords = []
    content: EntryContent = ''
    kind: LoreKind = LoreKind.OTHER
    true_names: TrueNames = []
    monster_kind: MonsterKind | None = None
    unique: bool = False

    @model_validator(mode='after')
    def only_monsters_have_monster_fields(self) -> 'EntryCreate':
        """몬스터가 아닌 항목에 타입이나 네임드를 적었으면 거부한다."""
        if self.kind != LoreKind.MONSTER and (self.monster_kind is not None or self.unique):
            raise ValueError('타입과 네임드는 몬스터 항목만 가질 수 있습니다.')
        return self


class EntryUpdate(BaseModel):
    """
    항목을 고칠 때 받는 값. 보낸 칸만 바꾼다.

    None 은 "보내지 않았다"는 뜻이다. 키워드를 전부 없애려면 빈 목록을 보낸다.
    고친 뒤 몬스터가 아닌 항목이면 타입과 네임드는 서버가 비운다(lorebooks/service.py 의 settle_monster_fields).
    """

    model_config = ConfigDict(extra='forbid')

    name: EntryName | None = None
    keywords: Keywords | None = None
    content: EntryContent | None = None
    kind: LoreKind | None = None
    true_names: TrueNames | None = None
    monster_kind: MonsterKind | None = None
    unique: bool | None = None


class EntryDetail(BaseModel):
    """항목 하나의 값."""

    id: uuid.UUID
    name: str
    keywords: list[str]
    content: str
    kind: LoreKind
    # 지목할 때 맞다고 받는 이름들. 만든 사람만 본다(로어북은 만든 사람의 것이다)
    true_names: list[str]
    # 몬스터 항목의 타입과 네임드인지. 다른 종류는 null 과 거짓이다
    monster_kind: MonsterKind | None = None
    unique: bool = False
    # 참고 자료에서 복사한 항목이면 그 출처. 직접 쓴 항목은 null 이다
    copied_from: CopiedFrom | None = None
    created_at: datetime
    updated_at: datetime
