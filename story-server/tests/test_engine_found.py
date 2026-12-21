# story-server/tests/test_engine_found.py

"""
즉흥 물건의 엔진(app/engine/found.py, F27)을 검증한다. DB 도 모델도 쓰지 않는다.

보는 것.
  - 이름을 다듬고(빈칸·줄바꿈은 하나의 빈칸), 쓸 수 없는 이름(빈 것, 긴 것, 꺾쇠·세로줄·콜론·제어 글자)을 막는다
  - 판의 물건(id 나 이름, 대소문자 무시)과 같으면 막는다. 판이 허용하지 않으면 막는다
  - 넣으면 found:이름 으로 하나 는다. 상한(FOUND_LIMIT)에 닿으면 막는다. 판의 물건은 세지 않는다
  - 버리면 하나 준다. 즉흥 물건이 아니거나 없으면 막는다
  - 소지품 키와 이름을 오간다
"""

from types import MappingProxyType

import pytest

from app.engine import found
from app.engine.found import FOUND_LIMIT, FoundRefusal, FoundRefused
from app.engine.state import StoryState
from app.engine.world import World

WORLD_ITEMS = (('rusty_key', '녹슨 열쇠'), ('flower', 'Flower'))


def world(**fields) -> World:
    return World.model_validate(
        {
            'slots': [{'id': 'morning', 'name': '아침', 'start_hour': 7}],
            'start_slot': 'morning',
            'start_place': 'home',
            **fields,
        }
    )


def state(items: dict[str, int] | None = None) -> StoryState:
    return StoryState(minutes=420, place='home', items=MappingProxyType(items or {}))


def refused(reason: FoundRefusal):
    return pytest.raises(FoundRefused, match=reason.value)


def test_a_name_is_tidied():
    assert found.check_found(world(), state(), '  낡은 \n  회중시계 ', WORLD_ITEMS) == '낡은 회중시계'


@pytest.mark.parametrize('name', ['', '   ', '가' * 21, '<b>', '시계|메모', 'a:b', '종\x07소리'])
def test_a_bad_name_is_refused(name: str):
    with refused(FoundRefusal.BAD_NAME):
        found.check_found(world(), state(), name, WORLD_ITEMS)


@pytest.mark.parametrize('name', ['녹슨 열쇠', 'RUSTY_KEY', 'flower'])
def test_a_world_item_cannot_be_found(name: str):
    with refused(FoundRefusal.WORLD_ITEM):
        found.check_found(world(), state(), name, WORLD_ITEMS)


def test_a_world_that_does_not_allow_found_items_refuses():
    assert world().found_items_allowed is True
    with refused(FoundRefusal.NOT_ALLOWED):
        found.check_found(world(found_items_allowed=False), state(), '조약돌', WORLD_ITEMS)


def test_adding_counts_up_and_the_limit_counts_only_found_items():
    held = found.add_found(found.add_found(state({'rusty_key': 3}), '조약돌'), '조약돌')

    assert dict(held.items) == {'rusty_key': 3, 'found:조약돌': 2}
    assert found.found_count(held) == 2

    full = state({'found:조약돌': FOUND_LIMIT - 1, 'found:시계': 1, 'rusty_key': 5})
    with refused(FoundRefusal.FULL):
        found.check_found(world(), full, '사진', WORLD_ITEMS)


def test_dropping_takes_one_and_only_found_items():
    dropped = found.drop_found(state({'found:조약돌': 2}), 'found:조약돌')
    gone = found.drop_found(dropped, 'found:조약돌')

    assert (dict(dropped.items), dict(gone.items)) == ({'found:조약돌': 1}, {})
    for item in ('rusty_key', 'found:없음'):
        with refused(FoundRefusal.NOT_HELD):
            found.drop_found(state({'rusty_key': 1}), item)


def test_keys_and_names():
    assert (found.found_key('시계'), found.found_name('found:시계'), found.found_name('rusty_key')) == (
        'found:시계',
        '시계',
        'rusty_key',
    )
    assert (found.is_found('found:시계'), found.is_found('rusty_key')) == (True, False)
    assert found.clean_note(' 탁자\n위에서 ' + '가' * 80) == ('탁자 위에서 ' + '가' * 80)[:60]


def test_a_picture_is_set_cleared_and_dropped_with_the_last_one():
    held = found.picture_found(state({'found:시계': 2}), 'found:시계', 'img-1')
    cleared = found.picture_found(held, 'found:시계', None)
    one_left = found.drop_found(held, 'found:시계')

    assert (dict(held.found_images), dict(cleared.found_images)) == ({'found:시계': 'img-1'}, {})
    assert dict(one_left.found_images) == {'found:시계': 'img-1'}
    assert dict(found.drop_found(one_left, 'found:시계').found_images) == {}
    with refused(FoundRefusal.NOT_HELD):
        found.picture_found(state(), 'found:시계', 'img-1')
