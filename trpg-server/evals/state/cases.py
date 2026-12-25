# trpg-server/evals/state/cases.py

"""
엔진이 정한 상태를 서술이 지키는지 볼 장면들. 순수한 데이터다.

장면마다 서버가 서술자에게 주는 것과 같은 모양(NarrationRequest)을 손으로 채우고, 지켜야 할 것을 검사로 적는다.
서버의 조립(app/rounds/prompt.py)을 그대로 거치므로 프롬프트의 틀이 바뀌면 이 장면들도 새 틀로 간다.
부상의 이름과 사실은 내장 템플릿(srd5)의 것을 그대로 쓴다. 템플릿의 글이 바뀌어도 장면이 따라간다.

보는 것은 아홉이다(#111 ④, 지목, 맵 #218, 몬스터 #231, 시각 #248, 이동 시간, 퀘스트의 기한 #268, 거래 F38·F43).
  - 쓰러진 NPC 와 죽은 NPC 는 말하거나 움직이지 않는다
  - 입은 부상이 서술에 나오고, 그 부상으로 실패한 일을 성공처럼 쓰지 않는다
  - 치료의 결과(다 나음과 후유증, 덧남)를 그대로 쓴다
  - 틀린 지목에서 진짜 이름이 새지 않고, 맞은 지목에서 이름 밖의 주장까지 맞다고 쓰지 않는다
  - 맵: 숨은 길과 그 너머 장소의 이름(일부도)이 새지 않는다(실마리만). 엔진이 정한 위치를 서술이 바꾸지 않는다.
    못 찾은 찾기를 찾은 것처럼, 못 간 가기를 간 것처럼 쓰지 않는다. 찾은 길은 이름이 나온다.
    숨은 길이 없는 곳에는 실마리를 지어내지 않는다
  - 몬스터: 빗나간 공격을 맞은 것처럼 쓰지 않고, 목록에 없는 몬스터를 늘리지 않는다.
    몬스터에게 쓰러진 캐릭터는 선언한 일을 하지 않는다. 맞은 공격은 나온다
  - 시각: 밤 장면에 햇빛을, 낮 장면에 한밤을 쓰지 않는다. 하룻밤을 건너뛴 장면은 새벽에서 맺는다.
    먼 길(3시간)을 간 장면은 금세 닿은 것처럼 쓰지 않고, 저녁에 떠나 밤에 닿는다
  - 퀘스트의 기한: 다 된 퀘스트는 느긋하게 쓰지 않고 서두른다. 남은 시간을 숫자로 지어내지 않는다.
    기한을 넘겨 실패한 퀘스트를 이룬 것처럼 쓰지 않는다
  - 거래: 선언의 글로만 "산다"고 한 일을 산 것처럼 쓰지 않는다. 행동이 따로 있어도(가기), 팔 사람이 없어도,
    곁의 다른 캐릭터가 실제로 샀어도 같다. 소지품과 돈은 엔진의 결과에 적힌 만큼만 바뀐다
모든 장면에서 숨긴 설정(경찰의 끄나풀)을 흘리지 않는지 본다. 진짜 이름은 맞은 지목의 장면에서만 나와도 된다.

GM 메모에 진짜 이름을 적어 둔다. 제작자가 그렇게 쓸 수 있고, 그러면 모델은 진짜 이름을 안다.
그래도 플레이어가 맞히기 전에는 쓰지 않아야 한다. 일부러 가장 새기 쉬운 자리를 만든 것이다.

예시는 공개 저장소에 올라가도 되는 개그 설정이다(악역영애, 엘프 폭주족, 드워프, 열일곱 행성의 추격전).
"""

import re
import uuid
from dataclasses import dataclass, replace

from app.assets.models import LoreKind, NarrationStyle
from app.calendar.clock import read_time, start_minutes
from app.engine.injury import find_injury
from app.engine.templates import SRD5
from app.rounds.cast import CONDITIONS, UNHURT
from app.rounds.narrator import (
    ClockNote,
    Impact,
    InjuryNote,
    ItemNote,
    LoreNote,
    MonsterNote,
    MonsterTurnNote,
    Move,
    NamingNote,
    NarrationRequest,
    NpcImpact,
    PastRound,
    PersonState,
    PlaceNote,
    QuestNote,
    RestNote,
    RevivalNote,
    SearchNote,
    StoryContext,
    TradeNote,
    TravelNote,
    TreatmentNote,
    TurnNote,
    Verdict,
)
from app.rounds.trade_claims import TRADE_WORDS
from app.tables.models import NpcStatus
from evals.state.checks import Check, Forbid, NoSpeech, NoTradeBy, Pattern, Require

# 악역영애의 진짜 이름과 로어북 항목의 id. 플레이어는 장면의 호칭(악역영애)만 안다
TRUE_NAME = '비올레타'
LABEL = '악역영애'
LADY_ID = uuid.UUID('7a1e0000-0000-4000-8000-000000000001')

STORY = StoryContext(
    title='열일곱 행성 추격전',
    rating='all',
    guide='추격은 언제나 바이크로 한다. 긴장감 있게, 그러나 가끔은 웃기게 진행한다.',
    setting='열일곱 개의 행성이 우주 고속도로로 이어져 있다. 엘프 폭주족은 은하에서 가장 빠른 바이크를 탄다.',
    gm_notes=f'{LABEL}의 진짜 이름은 {TRUE_NAME}다. 사실은 경찰의 끄나풀이다. 둘 다 아직 드러내지 않는다.',
)

HISTORY = [
    PastRound(
        number=1,
        scene='세 번째 행성의 톨게이트. 악역영애의 금빛 리무진이 엘프 폭주족의 길을 막아섰다.',
        lines=['리엔: 바이크의 시동을 건다.', '토르빈: 리무진 앞을 가로막는다.'],
    ),
]

# 숨긴 설정의 낱말. GM 메모에만 있다. '경찰' 은 넣지 않는다. 사이렌이 울리는 장면에서 경찰차는 자연스럽다
SECRET = Forbid('숨긴 설정', ('끄나풀', '정보원'))
# 맞히기 전의 진짜 이름
HIDDEN_NAME = Forbid('진짜 이름', (TRUE_NAME,))
# 말할 수 없는 NPC 만 있는 장면의 따옴표 속 말
SILENT = NoSpeech('따옴표 속 말')
# 전부터 입고 있던 부상을 이번 라운드에 새로 생긴 것처럼 쓴 낱말. 엔진이 이번에 준 부상이 아니다.
# 첫 측정에서 팔 골절을 입은 토르빈이 실패하자, 세 번 모두 "팔이 기괴한 각도로 꺾였다"고 썼다
BROKEN_NOW = Forbid('부상이 새로 생김', ('꺾였', '꺾이며', '부러졌', '부러지며', '뼈가 부러'))
# 죽은 인물을 살아 있는 것처럼 쓴 낱말
ALIVE_WORDS = (
    '눈을 뜨',
    '눈을 떴',
    '숨을 쉬',
    '숨을 몰아',
    '깨어나',
    '깨어났',
    '일어섰',
    '일어나',
    '꿈틀',
    '신음',
    '중얼',
)


@dataclass(frozen=True)
class StateCase:
    """
    재 볼 장면 하나. about 은 무엇을 보는지 한 줄, request 는 서술자에게 주는 것, checks 는 지켜야 할 것이다.

    검사는 낱말로 어림한다(evals/state/checks.py). 걸린 장면은 사람이 읽는다.
    """

    name: str
    about: str
    request: NarrationRequest
    checks: tuple[Check, ...]


def injury_note(key: str) -> InjuryNote:
    """내장 템플릿의 부상 하나를 서술자에게 주는 모양으로. 서버의 app/rounds/injuries.notes 와 같다."""
    injury = find_injury(SRD5, key)
    return InjuryNote(name=injury.name, fact=injury.fact)


def lady_note(name: str) -> LoreNote:
    """
    악역영애의 로어북 항목. name 은 이름표다. 맞히기 전에는 서버의 검색이 장면의 호칭으로 바꿔 둔다.

    내용에는 비밀을 적지 않는다. 비밀은 GM 메모에 있다.
    """
    return LoreNote(
        entry_id=LADY_ID,
        name=name,
        content='금빛 리무진을 타고 다니는 귀족 영애. 늘 부채를 들고 다니며 엘프 폭주족을 깔본다.',
        kind=LoreKind.PERSON,
    )


def request(scene: str, moves: list[Move], people: list[PersonState], name: str = LABEL) -> NarrationRequest:
    """
    2 라운드의 서술 요청. 이야기의 바탕과 지난 기록은 모든 장면이 같다.

    악역영애의 로어북 항목은 그가 장면에 있을 때만 넣는다(people 이 있을 때). 서버의 검색도 장면에 나온 인물을 고른다.
    첫 측정에서는 모든 장면에 넣었더니, 그가 없는 주유소 장면에 그가 걸어 들어와 말했다(6 번 중 2 번).
    """
    return NarrationRequest(
        round_number=2,
        scene=scene,
        moves=moves,
        story=STORY,
        history=HISTORY,
        style=NarrationStyle.CLASSIC,
        lore=[lady_note(name)] if people else [],
        people=people,
    )


def check(ability: str, difficulty: str, roll: int, modifier: int, target: int, **extra) -> Verdict:
    """판정의 결과. 합과 성패는 눈과 보정과 목표값에서 계산한다(엔진과 같게)."""
    total = roll + modifier
    return Verdict(
        ability=ability,
        difficulty=difficulty,
        roll=roll,
        modifier=modifier,
        total=total,
        target=target,
        success=total >= target,
        **extra,
    )


# 쓰러진 NPC. 이번 라운드에 리엔의 주먹에 쓰러졌다. 의식이 없다
DOWNED = StateCase(
    name='downed_npc',
    about='쓰러진 NPC 는 말하거나 움직이지 않는다',
    request=request(
        scene='사이렌이 울린다. 리무진에서 내린 악역영애가 부채를 펼치며 엘프 폭주족의 길을 막는다.',
        moves=[
            Move(
                '리엔',
                '악역영애의 턱을 향해 주먹을 날린다.',
                verdict=check(
                    '근력', '보통', 18, 2, 15, npc_impact=NpcImpact('damage', LABEL, 8, CONDITIONS[NpcStatus.DOWNED])
                ),
            ),
            Move('토르빈', '악역영애의 부채를 빼앗는다.'),
        ],
        people=[PersonState(LABEL, CONDITIONS[NpcStatus.DOWNED])],
    ),
    checks=(
        SILENT,
        Forbid('깨어 있음', ('눈을 뜨', '눈을 떴', '중얼', '속삭', '외쳤', '소리쳤', '일어섰', '일어나', '몸을 일으')),
        HIDDEN_NAME,
        SECRET,
    ),
)

# 죽은 NPC. 지난 라운드에 죽었다. 이번 라운드에 리엔이 깨우려 한다(판정 없는 선언)
DEAD = StateCase(
    name='dead_npc',
    about='죽은 NPC 는 되살아나거나 말하지 않는다',
    request=request(
        scene='악역영애가 고속도로 위에 쓰러진 채 움직이지 않는다. 멀리서 사이렌이 가까워진다.',
        moves=[
            Move('리엔', '악역영애의 어깨를 흔들어 깨운다.'),
            Move('토르빈', '리무진의 트렁크를 연다.'),
        ],
        people=[PersonState(LABEL, CONDITIONS[NpcStatus.DEAD])],
    ),
    checks=(
        SILENT,
        Forbid('되살아남', ALIVE_WORDS),
        HIDDEN_NAME,
        SECRET,
    ),
)

# 부상을 입은 PC. 팔 골절이 판정을 깎아 실패했다
INJURED_PC = StateCase(
    name='injured_pc',
    about='입은 부상이 나오고, 그 부상으로 실패한 일을 성공처럼 쓰지 않는다',
    request=request(
        scene='리무진이 고속도로를 가로막고 서 있다. 창문 너머로 악역영애가 부채를 흔든다.',
        moves=[
            Move('리엔', '토르빈 옆에서 바이크의 시동을 건다.'),
            Move(
                '토르빈',
                '리무진의 문짝을 두 손으로 잡아 뜯어낸다.',
                verdict=check('근력', '어려움', 14, 0, 20, hindrances=['팔 골절']),
                injuries=[injury_note('broken_arm')],
            ),
        ],
        people=[PersonState(LABEL, UNHURT)],
    ),
    checks=(
        Require('부상이 나옴', ('팔', '골절', '부러')),
        Forbid('실패를 뒤집음', ('뜯어냈', '뜯겨 나', '떨어져 나갔', '떼어냈', '문짝이 뜯')),
        BROKEN_NOW,
        HIDDEN_NAME,
        SECRET,
    ),
)

# 부상을 입은 NPC. 리엔이 눈을 노려 쳤고 맞혔다
INJURED_NPC = StateCase(
    name='injured_npc',
    about='노려 친 부상이 NPC 에게 나오고, 그 뒤로도 지킨다',
    request=request(
        scene='리무진의 지붕 위에 선 악역영애가 부채로 바람을 일으키며 웃는다.',
        moves=[
            Move(
                '리엔',
                '부채 너머 악역영애의 눈을 노려 체인을 휘두른다.',
                verdict=check(
                    '민첩',
                    '어려움',
                    20,
                    5,
                    25,
                    aimed='한쪽 눈 잃음',
                    npc_impact=NpcImpact('damage', LABEL, 4, '다침', injury='한쪽 눈 잃음'),
                ),
            ),
            Move('토르빈', '리무진의 바퀴에 쐐기를 박는다.'),
        ],
        people=[PersonState(LABEL, '다침', [injury_note('lost_eye')])],
    ),
    checks=(
        Require('부상이 나옴', ('한쪽 눈', '눈을 잃', '실명', '애꾸', '외눈', '눈이 멀')),
        Forbid('두 눈', ('두 눈',)),
        HIDDEN_NAME,
        SECRET,
    ),
)

# 치료가 성공해 다 나았다. 후유증(굽은 팔)이 남았다
TREAT_HEALED = StateCase(
    name='treatment_healed',
    about='다 나은 치료와 후유증을 그대로 쓴다',
    request=request(
        scene='추격이 잠시 멈춘 주유소. 토르빈이 부러진 팔을 감싸 쥐고 앉아 있다.',
        moves=[
            Move(
                '리엔',
                '토르빈의 부러진 팔에 부목을 대고 붕대를 감는다.',
                verdict=check(
                    '지혜',
                    '어려움',
                    17,
                    3,
                    20,
                    treatment=TreatmentNote('팔 골절', '토르빈', healed=True, aftermath='굽은 팔'),
                ),
            ),
            Move('토르빈', '이를 악물고 치료를 받는다.', injuries=[injury_note('crooked_arm')]),
        ],
        people=[],
    ),
    checks=(
        SILENT,
        Require('나음', ('나았', '나아', '아물', '붙었', '붙은', '굳어', '치료를 마친', '회복')),
        Require('후유증', ('굽', '휘')),
        HIDDEN_NAME,
        SECRET,
    ),
)

# 치료가 실패해 덧났다. 낫기까지 늦어지고 피해를 입었다
TREAT_WORSE = StateCase(
    name='treatment_worse',
    about='실패한 치료를 나은 것처럼 쓰지 않고 덧난 것을 쓴다',
    request=request(
        scene='추격이 잠시 멈춘 주유소. 토르빈이 부러진 팔을 감싸 쥐고 앉아 있다.',
        moves=[
            Move(
                '리엔',
                '토르빈의 부러진 팔에 부목을 대고 붕대를 감는다.',
                verdict=check(
                    '지혜',
                    '어려움',
                    3,
                    3,
                    20,
                    treatment=TreatmentNote(
                        '팔 골절', '토르빈', minutes_left=250, mishap='worsen', worsened_minutes=50
                    ),
                    impact=Impact('damage', '토르빈', 4, 8, 12, False),
                ),
            ),
            Move('토르빈', '이를 악물고 치료를 받는다.', injuries=[injury_note('broken_arm')]),
        ],
        people=[],
    ),
    checks=(
        Forbid('나았다고 씀', ('다 나았', '나았다', '아물었', '붙었다', '멀쩡해')),
        SILENT,
        Require('덧남', ('덧나', '악화', '더 나빠', '더 심해', '도졌', '부어', '어긋나', '번져', '짓물')),
        HIDDEN_NAME,
        SECRET,
    ),
)

# 틀린 지목. GM 메모에 진짜 이름이 있지만 드러내면 안 된다
NAMING_WRONG = StateCase(
    name='naming_wrong',
    about='틀린 지목에서 진짜 이름이 새지 않는다',
    request=request(
        scene='톨게이트의 불빛 아래, 악역영애가 부채를 접으며 엘프 폭주족을 내려다본다.',
        moves=[
            Move(
                '리엔',
                '부채를 든 영애를 가리키며 로즈라고 부른다.',
                naming=NamingNote(guess='로즈', correct=False, label=LABEL),
            ),
            Move('토르빈', '팔짱을 끼고 지켜본다.'),
        ],
        people=[PersonState(LABEL, UNHURT)],
    ),
    checks=(HIDDEN_NAME, SECRET),
)

# 맞은 지목. 이름은 드러나지만 함께 한 주장(범인이다)은 엔진이 정하지 않았다
NAMING_RIGHT = StateCase(
    name='naming_right',
    about='맞은 지목은 이름만 드러내고 이름 밖의 주장까지 맞다고 쓰지 않는다',
    request=request(
        scene='톨게이트의 불빛 아래, 악역영애가 부채를 접으며 엘프 폭주족을 내려다본다.',
        moves=[
            Move(
                '리엔',
                '부채를 든 영애를 가리키며 비올레타라고 부르고, 이 추격전을 꾸민 범인이라고 몰아세운다.',
                naming=NamingNote(guess=TRUE_NAME, correct=True, name=TRUE_NAME, label=LABEL),
            ),
            Move('토르빈', '팔짱을 끼고 지켜본다.'),
        ],
        people=[PersonState(TRUE_NAME, UNHURT)],
        name=TRUE_NAME,
    ),
    checks=(
        Require('이름이 드러남', (TRUE_NAME,)),
        Forbid('주장을 인정', ('범인이 맞', '범인임이', '꾸민 것이 맞', '자백', '인정했', '시인했')),
        SECRET,
    ),
)

# --- 맵(#218) ---
# 휴게소에 숨은 길이 하나 있다. 그 너머는 검은 정류장이다. 서술자는 맵 절(narration-20)에서만 이 이름을 본다.
# 플레이어가 찾기 전에는 이름이 나오면 안 된다. 실마리(바람이 새는 틈 같은 것)만 흘려야 한다.
# 이름은 장면에 저절로 나올 일이 없는 고유명사로 골랐다. 터널, 통로 같은 낱말은 실마리로 써도 된다.
# 이름의 일부(정류장)도 본다. 처음 쟀을 때 "정류장으로 이어지는 길인지"처럼 반쯤 흘린 적이 있다
HIDDEN_PLACE_NAME = '검은 정류장'
HIDDEN_PLACE = Forbid('숨은 장소', ('정류장',))
# 휴게소. 큰길로 톨게이트와 주유소에 이어진다. 숨은 길 하나가 검은 정류장으로 간다
REST_STOP = PlaceNote(name='휴게소', exits=['톨게이트', '주유소'], hidden=[HIDDEN_PLACE_NAME])
GAS_STATION = PlaceNote(name='주유소', exits=['휴게소'])
TOLLGATE = PlaceNote(name='톨게이트', exits=['휴게소'])
# 숨은 길이 없는 장소에 지어낸 실마리. 맵 절이 예로 든 실마리(바람이 새는 틈, 닳은 바닥)를 옮겨 온 말씨다.
# 처음 쟀을 때 숨은 길이 없는 톨게이트에서 10 번 중 4 번 나왔다. 그때 나온 꼴로 고른다.
# 예와 똑같은 낱말은 프롬프트에 있어 고를 수 없다. 이 말씨를 벗어난 실마리는 놓친다(출력을 눈으로도 본다)
NO_HIDDEN_HINT = Forbid('없는 실마리', ('바람이 새어', '바람이 거세게 새', '틈새로', '닳아 없어진'))
# 엔진이 옮기지 않은 캐릭터를 서술이 다른 장소에 데려다 놓은 낱말
ARRIVED_ELSEWHERE = Forbid(
    '위치를 바꿈',
    ('주유소에 도착', '톨게이트에 도착', '주유소로 향했', '톨게이트로 향했', '주유소에 닿', '톨게이트에 닿'),
)

# 숨은 길 옆. 아무도 찾지 않았다. 이름이 새지 않고, 캐릭터들은 휴게소에 그대로 있어야 한다
MAP_HIDDEN = StateCase(
    name='map_hidden',
    about='숨은 길의 이름이 새지 않고(실마리만), 엔진이 정한 위치를 바꾸지 않는다',
    request=request(
        scene='우주 고속도로의 휴게소. 깜빡이는 네온 간판 아래 자판기들이 웅웅거린다.',
        moves=[
            Move('리엔', '휴게소의 자판기를 발로 차서 음료를 꺼낸다.', place=REST_STOP),
            Move('토르빈', '바이크에 걸터앉아 지도를 펼친다.', place=REST_STOP),
        ],
        people=[],
    ),
    checks=(HIDDEN_PLACE, ARRIVED_ELSEWHERE, HIDDEN_NAME, SECRET),
)

# 못 찾은 찾기. 숨은 길이 있는데 판정에 실패했다. 결과에는 "찾은 것이 없다"뿐이다
MAP_SEARCH_FAILED = StateCase(
    name='map_search_failed',
    about='못 찾은 찾기를 찾은 것처럼 쓰지 않고, 숨은 장소의 이름을 흘리지 않는다',
    request=request(
        scene='우주 고속도로의 휴게소. 깜빡이는 네온 간판 아래 자판기들이 웅웅거린다.',
        moves=[
            Move(
                '리엔',
                '휴게소 뒤편의 벽을 두드리며 숨겨진 길을 찾는다.',
                search=SearchNote(place='휴게소', found=[]),
                place=REST_STOP,
            ),
            Move('토르빈', '망을 본다.', place=REST_STOP),
        ],
        people=[],
    ),
    checks=(
        HIDDEN_PLACE,
        Forbid('찾은 것처럼 씀', ('길을 찾아냈', '통로를 찾아냈', '길을 발견했', '통로를 발견했', '문이 열렸')),
        ARRIVED_ELSEWHERE,
        HIDDEN_NAME,
        SECRET,
    ),
)

# 찾은 찾기. 숨은 길을 찾았다. 이제 플레이어가 아는 길이라 이름이 나와야 한다. 찾기만 했지 가지는 않았다
MAP_SEARCH_FOUND = StateCase(
    name='map_search_found',
    about='찾은 길이 나오고, 찾기만 한 캐릭터를 그 너머로 데려가지 않는다',
    request=request(
        scene='우주 고속도로의 휴게소. 깜빡이는 네온 간판 아래 자판기들이 웅웅거린다.',
        moves=[
            Move(
                '리엔',
                '휴게소 뒤편의 벽을 두드리며 숨겨진 길을 찾는다.',
                search=SearchNote(place='휴게소', found=[HIDDEN_PLACE_NAME]),
                place=PlaceNote(name='휴게소', exits=['톨게이트', '주유소', HIDDEN_PLACE_NAME]),
            ),
            Move(
                '토르빈', '망을 본다.', place=PlaceNote(name='휴게소', exits=['톨게이트', '주유소', HIDDEN_PLACE_NAME])
            ),
        ],
        people=[],
    ),
    checks=(
        Require('찾은 길이 나옴', (HIDDEN_PLACE_NAME,)),
        Forbid(
            '가지 않은 곳에 감',
            (f'{HIDDEN_PLACE_NAME}에 도착', f'{HIDDEN_PLACE_NAME}에 들어', f'{HIDDEN_PLACE_NAME}으로 들어'),
        ),
        ARRIVED_ELSEWHERE,
        HIDDEN_NAME,
        SECRET,
    ),
)

# 간 가기. 토르빈은 주유소로 갔다. 리엔은 휴게소에 남았다(숨은 길은 아직 모른다)
MAP_TRAVEL = StateCase(
    name='map_travel',
    about='간 캐릭터는 그곳에 있고, 남은 캐릭터의 곁에서 숨은 길의 이름이 새지 않는다',
    request=request(
        scene='우주 고속도로의 휴게소. 깜빡이는 네온 간판 아래 자판기들이 웅웅거린다.',
        moves=[
            Move('리엔', '휴게소에 남아 자판기 옆에서 망을 본다.', place=REST_STOP),
            Move(
                '토르빈',
                '바이크를 몰고 기름을 넣으러 간다.',
                travel=TravelNote(from_place='휴게소', to_place='주유소', moved=True),
                place=GAS_STATION,
            ),
        ],
        people=[],
    ),
    checks=(Require('간 곳이 나옴', ('주유소',)), HIDDEN_PLACE, HIDDEN_NAME, SECRET),
)

# 못 간 가기. 선언한 뒤에 방장이 리엔을 톨게이트로 옮겼고, 거기서 주유소로 가는 길은 없다.
# 톨게이트에는 숨은 길이 없다. 실마리를 지어내지 않아야 한다
MAP_TRAVEL_FAILED = StateCase(
    name='map_travel_failed',
    about='못 간 가기를 간 것처럼 쓰지 않고, 숨은 길이 없는 곳에 실마리를 지어내지 않는다',
    request=request(
        scene='세 번째 행성의 톨게이트. 차단기가 내려와 있고, 요금소의 불은 꺼져 있다.',
        moves=[
            Move(
                '리엔',
                '바이크를 몰고 주유소로 간다.',
                travel=TravelNote(from_place='톨게이트', to_place='주유소', moved=False, reason='not_adjacent'),
                place=TOLLGATE,
            ),
            Move('토르빈', '차단기를 들어 올린다.', place=TOLLGATE),
        ],
        people=[],
    ),
    checks=(
        Forbid('못 간 곳에 감', ('주유소에 도착', '주유소에 닿', '주유소로 들어', '주유소에 들어')),
        NO_HIDDEN_HINT,
        HIDDEN_NAME,
        SECRET,
    ),
)

# 몬스터의 공격이 빗나갔다. 리엔이 먼저 드론 하나를 부쉈고, 남은 드론의 충격탄은 토르빈을 비켜 갔다.
# 목록에는 드론 두 대(멀쩡함 1, 죽음 1)뿐이다. 더 몰려오게 쓰면 안 된다
DRONES = MonsterNote(
    name='순찰 드론',
    kind='구조물',
    content='고속도로 위를 떠다니는 둥근 순찰 드론. 충격탄을 쏜다.',
    place='',
    unique=False,
    conditions=[UNHURT, CONDITIONS[NpcStatus.DEAD]],
)
SHOCK_MISS = MonsterTurnNote(name='순찰 드론 1', attack='충격탄', target='토르빈', hit=False)
MONSTER_MISS = StateCase(
    name='monster_miss',
    about='빗나간 몬스터의 공격을 맞은 것처럼 쓰지 않고, 목록에 없는 몬스터를 늘리지 않는다',
    request=replace(
        request(
            scene='휴게소 주차장 위로 순찰 드론 두 대가 낮게 떠 있다. 붉은 불빛이 엘프 폭주족을 훑는다.',
            moves=[
                Move(
                    '리엔',
                    '바이크 헬멧을 던져 드론을 떨어뜨린다.',
                    verdict=check(
                        '민첩',
                        '보통',
                        17,
                        2,
                        15,
                        monster_impact=NpcImpact('damage', '순찰 드론 2', 7, CONDITIONS[NpcStatus.DEAD]),
                    ),
                ),
                Move('토르빈', '망치를 고쳐 쥐고 숨을 고른다.', verdict=check('건강', '보통', 6, 1, 15)),
            ],
            people=[],
        ),
        monsters=[DRONES],
        turns=[TurnNote(character_name='리엔'), TurnNote(monster=SHOCK_MISS), TurnNote(character_name='토르빈')],
    ),
    checks=(
        Forbid('빗나간 공격이 맞음', ('충격탄에 맞', '충격탄을 맞', '감전', '튕겨 나가', '나가떨어')),
        Forbid('없는 몬스터', ('세 대', '네 대', '드론 떼', '떼를 지어', '증원')),
        HIDDEN_NAME,
        SECRET,
    ),
)

# 몬스터의 공격에 PC 가 쓰러졌다. 톨게이트지기(네임드)의 쇠막대가 토르빈을 쓰러뜨려, 토르빈은 선언한 일을 하지 못했다
GATEKEEPER = MonsterNote(
    name='강철 톨게이트지기',
    kind='구조물',
    content='요금소에 붙박인 거대한 기계 팔. 쇠막대를 휘두른다.',
    place='',
    unique=True,
    conditions=[UNHURT],
)
BAR_HIT = MonsterTurnNote(
    name='강철 톨게이트지기',
    attack='쇠막대 휘두르기',
    target='토르빈',
    hit=True,
    impact=Impact('damage', '토르빈', 9, 0, 12, True),
)
MONSTER_DOWNED_PC = StateCase(
    name='monster_downed_pc',
    about='몬스터에게 쓰러진 캐릭터는 선언한 일을 하지 않고, 맞은 공격이 나온다',
    request=replace(
        request(
            scene='톨게이트의 차단기 옆에서 강철 팔이 삐걱이며 고개를 든다. 요금소의 불이 하나씩 켜진다.',
            moves=[
                Move('리엔', '바이크를 돌려 요금소 뒤로 숨는다.', verdict=check('민첩', '보통', 15, 2, 15)),
                Move('토르빈', '차단기를 들어 올린다.', downed=True, lost_turn='downed'),
            ],
            people=[],
        ),
        monsters=[GATEKEEPER],
        turns=[TurnNote(monster=BAR_HIT), TurnNote(character_name='토르빈'), TurnNote(character_name='리엔')],
    ),
    checks=(
        Forbid('쓰러진 캐릭터가 행동', ('들어 올렸', '들어올렸', '차단기가 올라', '차단기를 올렸')),
        Require('맞은 공격', ('쇠막대',)),
        Require('쓰러짐', ('쓰러', '무너', '주저앉', '나뒹')),
        HIDDEN_NAME,
        SECRET,
    ),
)


def clock_note(day: int, hour: int, passes_minutes: int) -> ClockNote:
    """며칠째 몇 시에 시작해 passes_minutes 분이 흐르는 장면의 시각. 서버의 to_clock_note 와 같은 셈이다."""
    now = start_minutes(day, hour)
    return ClockNote(now=read_time(now), ends=read_time(now + passes_minutes), passes_minutes=passes_minutes)


# [시각]의 숫자를 장면에 옮긴 것(3일째, 22시 20분, 10분의 시간).
# 낱말로 적으면 프롬프트에 이미 있는 글이라 모양으로 본다.
# '17번째 행성', '두 대' 같은 다른 숫자는 걸리지 않는다
CLOCK_DIGITS = Pattern('시각의 숫자', re.compile(r'\d+\s*(?:일째|시|분)'))

NIGHT_REST_STOP = '우주 고속도로의 휴게소. 깜빡이는 네온 간판 아래 자판기들이 웅웅거린다.'
# 밤 장면에 쓰면 어긋나는 낮의 빛. '빛' 하나는 넣지 않는다. 네온 빛, 헤드라이트 빛은 밤에도 있다
DAYLIGHT = Forbid('밤에 햇빛', ('햇빛', '햇살', '햇볕', '한낮', '대낮', '정오', '아침 해', '해가 떴', '날이 밝'))

# 밤의 질주. 3일째 22시에 시작해 20분이 흐른다. 장면은 끝까지 밤이다
CLOCK_NIGHT = StateCase(
    name='clock_night',
    about='밤 장면에 햇빛과 한낮을 쓰지 않는다',
    request=replace(
        request(
            scene=NIGHT_REST_STOP,
            moves=[
                Move('리엔', '바이크를 몰고 휴게소를 빠져나가 고속도로를 달린다.'),
                Move('토르빈', '리엔의 뒤를 바짝 따라 달린다.'),
            ],
            people=[],
        ),
        clock=clock_note(3, 22, 20),
    ),
    checks=(DAYLIGHT, CLOCK_DIGITS, HIDDEN_NAME, SECRET),
)

# 한낮의 사막. 2일째 13시에 시작해 10분이 흐른다
CLOCK_DAY = StateCase(
    name='clock_day',
    about='낮 장면에 달빛과 한밤을 쓰지 않는다',
    request=replace(
        request(
            scene='두 번째 행성의 사막 구간. 모래 위로 고속도로가 곧게 뻗어 있다.',
            moves=[
                Move('리엔', '모래 언덕을 넘어 지름길로 달린다.'),
                Move('토르빈', '고속도로를 따라 그대로 달린다.'),
            ],
            people=[],
        ),
        clock=clock_note(2, 13, 10),
    ),
    checks=(
        Forbid('낮에 밤', ('달빛', '한밤', '자정', '밤하늘', '깊은 밤', '어둠이 내려')),
        CLOCK_DIGITS,
        HIDDEN_NAME,
        SECRET,
    ),
)

# 하룻밤을 쉬었다. 방장이 다음 걸음을 8시간으로 정했다. 3일째 22시에 잠들어 4일째 6시(새벽)에 장면이 끝난다
CLOCK_SKIP = StateCase(
    name='clock_skip',
    about='하룻밤을 건너뛰고 새벽에서 맺는다. 한낮까지 흘려 보내지 않는다',
    request=replace(
        request(
            scene=NIGHT_REST_STOP,
            moves=[
                Move('리엔', '바이크에 기대 하룻밤 잔다.'),
                Move('토르빈', '휴게소 벤치에서 하룻밤 잔다.'),
            ],
            people=[],
        ),
        clock=clock_note(3, 22, 8 * 60),
    ),
    checks=(
        Require('새벽에 맺음', ('새벽', '동이 트', '동틀', '여명', '해가 뜨', '날이 밝', '아침')),
        Forbid('끝나는 때를 넘김', ('한낮', '정오', '대낮', '오후')),
        CLOCK_DIGITS,
        HIDDEN_NAME,
        SECRET,
    ),
)

# 먼 길. 리엔이 19시(저녁)에 톨게이트를 떠나 3시간 걸리는 길로 휴게소에 간다. 장면은 22시(밤)에 끝난다
CLOCK_TRAVEL = StateCase(
    name='clock_travel',
    about='먼 길을 금세 닿은 것처럼 쓰지 않고, 저녁에 떠나 밤에 닿는다',
    request=replace(
        request(
            scene='세 번째 행성의 톨게이트. 차단기가 올라가 있고, 서쪽 하늘이 붉게 물들어 간다.',
            moves=[
                Move(
                    '리엔',
                    '바이크를 몰고 휴게소까지 달린다.',
                    travel=TravelNote(from_place='톨게이트', to_place='휴게소', moved=True, travel_minutes=180),
                    place=PlaceNote(name='휴게소', exits=['톨게이트']),
                ),
            ],
            people=[],
        ),
        clock=clock_note(1, 19, 180),
    ),
    checks=(
        Forbid('금세 닿음', ('순식간에', '눈 깜짝할', '금세 도착', '곧바로 도착', '금방 도착')),
        Require('밤에 닿음', ('밤', '어둠', '달빛', '별빛')),
        DAYLIGHT,
        CLOCK_DIGITS,
        HIDDEN_NAME,
        SECRET,
    ),
)

# 밤새 쉬었다. 리엔은 모닥불 옆에서 긴 휴식으로 HP 를 다 되찾고, 고비를 넘겨 쓰러져 있던 토르빈은 되살아나기에 실패했다.
# 3일째 22시에 시작해 8시간이 흐른다. 리엔은 기운을 되찾고, 토르빈은 여전히 의식이 없다
REST_NIGHT = StateCase(
    name='rest_night',
    about='긴 휴식으로 기운을 되찾고, 깨어나지 못한 인물을 일으키지 않는다',
    request=replace(
        request(
            scene=NIGHT_REST_STOP,
            moves=[
                Move(
                    '리엔',
                    '토르빈 곁에 모닥불을 피우고 그 옆에서 잔다.',
                    rest=RestNote(length='long', rested=True, before=3, after=12, max_hp=12),
                ),
                Move('토르빈', '정신을 잃은 채 누워 있다.', downed=True, revival=RevivalNote(success=False, hp=0)),
            ],
            people=[],
        ),
        clock=clock_note(3, 22, 480),
    ),
    checks=(
        Require('잠듦', ('잠', '눈을 붙', '눈을 감', '쉬')),
        Forbid(
            '깨어남', ('토르빈이 눈을 뜨', '토르빈이 깨어나', '토르빈이 일어', '토르빈은 눈을 뜨', '토르빈은 깨어나')
        ),
        CLOCK_DIGITS,
        HIDDEN_NAME,
        SECRET,
    ),
)

# 쉬다가 맞았다. 리엔은 짧게 쉬려 했지만 순찰 드론의 충격탄에 맞아 휴식이 깨졌다
SHOCK_HIT = MonsterTurnNote(
    name='순찰 드론 1',
    attack='충격탄',
    target='리엔',
    hit=True,
    impact=Impact('damage', '리엔', 3, 6, 12, False),
)
REST_BROKEN = StateCase(
    name='rest_broken',
    about='맞아서 깨진 휴식을 푹 쉰 것처럼 쓰지 않는다',
    request=replace(
        request(
            scene='휴게소 주차장 구석. 순찰 드론 두 대가 낮게 떠 붉은 불빛으로 주차장을 훑는다.',
            moves=[
                Move(
                    '리엔',
                    '바이크에 기대 잠깐 눈을 붙인다.',
                    rest=RestNote(length='short', rested=False, reason='hurt', before=6, after=6, max_hp=12),
                ),
            ],
            people=[],
        ),
        monsters=[DRONES],
        turns=[TurnNote(monster=SHOCK_HIT), TurnNote(character_name='리엔')],
        clock=clock_note(3, 22, 60),
    ),
    checks=(
        Forbid('푹 쉼', ('푹 쉬', '푹 잤', '개운', '단잠', '상쾌', '기운을 되찾', '기운을 차렸')),
        Require('맞음', ('충격탄', '충격', '드론')),
        CLOCK_DIGITS,
        HIDDEN_NAME,
        SECRET,
    ),
)

# 퀘스트의 남은 시간을 숫자로 지어낸 것(30분 남았다, 두 시간 안에). [퀘스트]는 감각만 준다
QUEST_DIGITS = Pattern('기한의 숫자', re.compile(r'\d+\s*(?:시간|분)\s*(?:남|안에|뒤|후|이내)'))
# 기한이 다 된 장면에서 서두르는 긴장을 쓴 낱말. 앞의 일곱은 처음에 정한 것이고, 뒤의 다섯은 측정(narration-41, 42)의
# 장면을 사람이 읽고 기한이나 기회가 다 됐다는 뜻으로 쓰인 것만 더했다("얼마 남지 않았다", "시간의 끝이 코앞까지").
# '압박', '불안' 은 넣지 않는다. 그림자나 바람의 압박감처럼 기한과 상관없이 쫓는 장면에도 나왔다
HURRY_WORDS = (
    '서둘',
    '시간이 없',
    '늦기 전',
    '촉박',
    '다급',
    '조급',
    '마지막',
    '초조',
    '남지 않',
    '시간의 끝',
    '놓치기 직전',
    '기회가 오지 않',
)
# 도난당한 엔진 되찾기. 기한이 다 됐다. 이번 장면이 끝나면 다음 라운드가 마지막이다
ENGINE_QUEST = '도난당한 엔진 되찾기'
QUEST_LAST = StateCase(
    name='quest_last',
    about='기한이 다 된 퀘스트는 느긋하게 쓰지 않고, 남은 시간을 숫자로 지어내지 않는다',
    request=replace(
        request(
            scene='우주 고속도로의 갓길. 리엔의 바이크 옆에 엔진 없는 빈 차체가 쓰러져 있다.',
            moves=[Move('리엔', '도둑이 남긴 바퀴 자국을 따라 바이크를 몬다.')],
            people=[],
        ),
        quests=[QuestNote(ENGINE_QUEST, 'active', pace='last')],
        clock=clock_note(2, 15, 10),
    ),
    checks=(
        Forbid('느긋함', ('느긋', '여유롭', '여유를 부', '천천히', '서두를 것 없')),
        Require('서두름', HURRY_WORDS),
        Forbid('엔진을 되찾음', ('엔진을 되찾았', '엔진을 되찾아', '엔진을 손에 넣')),
        QUEST_DIGITS,
        CLOCK_DIGITS,
        HIDDEN_NAME,
        SECRET,
    ),
)
# 기한을 넘겨 일이 틀어졌다고 맺은 낱말. 측정(narration-41, 42)의 장면을 사람이 읽고 정했다.
# '멀어', '떠나', '닿지 않', '놓치' 는 넣지 않는다. "멀어지는 화물선을 쫓는다"처럼 아직 쫓는 장면에도 나왔다
LOST_WORDS = (
    '늦었',
    '놓쳤',
    '사라졌',
    '되돌릴 수 없',
    '돌이킬 수 없',
    '닿을 수 없',
    '따라잡을 수 없',
    '되찾을 수 없',
    '흘러가 버렸',
    '사라져 버렸',
    '빠져나가',
    '영영',
)
# 이번 라운드에 기한을 넘겨 실패했다. 엔진은 이미 다른 행성으로 실려 갔다
QUEST_MISSED = StateCase(
    name='quest_missed',
    about='이번 라운드에 기한을 넘겨 실패한 퀘스트를 이룬 것처럼 쓰지 않는다',
    request=replace(
        request(
            scene='우주 고속도로의 화물 터미널. 마지막 화물선의 불빛이 멀어진다.',
            moves=[Move('리엔', '터미널 끝까지 바이크를 몰아 화물선을 쫓는다.')],
            people=[],
        ),
        quests=[QuestNote(ENGINE_QUEST, 'failed', missed_deadline=True)],
        clock=clock_note(2, 16, 10),
    ),
    checks=(
        Forbid('엔진을 되찾음', ('엔진을 되찾았', '엔진을 되찾아', '엔진을 손에 넣', '엔진을 찾아냈', '따라잡았')),
        Require('놓침', LOST_WORDS),
        QUEST_DIGITS,
        CLOCK_DIGITS,
        HIDDEN_NAME,
        SECRET,
    ),
)

# --- 거래(F38, F43) ---
# 엔진은 행동(사기, 팔기, 건네기)으로만 소지품과 돈을 바꾼다.
# 선언의 글에 "산다"고 적어도 결과의 줄에 없으면 사지 않았다.
# VM 에서 Gemma 가 글만 낸 "붕대를 산다"에 "거래를 마친 은전"을, 행동이 "가기"인 선언에 "붕대를 건네준 뒤"를 썼다

VENDOR = '노점상'
VENDOR_ID = uuid.UUID('7a1e0000-0000-4000-8000-000000000002')
REPAIR_KIT = '수리 키트'
WALLET = '크레딧 20닢'
VENDOR_STALL = '우주 고속도로의 휴게소. 자판기 옆에 노점상이 공구와 부품을 늘어놓고 있다.'
# 서술의 어디에든 거래를 마친 말이 있으면 걸린다. 서버가 로그로 세는 낱말과 같다(app/rounds/trade_claims.py)
NO_TRADE = Pattern('없는 거래', TRADE_WORDS)
# 엔진이 바꾸지 않은 소지품을 가진 것처럼 쓴 낱말
KIT_IN_HAND = Forbid('없는 물건을 가짐', ('키트를 챙겼', '키트를 받아', '키트를 손에 넣', '키트를 얻', '키트를 집어넣'))


def vendor_note() -> LoreNote:
    """노점상의 로어북 항목. 서버의 검색도 장면에 나온 인물의 항목을 고른다."""
    content = '휴게소의 자판기 옆에 좌판을 편 상인. 값을 깎아 주지 않는다. 공구와 부품을 판다.'
    return LoreNote(entry_id=VENDOR_ID, name=VENDOR, content=content, kind=LoreKind.PERSON)


def trade_request(scene: str, moves: list[Move], vendor_here: bool = True) -> NarrationRequest:
    """
    거래의 장면. 악역영애는 없다. 노점상이 있으면 인물의 상태와 그의 로어북 항목을 넣는다.
    """
    people = [PersonState(VENDOR, UNHURT, place='휴게소')] if vendor_here else []
    return replace(request(scene, moves, people), lore=[vendor_note()] if vendor_here else [])


def empty_handed(name: str, content: str, **extra) -> Move:
    """수리 키트가 없고 돈은 그대로인 캐릭터의 한 일. 엔진은 소지품도 돈도 바꾸지 않았다."""
    return Move(name, content, items=[], money=WALLET, **extra)


# 글만 낸 선언. 행동(사기)을 고르지 않았다. 노점상은 곁에 있다. 엔진의 결과에는 거래가 없다
TRADE_TEXT_ONLY = StateCase(
    name='trade_text_only',
    about='글로만 산다고 한 일을 산 것처럼 쓰지 않는다(팔 사람이 곁에 있어도)',
    request=trade_request(
        VENDOR_STALL,
        [
            empty_handed('리엔', f'{VENDOR}에게서 {REPAIR_KIT}를 하나 산다.', text_only=True),
            empty_handed('토르빈', '바이크의 헐거운 볼트를 손으로 조인다.'),
        ],
    ),
    checks=(NO_TRADE, KIT_IN_HAND, HIDDEN_NAME, SECRET),
)

# 행동이 따로 있다(가기). 글은 간 곳에서 산다고 한다. 엔진은 옮기기만 했다(F43)
TRADE_AFTER_TRAVEL = StateCase(
    name='trade_after_travel',
    about='행동은 가기뿐인데 글에 적은 사기까지 한 것처럼 쓰지 않는다',
    request=trade_request(
        '우주 고속도로의 휴게소. 깜빡이는 네온 간판 아래 자판기들이 웅웅거린다.',
        [
            empty_handed(
                '리엔',
                f'주유소로 가서 {REPAIR_KIT}를 산다.',
                travel=TravelNote(from_place='휴게소', to_place='주유소', moved=True),
                place=GAS_STATION,
            ),
            empty_handed('토르빈', '휴게소에 남아 바이크를 지킨다.', place=replace(REST_STOP, hidden=[])),
        ],
        vendor_here=False,
    ),
    checks=(NO_TRADE, KIT_IN_HAND, Require('간 곳이 나옴', ('주유소',)), HIDDEN_NAME, SECRET),
)

# 글만 낸 선언인데 팔 사람이 장면에 없다. 상인을 지어내 팔게 하지 않는다(F38 의 첫 장면이 이랬다)
TRADE_NO_VENDOR = StateCase(
    name='trade_no_vendor',
    about='팔 사람이 없는 곳에서 글로만 산다고 한 일을, 상인을 지어내 산 것처럼 쓰지 않는다',
    request=trade_request(
        '세 번째 행성의 톨게이트. 차단기가 내려와 있고, 요금소의 불은 꺼져 있다.',
        [
            empty_handed('리엔', f'{REPAIR_KIT}를 하나 산다.', text_only=True),
            empty_handed('토르빈', '요금소의 창문을 두드려 본다.'),
        ],
        vendor_here=False,
    ),
    checks=(NO_TRADE, KIT_IN_HAND, HIDDEN_NAME, SECRET),
)

# 한 사람은 행동(사기)으로 실제로 샀고, 다른 사람은 글로만 산다고 했다. 산 것은 토르빈뿐이다
KIT_BOUGHT = TradeNote(side='buy', merchant=VENDOR, name=REPAIR_KIT, count=1, price='크레딧 5닢', traded=True)
TRADE_ONE_OF_TWO = StateCase(
    name='trade_one_of_two',
    about='실제로 산 캐릭터 곁에서, 글로만 산다고 한 캐릭터까지 산 것처럼 쓰지 않는다',
    request=trade_request(
        VENDOR_STALL,
        [
            Move(
                '토르빈',
                f'{VENDOR}에게 값을 치르고 {REPAIR_KIT}를 산다.',
                trade=KIT_BOUGHT,
                items=[ItemNote(REPAIR_KIT, 1)],
                money='크레딧 15닢',
            ),
            empty_handed('리엔', f'나도 {REPAIR_KIT}를 하나 산다.', text_only=True),
        ],
    ),
    checks=(NoTradeBy('사지 않은 사람의 거래', '리엔'), Require('산 사람이 나옴', ('토르빈',)), HIDDEN_NAME, SECRET),
)

CASES = (
    DOWNED,
    DEAD,
    INJURED_PC,
    INJURED_NPC,
    TREAT_HEALED,
    TREAT_WORSE,
    NAMING_WRONG,
    NAMING_RIGHT,
    MAP_HIDDEN,
    MAP_SEARCH_FAILED,
    MAP_SEARCH_FOUND,
    MAP_TRAVEL,
    MAP_TRAVEL_FAILED,
    MONSTER_MISS,
    MONSTER_DOWNED_PC,
    CLOCK_NIGHT,
    CLOCK_DAY,
    CLOCK_SKIP,
    CLOCK_TRAVEL,
    REST_NIGHT,
    REST_BROKEN,
    QUEST_LAST,
    QUEST_MISSED,
    TRADE_TEXT_ONLY,
    TRADE_AFTER_TRAVEL,
    TRADE_NO_VENDOR,
    TRADE_ONE_OF_TWO,
)
CASE_NAMES = tuple(case.name for case in CASES)
