# story-server/app/engine/state.py

"""
엔진이 보는 지금의 상태(docs/architecture/story.md 의 "세션과 기록"). 바꾸지 않는 값이다.

상태는 말(메시지)마다 붙어 저장된다. 그 표와 읽고 쓰는 길은 말을 만드는 조각에서 더한다.
여기서는 모양과, 판으로 처음의 상태를 만드는 것만 둔다.
"""

from dataclasses import dataclass, field
from types import MappingProxyType

from app.engine.clock import start_minutes
from app.engine.world import World


@dataclass(frozen=True)
class StoryState:
    """
    한 시점의 상태.

    minutes 는 시각(1일째 0시부터 흐른 분)이다. 며칠째와 시간대는 그 수에서 계산한다(app/engine/clock.py).
    place 는 사용자가 있는 장소다. items 는 소지품(물건 → 개수)이다.
    affection 은 인물마다의 호감도(인물 → 0~100), gifts 는 건넨 적이 있는 (인물, 물건)이다.
    seen 은 열린 적이 있는 이벤트, companions 는 동행 중인 인물(동행을 시작한 차례)이다.
    choosing 은 선택지를 고르기를 기다리는 이벤트다. 고르거나, 고르지 않고 다음으로 넘어가면 비운다
    (app/engine/events.py).
    cooldowns 는 고백에 실패한 인물마다 다시 고백할 수 있는 시각이다. ending 은 이 가지에서 본 엔딩이다
    (본 뒤에는 엔딩과 기한이 다시 일어나지 않고 고백을 받지 않는다, app/engine/endings.py).
    chapter 는 지금 장의 id 다(장이 없는 판은 None, app/engine/chapters.py). 엔진만 넘긴다.
    found_images 는 즉흥 물건(found:이름)마다 사용자가 붙인 그림의 id 다(F28-b, app/engine/found.py).
    cleared 는 이 계정이 세션을 시작할 때까지 본 엔딩이다(회차 혜택, 조건의 ending_seen). 세션에 굳혀 두고
    상태를 읽을 때 붙인다. 말마다 저장하지 않는다(app/turns/states.py). 엔진은 바꾸지 않는다.
    """

    minutes: int
    place: str
    items: MappingProxyType[str, int] = field(default_factory=lambda: MappingProxyType({}))
    affection: MappingProxyType[str, int] = field(default_factory=lambda: MappingProxyType({}))
    gifts: frozenset[tuple[str, str]] = frozenset()
    seen: frozenset[str] = frozenset()
    companions: tuple[str, ...] = ()
    choosing: str | None = None
    cooldowns: MappingProxyType[str, int] = field(default_factory=lambda: MappingProxyType({}))
    ending: str | None = None
    chapter: str | None = None
    found_images: MappingProxyType[str, str] = field(default_factory=lambda: MappingProxyType({}))
    cleared: frozenset[str] = frozenset()


def start_items(world: World) -> dict[str, int]:
    """처음의 소지품. 같은 물건을 두 줄에 적었으면 더한다."""
    held: dict[str, int] = {}
    for entry in world.start_items:
        held[entry.item] = held.get(entry.item, 0) + entry.count
    return held


def start_state(world: World, cleared: frozenset[str] = frozenset()) -> StoryState:
    """
    판으로 만든 처음의 상태. 1일째 처음의 시간대가 시작하는 시각, 처음의 장소와 소지품, 인물마다의 시작 호감도,
    처음의 장이다.
    cleared 는 세션에 굳힌 계정의 본 엔딩이다.
    """
    return StoryState(
        minutes=start_minutes(world),
        place=world.start_place,
        items=MappingProxyType(start_items(world)),
        affection=MappingProxyType({member.id: member.affection.start for member in world.cast}),
        chapter=world.first_chapter(),
        cleared=cleared,
    )
