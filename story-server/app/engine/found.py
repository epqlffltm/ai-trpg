# story-server/app/engine/found.py

"""
즉흥 물건(F27). 판과 상태만 보는 순수 함수다.

사용자가 이야기 속에서 판에 없는 소품(시계, 조약돌 같은 것)을 주우면 모델이 이름을 제안하고(<changes> 의 found 줄),
서버가 여기서 검사한 뒤 사용자가 [넣기]를 누를 때만 소지품에 넣는다. 모델의 글만으로는 상태가 바뀌지 않는다.

  - 소지품의 키는 FOUND_PREFIX + 이름이다(found:낡은 회중시계). 판의 물건 id(영문자, 숫자, _, -)와 겹치지 않는다.
    판의 조건(has_item, gave_item), 효과(take_item), 선물 규칙은 판의 물건 id 만 가리키므로 즉흥 물건은
    문, 엔딩, 호감도에 쓰이지 않는다. 건네기와 버리기는 된다(건네도 호감도는 그대로다)
  - 이름은 앞뒤 빈칸을 떼고 가운데 빈칸을 하나로 줄인 1~NAME_MAX 자다. 제어 글자와 꺾쇠, 줄바꿈은 받지 않는다
  - 판의 물건과 이름(대소문자 무시)이나 id 가 같으면 막는다. 열쇠 같은 진행용 물건을 말로 얻는 우회를 막는다
  - 작품이 허용하지 않으면(World.found_items_allowed) 받지 않는다
  - 한 세션(가지)의 즉흥 물건은 모두 합쳐 FOUND_LIMIT 개까지다. 버리거나 건네면 자리가 생긴다
"""

import enum
import re
import unicodedata
from collections.abc import Iterable
from dataclasses import replace
from types import MappingProxyType

from app.engine.state import StoryState
from app.engine.world import World

FOUND_PREFIX = 'found:'
NAME_MAX = 20
NOTE_MAX = 60
FOUND_LIMIT = 100
# 이름에 쓰지 않는 글자. 꺾쇠(프롬프트의 표식), 세로줄(제안의 구분), 콜론은 키를 헷갈리게 한다
BANNED_CHARS = re.compile(r'[<>|:\n\r\t]')


class FoundRefusal(enum.StrEnum):
    """즉흥 물건을 받지 않는 까닭. 화면이 안내를 고른다."""

    NOT_ALLOWED = 'found_not_allowed'
    BAD_NAME = 'found_bad_name'
    WORLD_ITEM = 'found_world_item'
    FULL = 'found_full'
    NOT_HELD = 'not_held'


class FoundRefused(Exception):
    """그 즉흥 물건을 받지 않는다. reason 이 까닭이다."""

    def __init__(self, reason: FoundRefusal) -> None:
        super().__init__(reason)
        self.reason = reason


def is_found(item: str) -> bool:
    """소지품의 키가 즉흥 물건인가."""
    return item.startswith(FOUND_PREFIX)


def found_key(name: str) -> str:
    """이름의 소지품 키."""
    return f'{FOUND_PREFIX}{name}'


def found_name(item: str) -> str:
    """즉흥 물건의 키에서 이름. 즉흥 물건이 아니면 그대로."""
    return item[len(FOUND_PREFIX) :] if is_found(item) else item


def clean_name(raw: str) -> str:
    """이름을 다듬는다. 받을 수 없는 이름이면 FoundRefused(BAD_NAME)."""
    name = ' '.join(unicodedata.normalize('NFC', raw).split())
    if (
        not name
        or len(name) > NAME_MAX
        or BANNED_CHARS.search(name)
        or any(unicodedata.category(c) == 'Cc' for c in name)
    ):
        raise FoundRefused(FoundRefusal.BAD_NAME)
    return name


def clean_note(raw: str) -> str:
    """메모를 다듬는다. 줄바꿈을 빈칸으로 바꾸고 NOTE_MAX 자에서 자른다. 버리지는 않는다."""
    return ' '.join(raw.split())[:NOTE_MAX]


def found_count(state: StoryState) -> int:
    """소지품의 즉흥 물건의 수(개수를 모두 더한다)."""
    return sum(count for item, count in state.items.items() if is_found(item) and count > 0)


def is_full(state: StoryState) -> bool:
    """더 주울 자리가 없는가."""
    return found_count(state) >= FOUND_LIMIT


def require_new_name(name: str, world_items: Iterable[tuple[str, str]]) -> None:
    """판의 물건(id, 이름)과 같으면 FoundRefused(WORLD_ITEM)."""
    key = name.casefold()
    if any(key in (item_id.casefold(), item_name.strip().casefold()) for item_id, item_name in world_items):
        raise FoundRefused(FoundRefusal.WORLD_ITEM)


def check_found(world: World, state: StoryState, raw_name: str, world_items: Iterable[tuple[str, str]]) -> str:
    """
    즉흥 물건 하나를 받을 수 있는지 본다. 받으면 다듬은 이름, 아니면 FoundRefused.
    제안을 받을 때와 [넣기]를 누를 때 모두 부른다(그 사이에 소지품이 바뀌었을 수 있다).
    """
    if not world.found_items_allowed:
        raise FoundRefused(FoundRefusal.NOT_ALLOWED)
    name = clean_name(raw_name)
    require_new_name(name, world_items)
    if is_full(state):
        raise FoundRefused(FoundRefusal.FULL)
    return name


def add_found(state: StoryState, name: str) -> StoryState:
    """즉흥 물건 하나를 넣은 상태. 검사는 check_found 가 했다."""
    items = dict(state.items)
    key = found_key(name)
    items[key] = items.get(key, 0) + 1
    return replace(state, items=MappingProxyType(items))


def drop_found(state: StoryState, item: str) -> StoryState:
    """
    즉흥 물건 하나를 버린 상태. 즉흥 물건이 아니거나 없으면 FoundRefused(NOT_HELD).
    마지막 하나를 버리면 붙인 그림도 뗀다.
    """
    require_found(state, item)
    items = dict(state.items)
    items[item] -= 1
    images = dict(state.found_images)
    if items[item] <= 0:
        del items[item]
        images.pop(item, None)
    return replace(state, items=MappingProxyType(items), found_images=MappingProxyType(images))


def require_found(state: StoryState, item: str) -> None:
    """가진 즉흥 물건이 아니면 FoundRefused(NOT_HELD)."""
    if not is_found(item) or state.items.get(item, 0) < 1:
        raise FoundRefused(FoundRefusal.NOT_HELD)


def picture_found(state: StoryState, item: str, image_id: str | None) -> StoryState:
    """
    즉흥 물건에 사용자가 올린 그림을 붙이거나(None 이면 뗀다) 바꾼 상태(F28-b).
    가진 즉흥 물건이 아니면 FoundRefused(NOT_HELD). 그림이 사용자의 것인지는 보지 않는다(세션은 본인만 본다).
    """
    require_found(state, item)
    images = dict(state.found_images)
    if image_id is None:
        images.pop(item, None)
    else:
        images[item] = image_id
    return replace(state, found_images=MappingProxyType(images))
