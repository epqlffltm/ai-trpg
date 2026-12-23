# trpg-server/app/rounds/trade_claims.py

"""
서술이 엔진이 하지 않은 거래를 썼는지 어림한다(F38). 로그로만 센다. 서술을 바꾸거나 막지 않는다.

엔진은 행동(사기, 팔기, 건네기, 돈 건네기, 물건 쓰기, 줍기, 훔치기, 빼앗기)으로만 소지품과 돈을 바꾼다.
그런 결과가 하나도 없는 라운드인데 서술에 "샀다", "건넸다", "거래를 마쳤다" 같은 말이 있으면 어긋났을 수 있다.
말로만 찾으므로 틀릴 수 있다(NPC 끼리의 거래, 지난 일의 회상). 얼마나 나는지 본 뒤에 다음을 정한다.
DB 도 모델도 모른다.
"""

import re

from app.rounds.narrator import Move

# 거래나 물건이 오간 것을 마친 말. 하려는 말("사려고", "건네주려")은 넣지 않는다.
# "받았다"는 넓어서(편지를 받았다) 돈이나 값을 받은 것만 센다(F43: "주머니에서 은전을 꺼내어 받았다")
TRADE_WORDS = re.compile(
    r'(샀다|사 들였|사들였|구입했|팔았|팔아 넘겼|건넸|건네준|건네 준|건네주었|건네 주었|건네줬|건네받'
    r'|값을 치렀|거래를 마|(?:돈|값|은전|금화|동전|닢)[을를]?[^.\n]{0,15}받았)'
)


def claims_trade(scene: str) -> bool:
    """서술에 거래나 물건이 오간 것을 마친 말이 있는가."""
    return TRADE_WORDS.search(scene) is not None


def has_exchange(move: Move) -> bool:
    """이 캐릭터의 행동이 엔진에서 소지품이나 돈을 바꿨는가. 이룬 퀘스트가 가져간 물건도 넣는다."""
    notes = (move.trade, move.pay, move.item_action, move.take, move.steal, move.loot, move.put_down)
    return any(note is not None for note in notes) or bool(move.handed_over)


def unbacked_trade(moves: list[Move], scene: str) -> bool:
    """엔진이 바꾼 소지품이나 돈이 없는데 서술이 거래를 마쳤다고 썼는가."""
    return claims_trade(scene) and not any(has_exchange(move) for move in moves)
