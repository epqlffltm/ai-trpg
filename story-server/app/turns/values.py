# story-server/app/turns/values.py

"""
말 한 번이 들고 다니는 값들. ORM 객체가 아니라서 세션이 닫힌 뒤에도, 따로 도는 작업에서도 읽는다.
"""

import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from decimal import Decimal

from ai_core.provider import ChatMessage
from conversation_core.changes import Found

from app.conversations.schemas import StateOut
from app.turns.briefing import LoreText
from app.turns.models import Outcome
from app.turns.schemas import EarnedAchievementOut
from app.turns.segments import Labels, Segment


@dataclass(frozen=True)
class SavedMessage:
    """저장한 말. 응답에 싣는 값이다(세션 읽기의 말과 같은 칸)."""

    id: uuid.UUID
    parent_id: uuid.UUID | None
    role: str
    content: str
    status: str
    created_at: datetime
    segments: tuple[dict, ...] = ()
    cast: tuple[str, ...] = ()
    event_id: str | None = None
    ending_id: str | None = None
    chapter_id: str | None = None
    suggestions: tuple[str, ...] = ()
    # 모델이 제안한 즉흥 물건(F27). {"name", "note", "status"} 또는 None
    found_item: dict | None = None


# 로어북 항목을 가리키는 열쇠(로어북의 id, 항목의 id). 로어북의 id 가 없는 판이면 앞이 None 이다
type LoreKey = tuple[uuid.UUID | None, str]


@dataclass(frozen=True)
class LorePlan:
    """
    로어북을 뜻으로 찾아 더할 바탕(app/lore/recall.py). 상시와 키워드로 고른 것(ranked, block)과 함께 든다.
    world_id 는 판의 사본, entries 와 keys 는 판의 항목과 그 열쇠(같은 차례), query 는 찾는 글(최근 말 둘)이다.
    block 은 카드에 이미 넣은 "[로어북]" 블록이다(고른 것이 없으면 None). 뜻으로 찾은 것을 더하면 이것을 바꾼다.
    chars 는 그 블록에 든 항목의 글자(이름과 내용)의 합이다. 참고 자료는 로어북이 쓰고 남은 자리에만 들어간다.
    """

    world_id: uuid.UUID
    entries: tuple[LoreText, ...]
    keys: tuple[LoreKey, ...]
    ranked: tuple[int, ...]
    query: str
    block: str | None
    chars: int = 0


@dataclass(frozen=True)
class PromptOptions:
    """모델에 보낼 메시지를 만드는 설정. 설정(Settings)에서 온다."""

    # 지난 말의 양의 상한(글자). 최근 말부터 채운다
    context_chars: int
    # 다음 답 추천. 켜면 답 끝에 선택지 셋을 함께 받는다(conversation_core/suggestions.py)
    suggestions: bool = False


@dataclass(frozen=True)
class TurnStart:
    """begin_turn 이 만든 말 한 번. 그 뒤의 일은 이것만 들고 간다."""

    conversation_id: uuid.UUID
    generation_id: uuid.UUID
    owner_id: uuid.UUID
    model_slug: str
    reference: str
    price_code: str
    user_message: SavedMessage
    messages: list[ChatMessage]
    # 장면의 인물(인물의 id). 답의 말하는 사람은 이 안에서만 받는다(app/turns/segments.py)
    cast: tuple[str, ...] = ()
    # 표식의 이름 → 인물의 id, 장면에 없는 판의 인물이면 DROPPED(app/turns/segments.py 의 speaker_labels)
    labels: Labels = field(default_factory=dict)
    # 인물의 id → 고를 수 있는 표정의 이름들(app/turns/segments.py). 표정이 없는 인물은 없다
    expressions: Mapping[str, tuple[str, ...]] = field(default_factory=dict)
    # 사람의 말이나 행동 뒤의 상태(응답의 모양). turn 메시지에 싣는다
    state: StateOut | None = None
    # 이어서 출력이면 이어 쓰는 끊긴 답. 새 조각은 그 답에 붙는다(app/turns/service.py 의 extension_of)
    continued: SavedMessage | None = None
    # 로어북을 뜻으로 찾아 더할 바탕. 로어북의 항목이 없으면 None(app/lore/recall.py)
    lore: LorePlan | None = None
    # 참고 자료를 찾는 글(#1338). 판이 허용하고 사람이 켰을 때만 있다. 로어북 다음에 찾아 카드에 더한다. 아니면 None
    references: str | None = None
    # 이번 행동으로 처음 받은 업적들. turn 메시지에 싣는다(app/turns/service.py 의 record_achievements)
    achievements: tuple[EarnedAchievementOut, ...] = ()
    # 즉흥 물건을 제안받을 수 있으면 판의 물건들의 (id, 이름)(이름이 겹치는지 본다). 받지 않으면 None(F27)
    found_items: tuple[tuple[str, str], ...] | None = None
    # 답의 {img:…} 를 거를 코드·이름 → 코드(F28, conversation_core/images.py). 비어 있으면 모두 지운다
    images: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class TurnResult:
    """
    모델을 부른 결과. segments 가 비어 있으면 저장할 답이 없다.
    dropped 는 장면에 없는 인물의 줄을 버린 수다. suggestions 는 다 쓴 답의 다음 답 추천이다.
    """

    segments: tuple[Segment, ...]
    outcome: Outcome
    suggestions: tuple[str, ...] = ()
    # 모델이 답 끝에 제안한 즉흥 물건(검사 전). 다 쓴 답에만 있다(F27)
    found: Found | None = None
    error_code: str | None = None
    dropped: int = 0
    input_tokens: int | None = None
    output_tokens: int | None = None
    cost_usd: Decimal | None = None
    # 말 조각이 하나도 남지 않은 답(empty)의 모델 글. 저장하지 않는다. 설정이 켜졌을 때 앞부분만 로그에 남긴다(F42)
    empty_text: str | None = None
