# trpg-server/app/rounds/trade_claims.py

"""
서술이 엔진이 하지 않은 거래를 썼는지 어림한다(F38). 로그로만 센다. 서술을 바꾸거나 막지 않는다.

엔진은 행동(사기, 팔기, 건네기, 돈 건네기, 물건 쓰기, 줍기, 훔치기, 빼앗기)으로만 소지품과 돈을 바꾼다.
보는 것은 둘이다.
  - 라운드: 그런 결과가 하나도 없는 라운드인데 서술에 "샀다", "건넸다", "거래를 마쳤다" 같은 말이 있다
  - 사람: 누군가는 실제로 거래했지만, 글로만 사거나 건네려 한 다른 캐릭터를 서술이 이름을 대며 거래를 마쳤다고 썼다.
    여럿이 앉은 테이블에서 한 사람이 제대로 사면 라운드의 검사가 조용해지는 것을 메운다

말로만 찾으므로 틀릴 수 있다(NPC 끼리의 거래, 지난 일의 회상).
사람의 검사는 이름과 마친 말이 한 문장에 있을 때만 잡는다. 대명사로 쓴 문장("그도 하나 샀다")은 지나간다.
얼마나 나는지 본 뒤에 다음을 정한다.
평가 도구(evals/state)가 같은 함수로 실제 모델의 서술을 잰다. DB 도 모델도 모른다.
"""

import re

from app.rounds.narrator import Move

# 거래나 물건이 오간 것을 마친 말. 하려는 말("사려고", "건네주려")은 넣지 않는다.
# "받았다"는 넓어서(편지를 받았다) 돈이나 값을 받은 것만 센다(F43: "주머니에서 은전을 꺼내어 받았다")
TRADE_WORDS = re.compile(
    r'(샀다|사 들였|사들였|구입했|팔았|팔아 넘겼|건넸|건네준|건네 준|건네주었|건네 주었|건네줬|건네받'
    r'|값을 치렀|거래를 마|(?:돈|값|은전|금화|동전|닢)[을를]?[^.\n]{0,15}받았)'
)
# 선언의 글이 사고팔거나 건네려 한 말. 엔진의 결과에 없으면 하려던 것일 뿐이다
INTENT_WORDS = re.compile(
    r'(산다|삽니다|사겠|사려|살게|사고 싶|구입|구매|판다|팝니다|팔겠|팔려|팔게'
    r'|건넨다|건넵니다|건네겠|건네려|건네준다|값을 치[르른를]|거래한다|거래하)'
)
# 문장의 끝. 마침표·물음표·느낌표·말줄임표와 닫는 따옴표 뒤의 빈칸, 그리고 줄바꿈
SENTENCE_END = re.compile(r'(?<=[.!?…"”’」])\s+|\n+')


def claims_trade(scene: str) -> bool:
    """서술에 거래나 물건이 오간 것을 마친 말이 있는가."""
    return TRADE_WORDS.search(scene) is not None


def sentences_of(scene: str) -> list[str]:
    """서술을 문장으로 나눈다. 빈 조각은 버린다."""
    return [sentence for sentence in SENTENCE_END.split(scene) if sentence.strip()]


def claims_trade_by(scene: str, name: str) -> bool:
    """서술의 한 문장에 이 이름과 거래를 마친 말이 함께 있는가."""
    return any(name in sentence and claims_trade(sentence) for sentence in sentences_of(scene))


def has_exchange(move: Move) -> bool:
    """이 캐릭터의 행동이 엔진에서 소지품이나 돈을 바꿨는가. 이룬 퀘스트가 가져간 물건도 넣는다."""
    notes = (move.trade, move.pay, move.item_action, move.take, move.steal, move.loot, move.put_down)
    return any(note is not None for note in notes) or bool(move.handed_over)


def wants_exchange(move: Move) -> bool:
    """이 캐릭터의 선언의 글이 사고팔거나 건네려 했는가."""
    return move.content is not None and INTENT_WORDS.search(move.content) is not None


def unbacked_for(move: Move, scene: str) -> bool:
    """글로는 사고팔거나 건네려 했고 엔진의 결과에는 없는 캐릭터를, 서술이 이름을 대며 거래를 마쳤다고 썼는가."""
    return wants_exchange(move) and not has_exchange(move) and claims_trade_by(scene, move.character_name)


def unbacked_trade(moves: list[Move], scene: str) -> bool:
    """엔진이 바꾼 소지품이나 돈이 없는데 서술이 거래를 마쳤다고 썼는가. 라운드로 보고, 그다음 사람마다 본다."""
    if not claims_trade(scene):
        return False
    if not any(has_exchange(move) for move in moves):
        return True
    return any(unbacked_for(move, scene) for move in moves)
