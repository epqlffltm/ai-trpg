# asset-server/app/characters/models.py

"""
캐릭터와 그 판의 테이블 모델(#567). chat 의 상대가 되는 캐릭터다(docs/architecture/asset-server.md 의 "게시와 판").

  - 캐릭터(Character)는 초안이다. 만든 사람이 고친다.
  - 게시하면 판(CharacterVersion)이 생긴다. 판은 그때의 초안을 굳힌 문서이고 바뀌지 않는다. 번호가 1 부터 오른다.
  - 쓰는 서비스(chat)는 대화를 시작할 때 판 하나를 가져가 복사해 고정한다. 새 판이 나와도 알리기만 한다.
첫 칸은 대화에 필요한 핵심만이었다(2026-10-21 유저 결정). 장소와 길(지도), 물건과 시작 소지품은
chat 의 만드는 순서 4 에서 캐릭터에 넣었다(2026-10-22 유저 결정, 판의 형식 2).
호감도(보이는 방식, 시작 값, 단계, 오르내리는 규칙)는 판의 형식 3 에서 더했다(2026-10-22).
시작 상황의 시작 시각과 장소의 시간대 배경은 판의 형식 4 에서 더했다(2026-10-22, #668).
이벤트 씬(그림, 해금 대상인지, 나오는 조건)은 판의 형식 5 에서 더했다(2026-10-23, #669. 그때 이름은 illustrations).
캐릭터 그림(표정과 차림마다, 배경이 투명한 서 있는 그림)은 판의 형식 6 에서 더했다(2026-10-23).
그림은 셋이다. 캐릭터 그림, 배경(장소마다, 시간대마다), 이벤트 씬(배경과 캐릭터를 대신하는 장면).
보통의 장면은 배경 위에 캐릭터 그림을 겹친다(화면의 일).
상대의 시작 차림은 chat 이 그 단계에 갈 때 판의 형식을 올려 더한다.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
    Uuid,
    false,
    func,
    literal_column,
)
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base
from app.genres import GENRE_MAX_LENGTH
from app.ratings import Rating

# 이름. 계정 페르소나, TRPG 의 캐릭터와 같다
CHARACTER_NAME_MAX_LENGTH = 50
# 인사말(대화를 열 때 캐릭터가 먼저 하는 말)과 말투 예시. 모델이 읽는다
CHARACTER_GREETING_MAX_LENGTH = 2000
CHARACTER_SPEECH_MAX_LENGTH = 2000
# 나이와 성별. 적어 두는 글이다. 거르거나 막지 않는다
CHARACTER_AGE_MAX_LENGTH = 20
CHARACTER_GENDER_MAX_LENGTH = 20
# 태그. 목록에서 찾을 때 쓴다
CHARACTER_MAX_TAGS = 10
CHARACTER_TAG_MAX_LENGTH = 20
# 시작 상황. 대화를 열 때 하나를 고른다
CHARACTER_MAX_STARTS = 5
START_TITLE_MAX_LENGTH = 30
START_SITUATION_MAX_LENGTH = 2000
# 판의 변경 내용. 사람이 읽는다. TRPG 의 판과 같다
VERSION_NOTE_MAX_LENGTH = 500
# 장소, 물건의 id. 캐릭터 안에서만 고유한 짧은 글이다. 길과 시작 소지품이 가리키고, chat 의 상태가 적어 둔다.
# 판이 바뀌어도 같은 것은 같은 id 로 둔다(만드는 화면이 정해 붙인다)
KEY_MAX_LENGTH = 40
KEY_PATTERN = r'^[A-Za-z0-9_-]+$'
# 장소(지도의 점)와 길(두 장소 사이, 걸리는 시간)
CHARACTER_MAX_PLACES = 30
PLACE_NAME_MAX_LENGTH = 30
PLACE_DESCRIPTION_MAX_LENGTH = 1000
CHARACTER_MAX_PATHS = 100
# 길 하나에 걸리는 시간의 상한(분). 하루다
PATH_MAX_MINUTES = 1440
# 물건과 시작 소지품(사용자가 처음에 가진 것)
CHARACTER_MAX_ITEMS = 50
ITEM_NAME_MAX_LENGTH = 30
ITEM_DESCRIPTION_MAX_LENGTH = 500
CHARACTER_MAX_START_ITEMS = 20
START_ITEM_MAX_COUNT = 99


# 호감도. 값은 0~100 이다. 단계와 규칙의 개수, 단계 이름의 길이, 규칙 하나가 바꾸는 크기의 상한
AFFECTION_MAX = 100
AFFECTION_MAX_STAGES = 10
STAGE_NAME_MAX_LENGTH = 20
AFFECTION_MAX_RULES = 50
AFFECTION_MAX_CHANGE = 20
# 모델이 답 하나에 호감도를 바꿀 수 있는 크기의 상한(#676). 제작자가 0~AFFECTION_MAX_CHANGE 로 고른다.
# 0 이면 모델은 바꾸지 못한다. 적지 않으면 이 값이다. 형식 6 까지의 판도 이 값으로 읽는다
AFFECTION_MODEL_STEP_DEFAULT = 3
# 시작 상황의 시작 시각(몇 시, 0~23). 적지 않으면 정오다. 형식 3 까지의 판도 이 값으로 읽는다
START_HOUR_DEFAULT = 12
HOURS_PER_DAY = 24
# 이벤트 씬(#669). 개수, 제목(갤러리와 만드는 화면에 보인다), 장면의 설명(그 장면의 답을 쓸 때 모델이 읽는다)
CHARACTER_MAX_EVENT_SCENES = 30
SCENE_TITLE_MAX_LENGTH = 30
SCENE_DESCRIPTION_MAX_LENGTH = 300
# 캐릭터 그림. 개수와 표정의 이름(빈 글이면 기본 표정)
CHARACTER_MAX_SPRITES = 30
# 캐릭터가 가리키는 로어북의 수(#672). 판에 로어북의 마지막 판이 복사되므로 묶어 둔다
CHARACTER_MAX_LOREBOOKS = 3
SPRITE_EXPRESSION_MAX_LENGTH = 20
# 업적(판의 형식 11, docs/architecture/achievements.md 의 "chat"). 개수, 이름과 받는 법의 길이, 조건의 개수와 수의 상한
CHARACTER_MAX_ACHIEVEMENTS = 50
ACHIEVEMENT_NAME_MAX_LENGTH = 40
ACHIEVEMENT_DESCRIPTION_MAX_LENGTH = 200
ACHIEVEMENT_MAX_CONDITIONS = 5
ACHIEVEMENT_MAX_COUNT = 9999


class TimeOfDay(enum.StrEnum):
    """
    하루의 어느 때. 장소의 시간대 배경을 고르는 열쇠다.
    경계는 TRPG 와 같다(trpg-server 의 app/calendar/clock.py, 2026-10-22 유저 결정). 계산은 chat 이 한다.
    """

    DAWN = 'dawn'
    MORNING = 'morning'
    DAY = 'day'
    EVENING = 'evening'
    NIGHT = 'night'


class AffectionDisplay(enum.StrEnum):
    """호감도를 사람에게 보이는 방식. 숫자와 게이지, 또는 단계 이름과 게이지(숫자는 숨긴다)."""

    NUMBER = 'number'
    STAGE = 'stage'


class TriggerKind(enum.StrEnum):
    """
    호감도를 바꾸는 사용자의 행동. TRPG 의 퀘스트 조건과 같은 (종류, 대상) 모양이다.
    물건을 건넸다(give_item), 장소에 갔다(reach_place), 물건을 썼다(use_item).
    """

    GIVE_ITEM = 'give_item'
    REACH_PLACE = 'reach_place'
    USE_ITEM = 'use_item'


class SceneWhen(enum.StrEnum):
    """
    이벤트 씬이 나오는 조건의 종류(#669). 호감도의 규칙과 같은 (종류, 대상) 모양이다.
    그 장소에 갔다(reach_place, 장소의 id), 그 물건을 처음 건넸다(give_item, 물건의 id),
    호감도가 그 단계에 이르렀다(affection_stage, 단계의 이름). 맞추는 것은 chat 의 엔진이다.
    """

    REACH_PLACE = 'reach_place'
    GIVE_ITEM = 'give_item'
    AFFECTION_STAGE = 'affection_stage'


class AchievementKind(enum.StrEnum):
    """
    업적의 받는 조건의 종류(docs/architecture/achievements.md 의 "chat"). 맞추는 것은 chat 의 엔진이다(답을 저장한 뒤).

      visited_place     target: 장소        그 장소에 가 본 적이 있다
      hold_item         target: 물건, count 그 물건을 count 개 이상 가졌다
      received_item     target: 물건        상대에게 그 물건을 받은 적이 있다
      affection_stage   value: 단계의 이름   호감도가 그 단계 이상이다
      scene_seen        target: 이벤트 씬    그 이벤트 씬이 나왔다
      messages_at_least count              보낸 말(사람의 말)이 count 개 이상이다
    """

    VISITED_PLACE = 'visited_place'
    HOLD_ITEM = 'hold_item'
    RECEIVED_ITEM = 'received_item'
    AFFECTION_STAGE = 'affection_stage'
    SCENE_SEEN = 'scene_seen'
    MESSAGES_AT_LEAST = 'messages_at_least'


class AchievementMatch(enum.StrEnum):
    """업적의 받는 조건을 맞추는 법. 모두, 또는 하나라도."""

    ALL = 'all'
    ANY = 'any'


class ItemKind(enum.StrEnum):
    """물건의 종류. 옷은 건네면 상대의 차림에 들어간다(chat 의 장소와 소지품). 나머지는 그냥 물건이다."""

    THING = 'thing'
    CLOTHING = 'clothing'


class Visibility(enum.StrEnum):
    """
    누구에게 보이는가. 비공개는 만든 사람만, 공개는 게시한 판이 있으면 목록에 나온다.

    링크 공개(#993)는 목록과 검색에 나오지 않고, 주소(작품 ID)를 아는 사람이 소개를 열고 쓴다.
    ID 는 추측할 수 없는 UUID 라 따로 링크 값을 두지 않는다. 링크를 막으려면 비공개로 돌린다.
    """

    PRIVATE = 'private'
    PUBLIC = 'public'
    UNLISTED = 'unlisted'


# 주인이 아닌 사람도 여는 공개 범위. 목록에 나오는 것은 PUBLIC 뿐이다
OPEN_VISIBILITIES = (Visibility.PUBLIC, Visibility.UNLISTED)


def visibility_allowed() -> str:
    """공개 범위 칸의 CHECK 조건. 캐릭터와 세계관이 함께 쓴다."""
    values = ', '.join(f"'{value}'" for value in Visibility)
    return f'visibility IN ({values})'


class Character(Base):
    """
    캐릭터의 초안. 만든 사람만 보고 고친다.

    latest_version 과 published_at 은 마지막으로 게시한 판의 번호와 시각이다. 게시한 적이 없으면 비어 있다.
    공개 목록이 판을 뒤지지 않고 이 칸으로 거르고 줄 세운다.
    """

    __tablename__ = 'characters'
    __table_args__ = (
        CheckConstraint(f"rating IN ('{Rating.ALL}', '{Rating.ADULT}')", name='rating_allowed'),
        CheckConstraint(visibility_allowed(), name='visibility_allowed'),
        CheckConstraint(f'cardinality(tags) <= {CHARACTER_MAX_TAGS}', name='tags_count'),
        CheckConstraint('(latest_version IS NULL) = (published_at IS NULL)', name='published_paired'),
        CheckConstraint('heart_count >= 0', name='heart_count_not_negative'),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # 만든 사람. 인증 서버의 public_id 다. "내 캐릭터들"을 찾는 일이 많아 색인을 건다
    owner_id: Mapped[uuid.UUID] = mapped_column(Uuid, index=True)

    name: Mapped[str] = mapped_column(String(CHARACTER_NAME_MAX_LENGTH))
    # 소개(HTML). 초안에는 쓴 그대로 둔다. 거르는 것은 게시할 때다(app/content/html.py). 고친 글이 사라지지 않게
    intro_html: Mapped[str] = mapped_column(Text, default='', server_default='')
    greeting: Mapped[str] = mapped_column(Text, default='', server_default='')
    speech_examples: Mapped[str] = mapped_column(Text, default='', server_default='')
    age: Mapped[str] = mapped_column(String(CHARACTER_AGE_MAX_LENGTH), default='', server_default='')
    gender: Mapped[str] = mapped_column(String(CHARACTER_GENDER_MAX_LENGTH), default='', server_default='')
    tags: Mapped[list[str]] = mapped_column(ARRAY(String(CHARACTER_TAG_MAX_LENGTH)), default=list, server_default='{}')
    # 장르(app/genres.py 의 값 하나). 반드시 있다. 대화와 소개 화면의 테마를 정한다
    genre: Mapped[str] = mapped_column(String(GENRE_MAX_LENGTH))
    # 시작 상황들. [{"title", "situation", "hour"}]. 모양은 schemas.Start 가 정한다.
    # 캐릭터에 딸린 짧은 목록이라 문서로 둔다
    starts: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')
    # 대표 그림의 id. 자기가 올린 그림만 붙인다(app/characters/service.py). 그림이 지워지면(탈퇴) 비운다
    image_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey('images.id', ondelete='SET NULL'), default=None, index=True
    )
    # 지도. 장소들 [{"id", "name", "description", "image_id", "backgrounds": {시간대: 그림 id}}],
    # 길들 [{"a", "b", "minutes"}], 처음 있는 장소의 id.
    # 물건들 [{"id", "name", "description", "kind", "consumable", "image_id"}], 시작 소지품 [{"item", "count"}].
    # 모양은 schemas 가 정한다. 서로 가리키는 것이 맞는지는 게시할 때 본다(초안은 고치는 중이라 어긋날 수 있다)
    places: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')
    paths: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')
    start_place: Mapped[str | None] = mapped_column(String(KEY_MAX_LENGTH), default=None)
    items: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')
    start_items: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')
    # 호감도. {"display", "start", "stages": [{"name", "at"}],
    #         "rules": [{"id", "on": {"kind", "target"}, "change", "once"}]}.
    # 없으면(null) 호감도가 없는 캐릭터다. 모양은 schemas.Affection 이 정한다
    affection: Mapped[dict | None] = mapped_column(JSONB, default=None)
    # 이벤트 씬들 [{"id", "title", "image_id", "description", "collectible", "when": {"kind", "target"}}](#669).
    # 모양은 schemas.EventScene 이 정한다. 조건이 가리키는 것이 맞는지는 게시할 때 본다
    event_scenes: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')
    # 캐릭터 그림들 [{"id", "image_id", "expression", "outfit"}]. 대표 그림(image_id)은 목록과 프로필에 쓰고,
    # 대화의 그림 창에는 이것을 배경 위에 겹친다. 모양은 schemas.Sprite 가 정한다
    sprites: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')
    # 가리키는 로어북들의 id(#672, 자기 로어북만). 게시할 때 그 마지막 판이 판에 복사된다.
    # 로어북을 지워도 여기서 빠지지 않는다. 다시 게시할 때 막힌다(lorebook_missing)
    lorebooks: Mapped[list[uuid.UUID]] = mapped_column(ARRAY(Uuid), default=list, server_default='{}')
    # 제작자 단축어들 [{"name", "description", "body"}](#981). 게시하면 판에 굳는다.
    # 모양은 app/shortcuts/schemas.py 가 정한다
    shortcuts: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')
    # 업적들 [{"id", "name", "description", "hidden", "image_id", "when": {"match", "items"}}](판의 형식 11).
    # 제작자가 작품에 다는 것이다(스팀의 업적과 같다). 주는 것은 chat 의 엔진이다. 모양은 schemas.Achievement 가 정한다
    achievements: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')
    # 참고 자료(SRD, 위키백과)를 대화에 섞어도 되는가(제작자가 정한다). 게시하면 판에 굳는다(형식 12).
    # 허용해도 사용자가 대화마다 켜야 섞인다(chat 서버). 장르에 맞지 않으면 허용하지 않는다
    references_allowed: Mapped[bool] = mapped_column(Boolean, default=False, server_default=false())
    # 그림 목록(이미지 코드, F28, app/image_codes.py). [{"code", "name", "description", "image_id", "mode"}]
    images: Mapped[list[dict]] = mapped_column(JSONB, default=list, server_default='[]')

    rating: Mapped[str] = mapped_column(String(10), default=Rating.ALL, server_default=Rating.ALL.value)
    visibility: Mapped[str] = mapped_column(
        String(10), default=Visibility.PRIVATE, server_default=Visibility.PRIVATE.value
    )

    latest_version: Mapped[int | None] = mapped_column(Integer, default=None)
    published_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    # 운영자가 숨긴 시각(#678). 숨긴 캐릭터는 공개여도 공개 목록, 남의 새 대화, 남이 보는 그림에서 빠진다.
    # 주인은 계속 쓴다. 운영자만 푼다(app/operators/)
    hidden_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), default=None)
    # 관심(하트)을 둔 사람의 수(#989). 두고 거둘 때 같은 트랜잭션에서 하나씩 더하고 뺀다(app/hearts/repository.py).
    # 목록마다 세지 않으려고 적어 둔다
    heart_count: Mapped[int] = mapped_column(Integer, default=0, server_default='0')
    # 대화(캐릭터)나 세션(세계관)을 시작한 모든 수(#985). 그 서버에서 받아 올 때마다 고친다(app/stats/repository.py).
    # 카드에 보인다. 한 시간까지 늦다
    start_count: Mapped[int] = mapped_column(Integer, default=0, server_default='0')

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )


class CharacterVersion(Base):
    """
    캐릭터의 판 하나. 게시할 때의 초안을 굳힌 문서(document)다. 바뀌지 않는다.

    캐릭터를 지우면 판도 지워진다. 이미 가져간 대화는 사본으로 돈다.
    """

    __tablename__ = 'character_versions'
    __table_args__ = (
        UniqueConstraint('character_id', 'number', name='uq_character_versions_number'),
        CheckConstraint('number >= 1', name='number_positive'),
        CheckConstraint(f"rating IN ('{Rating.ALL}', '{Rating.ADULT}')", name='rating_allowed'),
        # 공개 목록의 이름 검색(ILIKE '%글%')을 빠르게 하는 글자 조각 색인(#984, app/search.py).
        # 연산자 묶음은 extensions 스키마의 pg_trgm 것이다(docker/postgres/init/03-extensions.sql)
        Index(
            'ix_character_versions_name_trgm',
            literal_column("(document ->> 'name')").label('name'),
            postgresql_using='gin',
            postgresql_ops={'name': 'extensions.gin_trgm_ops'},
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    character_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('characters.id', ondelete='CASCADE'), index=True)
    number: Mapped[int] = mapped_column(Integer)
    note: Mapped[str] = mapped_column(String(VERSION_NOTE_MAX_LENGTH), default='', server_default='')
    # 이 판의 등급. 문서의 rating 과 같다. 공개 목록이 판의 등급으로 거른다(초안의 등급을 바꿔도 다음 판까지 이 값이다)
    rating: Mapped[str] = mapped_column(String(10))
    # 굳힌 문서. 모양은 app/characters/documents.py 의 CharacterDocument 다
    document: Mapped[dict] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())


class CharacterHeart(Base):
    """
    한 사람이 캐릭터 하나에 둔 관심(#989). 둘 수 있는 것은 그 사람이 볼 수 있는 공개(또는 링크 공개) 캐릭터이다.

    한 사람에 한 번이다(기본 키). 캐릭터을 지우면 함께 지워진다. 탈퇴하면 그 사람의 것을 지운다.
    """

    __tablename__ = 'character_hearts'
    __table_args__ = (
        # 내 관심 작품: 최근에 둔 것부터
        Index('ix_character_hearts_user_created', 'user_id', 'created_at'),
    )

    # 인증 서버의 public_id 다
    user_id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True)
    character_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey('characters.id', ondelete='CASCADE'), primary_key=True, index=True
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
