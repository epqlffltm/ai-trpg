# story-server/app/assets/schemas.py

"""
asset 서버가 내주는 세계관의 판의 모양(asset-server 의 app/worlds/schemas.py 의 WorldCopy,
app/worlds/documents.py 의 WorldDocument). 받은 것을 이 모양으로 검사한 뒤에만 쓴다.
모양이 틀리면 asset 서버를 쓸 수 없는 것으로 본다.

지금은 세션을 만들고 목록에 보이는 데 쓰는 칸(형식, 이름, 등급, 그림)만 검사한다.
나머지 칸(시간대, 지도, 물건, 인물, 이벤트, 엔딩)은 받은 그대로 사본에 남긴다(extra='allow').
그 칸을 쓰는 조각(장면의 인물, 시각, 조건과 효과, 고백과 엔딩)이 그때 읽는 모양을 여기에 더한다.

판의 형식(format)은 asset 서버가 칸을 바꿀 때 올린다. 이 서버가 읽을 줄 아는 형식은 WORLD_FORMAT_MAX 까지다.
  - 1: 초안, 인물, 지도와 물건, 시간대, 보이기
  - 2: 이벤트(조건, 효과, 선택지). 1 의 판은 이벤트가 없다
  - 3: 인물의 고백과 엔딩. 2 까지의 판은 고백과 엔딩이 없다
  - 4: 장르(genre, asset 의 app/genres.py 의 값 하나 또는 null). 규칙이 아니라 화면의 테마다. 3 까지의 판은 장르가 없다
  - 5: 조건의 ending_seen(이 계정이 그 엔딩을 본 적이 있다, 회차 혜택). 4 까지의 판에는 그 조건이 없다
  - 6: 장(chapters, 조건의 chapter_at_least, docs/architecture/chapters.md). 5 까지의 판은 장이 없다
  - 7: 장이 여는 로어북 항목(chapters[].opens.lore). 6 의 판은 장이 로어북 항목을 열지 않는다
  - 8: 제작자 단축어(shortcuts, #981). 규칙이 아니라 말을 보낼 때 붙이는 글이다. 7 까지의 판은 단축어가 없다
  - 9: 업적(achievements, docs/architecture/achievements.md 의 "story"). 8 까지의 판은 업적이 없다
  - 10: 참고 자료를 세션에 섞어도 되는가(references_allowed, 제작자가 정한다).
        9 까지의 판은 허용하지 않은 것으로 읽는다. 쓰는 것(세션마다 켜기, 섞기)은 참고 자료를 story 에 붙이는 단계다.
        지금은 받은 그대로 사본에 남긴다
  - 11: 즉흥 물건을 허용하는가(found_items_allowed, F27). 10 까지의 판은 허용한 것으로 읽는다(app/engine/world.py)
  - 12: 그림 목록(images, 이미지 코드 F28, conversation_core/images.py). 11 까지의 판은 그림 목록이 없다
그보다 새 형식의 판은 받지 않는다. 모르는 규칙(조건, 효과의 종류)을 엔진이 판정할 수 없어서다.
"""

import logging
import uuid
from collections.abc import Mapping
from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, ValidationError

from app.ratings import Rating

logger = logging.getLogger(__name__)

# 이 서버가 읽을 줄 아는 판의 형식의 끝. asset 서버가 형식을 올리면 그것을 읽는 법과 함께 올린다
WORLD_FORMAT_MAX = 12


class WorldDocument(BaseModel):
    """
    판에 굳힌 세계관. 검사하는 칸은 위에 적은 것뿐이고, 나머지 칸은 받은 그대로 둔다.

    사본에는 model_dump 한 것(받은 칸 전부)을 적는다.
    """

    model_config = ConfigDict(extra='allow', frozen=True)

    format: int = Field(ge=1, le=WORLD_FORMAT_MAX)
    name: str
    rating: Rating
    image_id: uuid.UUID | None = None


class WorldCopy(BaseModel):
    """asset 서버가 내주는 세계관의 마지막 판. id 는 asset 서버의 세계관 id 다."""

    model_config = ConfigDict(extra='ignore')

    id: uuid.UUID
    version: int = Field(ge=1)
    rating: Rating
    published_at: datetime
    document: WorldDocument


class ShortcutDocument(BaseModel):
    """
    단축어 하나(제작자의 것이든 내 것이든). 길이와 이름의 모양은 asset 서버가 지킨다.
    여기서는 검사하지 않는다. 붙일 때 자른다(app/shortcuts/calls.py).
    """

    model_config = ConfigDict(extra='ignore')

    name: str
    description: str = ''
    body: str


class ShortcutListCopy(BaseModel):
    """asset 서버가 내주는 내 단축어들. 적은 차례 그대로다."""

    model_config = ConfigDict(extra='ignore')

    items: list[ShortcutDocument] = []


def shortcuts_of(document: Mapping) -> list[ShortcutDocument]:
    """
    판의 사본(document)의 제작자 단축어(형식 8). 없으면 빈 목록이다.
    모양이 틀린 것은 단축어가 없는 것으로 본다(세션 전체를 못 쓰게 하지 않는다).
    """
    try:
        return [ShortcutDocument.model_validate(item) for item in document.get('shortcuts') or ()]
    except (ValidationError, TypeError):
        logger.warning('판의 사본의 단축어를 읽지 못했다. 단축어가 없는 것으로 본다')
        return []


class KeptImage(BaseModel):
    """asset 서버에 맡긴 그림(#983). id 만 읽는다."""

    model_config = ConfigDict(extra='ignore')

    id: uuid.UUID


class PersonaCopy(BaseModel):
    """asset 서버의 계정 페르소나의 사본. id 는 asset 서버의 페르소나 id 다(chat 이 받는 것과 같다)."""

    model_config = ConfigDict(extra='ignore')

    id: uuid.UUID
    revision: int
    name: str
    description: str
    image_id: uuid.UUID | None
    age: str
    gender: str
    form_of_address: str
    speech_examples: str
    personality: str
