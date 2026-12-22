# trpg-server/app/engine/ruleset.py

"""
규칙의 모양. 규칙은 코드가 아니라 데이터다.

어떤 능력치가 있는지, 주사위가 몇 면인지, 난이도가 몇 단계인지, 피해와 회복이 얼마인지,
캐릭터의 숫자를 어떻게 정하는지, 쓰러진 캐릭터가 어떻게 죽는지, 어떤 부상이 언제 생기고 어떻게 치료하는지를
한 묶음(Ruleset)에 담는다. 이 규칙으로 하는 판을 어떤 분위기로 서술하는지(narration, #616)도 함께 담는다.
엔진은 이 묶음을 인자로 받는다. 묶음의 값이 달라져도 엔진의 코드는 그대로다.

규칙은 룰북에 담기고(app/assets/models.py 의 Rulebook.rules), 게시할 때 판에 굳는다.
DB 에는 문서(JSON)로 들어간다. DB 는 문서의 안을 검증하지 못한다.
그래서 쓰는 쪽과 읽는 쪽이 모두 이 파일의 모양을 거친다. 이 파일이 규칙의 계약이다.

바꿀 수 있는 것은 값이다. 계산하는 방식(주사위 + 보정이 난이도 이상이면 성공)은 엔진의 코드에 있다.
"""

import enum
from typing import Annotated, Self

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, StringConstraints, model_validator

from app.engine.item_effects import EffectKind as ItemEffectKind
from app.engine.item_effects import Effects, nature_of
from app.engine.keys import Key, Name
from app.engine.monster_kinds import MonsterKind

# 규칙 하나에 둘 수 있는 능력치, 난이도, 양의 등급의 수. 시트와 화면이 감당할 수 있는 만큼이다
RULESET_MAX_ABILITIES = 12
RULESET_MAX_DIFFICULTIES = 10
RULESET_MAX_MAGNITUDES = 10
# 능력치의 점수와 난이도의 목표값이 가질 수 있는 가장 큰 값
RULESET_MAX_NUMBER = 1000
# 훔치기가 쉬워지는 둔한 타입의 수. 몬스터의 타입(몬스터 항목의 monster_kind)이 다섯이다
RULESET_MAX_DULL_KINDS = 10
# 주사위의 면 수
RULESET_MIN_DIE = 2
RULESET_MAX_DIE = 100
# 피해나 회복 한 번에 굴리는 주사위의 개수
RULESET_MAX_DICE = 10
# 점수제의 값표에 둘 수 있는 줄의 수
RULESET_MAX_POINT_COSTS = 30
# 죽음의 굴림에서 모아야 하는 성공과 실패의 수
RULESET_MAX_DEATH_SAVES = 10
# 규칙 하나에 둘 수 있는 부상의 수, 부상 하나의 효과의 수, 부상 표의 줄의 수
RULESET_MAX_INJURIES = 30
RULESET_MAX_EFFECTS = 5
RULESET_MAX_TABLE_ROWS = 20
# 부상이 서술에 주는 사실의 길이. 라운드마다 AI 의 입력에 들어간다
INJURY_FACT_MAX_LENGTH = 200
# 짧은 부상이 풀릴 때까지의 라운드 수
RULESET_MAX_INJURY_ROUNDS = 1000
# 오래 가는 부상이 낫기까지, 치료가 앞당기는, 덧나서 늦춰지는 게임 안의 시간(분). 한 해까지
RULESET_MAX_HEAL_MINUTES = 365 * 24 * 60
# 쉬는 데 드는 시간(분)의 상한. 라운드 하나에 흐르는 시간의 상한(일주일)과 같다.
# 휴식과 되살아나기는 한 장면(라운드 하나) 안에서 그 시간이 흘러야 한다. 더 길면 닿을 수 없다
RULESET_MAX_REST_MINUTES = 7 * 24 * 60
# 저절로 회복하는 간격(분)의 하한. 너무 짧으면 긴 장면 하나에 주사위를 셀 수 없이 굴린다
RULESET_MIN_NATURAL_MINUTES = 10
# 서술 지침의 길이(#616). 라운드마다 서술의 시스템 지시에 들어간다. 다 채워도 1,200자 안팎이다
NARRATION_TONE_MAX_LENGTH = 300
NARRATION_OUTCOME_MAX_LENGTH = 200
NARRATION_AVOID_MAX_LENGTH = 100
NARRATION_MAX_AVOIDS = 5
# 장비의 칸(#276). 캐릭터 하나가 동시에 착용하는 자리의 수다(손, 몸, 머리 …)
RULESET_MAX_EQUIPMENT_SLOTS = 8
# 칸 하나가 맞을 가중치의 상한(#276). 칸마다의 비율만 뜻이 있다
RULESET_MAX_HIT_WEIGHT = 100
# 규칙 하나에 둘 수 있는 수치(#804)의 수. 마나, 스태미나, 광기 같은 것이다. 시트와 화면과 서술에 하나씩 늘어난다
RULESET_MAX_RESOURCES = 6
# 수치 하나가 가질 수 있는 가장 큰 값과, 쉬기로 한 번에 올리고 내리는 양의 상한
RESOURCE_MAX_VALUE = 999
# 규칙 하나에 둘 수 있는 기술·주문(#805)의 수와, 한 번 쓸 때 내는 비용의 상한
RULESET_MAX_SKILLS = 20
# 성질(#886)의 개수. 제작자가 정하는 목록이다. 정해 둔 성질이 아니라 한 룰북이 둘 수 있는 만큼이다
RULESET_MAX_NATURES = 50
SKILL_MAX_COST = 99
# 레벨(#286). 레벨 1 에서 시작해 이 레벨까지 오른다. 레벨표의 줄은 레벨 2 부터라 하나 적다
RULESET_MAX_LEVEL = 20
# 레벨이 되는 누적 경험치의 상한. 시트가 모을 수 있는 경험치의 상한과 같다(app/tables/growth.py)
PROGRESSION_MAX_XP = 1_000_000
# 레벨 하나가 오를 때 더하는 최대 HP 와 받는 능력치 점수의 상한
LEVEL_MAX_HP_GAIN = 99
LEVEL_MAX_POINTS = 10

Number = Annotated[int, Field(ge=0, le=RULESET_MAX_NUMBER)]


class Part(BaseModel):
    """
    규칙을 이루는 조각의 공통 설정. 만든 뒤에 고치지 못하고, 모르는 칸을 받지 않는다.

    목록은 list 가 아니라 tuple 로 둔다. frozen 은 칸을 바꿔 끼우는 것만 막고, list 에 더하는 것은 못 막는다.
    """

    model_config = ConfigDict(frozen=True, extra='forbid')


class Ability(Part):
    """능력치 하나. 예: 근력."""

    key: Key
    name: Name


class Difficulty(Part):
    """
    난이도 한 단계. 예: 보통(15).

    target 은 눈 + 보정 ≥ 목표(over)의 목표값이다. 눈 ≤ 기량(under)에서는 쓰지 않고, 규칙의 굴림(Roll.shifts)이
    난이도마다 기량에 더하는 값을 정한다(#404).
    """

    key: Key
    name: Name
    # 주사위와 보정을 더한 값이 이 값 이상이면 성공이다
    target: Annotated[int, Field(ge=1, le=RULESET_MAX_NUMBER)]


class RollStyle(enum.StrEnum):
    """판정을 어떻게 가르나(#404). 규칙의 모든 굴림(판정, 죽음의 굴림, 되살아나기)이 같은 쪽을 따른다."""

    # 눈 + 보정이 목표값 이상이면 성공이다(d20 계열)
    OVER = 'over'
    # 눈이 기량(능력치의 점수 + 난이도의 값) 이하이면 성공이다(d100 계열)
    UNDER = 'under'


# 난이도마다 기량에 더하는 값의 범위(under). 빼는 값이 흔하다(어려움 -20)
Shift = Annotated[int, Field(ge=-RULESET_MAX_NUMBER, le=RULESET_MAX_NUMBER)]


class Roll(Part):
    """
    규칙의 굴림(#404). 주사위 몇 개를 굴려 더하는지와, 성공을 어느 쪽으로 가르는지다.

    count 는 굴리는 주사위의 개수다. 면 수는 Ruleset.die 다. 2 와 6 이면 2d6 을 굴려 더한다.
    판정, 죽음의 굴림, 되살아나기, 관통과 세이브, 선공을 가르는 굴림이 모두 이것을 굴린다.
    style 이 under 면 shifts 에 난이도(이름표)마다 기량에 더하는 값을 빠짐없이 적는다. over 에는 적지 않는다.
    """

    count: Annotated[int, Field(ge=1, le=RULESET_MAX_DICE)]
    style: RollStyle
    shifts: Annotated[dict[Key, Shift], Field(max_length=RULESET_MAX_DIFFICULTIES)] = {}

    @model_validator(mode='after')
    def shifts_only_for_under(self) -> Self:
        """기량에 더하는 값은 under 에만 있다."""
        if self.style == RollStyle.OVER and self.shifts:
            raise ValueError('shifts 는 style 이 under 일 때만 적습니다.')
        return self


class Defense(Part):
    """
    맞서는 굴림(#254). 공격을 받는 쪽이 이 능력치로 굴리고, 공격하는 쪽의 합이 그보다 높아야 맞는다(같으면 막는다).

    공격마다 받는 쪽의 능력치를 따로 적을 수 있다(AttackSnapshot.defense). 적지 않은 공격은 이 능력치로 막는다.
    공격의 난이도는 보정이 된다. 기본 난이도를 0 으로, 쉬울수록 공격하는 쪽에 더하고 어려울수록 뺀다.
    """

    ability: Key


class Modifier(Part):
    """
    능력치의 점수를 판정에 더하는 값(보정)으로 바꾸는 방법.

    보정 = (점수 - base) // step. 내림한다.
    base 10, step 2 이면 점수 14 는 +2, 점수 9 는 -1 이다.
    base 0, step 1 이면 점수가 그대로 보정이다.
    """

    base: Number
    step: Annotated[int, Field(ge=1, le=RULESET_MAX_NUMBER)]


class Magnitude(Part):
    """
    피해와 회복의 양을 나타내는 등급 하나. 예: 가벼움(1d4).

    양은 주사위로 정한다. count 개의 sides 면 주사위를 굴려 더한다. count 2, sides 8 이면 2d8 이다.
    피해와 회복이 같은 등급을 쓴다. 가벼운 피해도 가벼운 회복도 1d4 다.
    """

    key: Key
    name: Name
    count: Annotated[int, Field(ge=1, le=RULESET_MAX_DICE)]
    sides: Annotated[int, Field(ge=RULESET_MIN_DIE, le=RULESET_MAX_DIE)]


def effects_fit(ruleset: 'Ruleset', effects: list) -> bool:
    """
    효과들이 가리키는 양의 등급, 부상, 수치, 성질이 모두 이 규칙에 있는가(#805 의 기술. 물건은 게시할 때 본다).

    수치를 내리는 맞추기의 성질(#886 ②)과 피해의 성질(#886 ③)은 비울 수 있다.
    """
    magnitudes = {magnitude.key for magnitude in ruleset.magnitudes}
    injuries = {injury.key for injury in ruleset.injuries}
    resources = {resource.key for resource in ruleset.resources}
    natures = {nature.key for nature in ruleset.natures}
    for effect in effects:
        if effect.kind in (ItemEffectKind.HEAL, ItemEffectKind.DAMAGE) and effect.magnitude not in magnitudes:
            return False
        if effect.kind == ItemEffectKind.CURE and not set(effect.injuries) <= injuries:
            return False
        if effect.kind == ItemEffectKind.INJURE and effect.injury not in injuries:
            return False
        if effect.kind == ItemEffectKind.ADJUST and effect.resource not in resources:
            return False
        if nature_of(effect) is not None and nature_of(effect) not in natures:
            return False
    return True


def find_duplicates(keys: list[str]) -> list[str]:
    """두 번 이상 나온 이름을 처음 나온 순서대로 돌려준다."""
    seen: set[str] = set()
    duplicates: list[str] = []
    for key in keys:
        if key in seen and key not in duplicates:
            duplicates.append(key)
        seen.add(key)
    return duplicates


class PointCost(Part):
    """점수제의 값표 한 줄. 이 점수를 고르는 데 드는 값이다. 예: 점수 14 는 7."""

    score: Number
    cost: Number


class PointBuy(Part):
    """
    점수제. 정해진 총점 안에서 능력치의 점수를 사는 방식이다.

    고를 수 있는 점수는 값표에 있는 것뿐이다. 값표에 없는 점수는 살 수 없다.
    높은 점수일수록 비싸게 매길 수 있다. 값이 점수에 비례하지 않아도 된다.
    """

    # 쓸 수 있는 총점. 다 쓰지 않아도 된다
    budget: Annotated[int, Field(ge=1, le=RULESET_MAX_NUMBER)]
    costs: Annotated[tuple[PointCost, ...], Field(min_length=1, max_length=RULESET_MAX_POINT_COSTS)]

    @model_validator(mode='after')
    def reject_duplicate_scores(self) -> Self:
        """같은 점수가 값표에 두 번 있으면 그 점수의 값이 무엇인지 알 수 없다."""
        scores = [entry.score for entry in self.costs]
        if len(set(scores)) != len(scores):
            raise ValueError('값표에 같은 점수가 두 번 있습니다.')
        return self


class ScoreRoll(Part):
    """
    능력치의 점수 하나를 주사위로 정하는 법. 예: 4d6 을 굴려 높은 셋을 더한다.

    count 개의 sides 면 주사위를 굴려, 높은 것부터 keep 개를 더한 값이 점수 하나다.
    이것을 능력치의 수만큼 되풀이한다. 능력치가 여섯이면 점수 여섯이 나온다.
    """

    count: Annotated[int, Field(ge=1, le=RULESET_MAX_DICE)]
    sides: Annotated[int, Field(ge=RULESET_MIN_DIE, le=RULESET_MAX_DIE)]
    # 더하는 주사위의 수. 굴린 것보다 많이 더할 수 없다
    keep: Annotated[int, Field(ge=1, le=RULESET_MAX_DICE)]

    @model_validator(mode='after')
    def reject_keeping_more_than_rolled(self) -> Self:
        """굴린 주사위보다 많이 더할 수는 없다."""
        if self.keep > self.count:
            raise ValueError('굴린 주사위보다 많이 더할 수 없습니다.')
        return self


class DeathSave(Part):
    """
    죽음의 굴림. 쓰러진 캐릭터가 죽는지를 주사위가 정하는 법이다.

    쓰러진 채로 라운드가 닫힐 때마다 규칙의 주사위(Ruleset.die)를 한 번 굴린다. 능력치의 보정은 더하지 않는다.
    눈이 target 이상이면 성공, 아니면 실패다. 성공과 실패를 따로 센다.
      - 실패가 failures 번 모이면 죽는다.
      - 성공이 successes 번 모이면 고비를 넘긴다. 더 굴리지 않는다. 쓰러진 채로 있고, 회복을 받으면 일어난다.
    회복을 받아 일어나면 센 것은 처음으로 돌아간다.
    """

    target: Annotated[int, Field(ge=1, le=RULESET_MAX_NUMBER)]
    successes: Annotated[int, Field(ge=1, le=RULESET_MAX_DEATH_SAVES)]
    failures: Annotated[int, Field(ge=1, le=RULESET_MAX_DEATH_SAVES)]


RestMinutes = Annotated[int, Field(ge=1, le=RULESET_MAX_REST_MINUTES)]


class ShortRest(Part):
    """짧은 휴식. minutes 분을 쉬면 heal 등급(Magnitude.key)만큼 회복한다."""

    minutes: RestMinutes
    heal: Key


class LongRest(Part):
    """긴 휴식. minutes 분을 쉬면 최대 HP 까지 회복한다."""

    minutes: RestMinutes


class Revive(Part):
    """
    되살아나기. 고비를 넘기고(죽음의 굴림의 성공이 다 모여) 쓰러져 있는 캐릭터가 쉬어서 일어나는 법이다.

    한 장면에 minutes 분이 흐르면 규칙의 주사위(Ruleset.die)를 한 번 굴린다. 능력치의 보정은 더하지 않는다.
    눈이 target 이상이면 HP 1 로 일어난다. 아니면 쓰러진 채로 있고, 다음에 그만큼 흐르면 다시 굴린다.
    죽음의 굴림과 다르다. 그것은 죽어 가는 캐릭터가 죽는지를 정하고, 이것은 고비를 넘긴 캐릭터가 일어나는지를 정한다.
    """

    minutes: RestMinutes
    target: Annotated[int, Field(ge=1, le=RULESET_MAX_NUMBER)]


class NaturalRecovery(Part):
    """
    저절로 회복하기. 게임 안의 시계가 every_minutes 분의 눈금을 하나 지날 때마다 heal 등급만큼 회복한다.

    눈금은 1일째 0시부터 센다. 한 장면에 지난 눈금의 수만큼 굴린다. 짧은 라운드가 이어져도 눈금을 지나면 회복한다.
    """

    every_minutes: Annotated[int, Field(ge=RULESET_MIN_NATURAL_MINUTES, le=RULESET_MAX_REST_MINUTES)]
    heal: Key


class Rest(Part):
    """
    쉬기. 짧은 휴식과 긴 휴식, 되살아나기, 저절로 회복하기다.

    쉬는 것은 캐릭터가 선언하는 행동이다(app/rounds/rests.py). 쉬는 라운드는 적어도 그 휴식의 시간만큼 이어진다.
    revive 가 None 이면 쓰러진 캐릭터는 쉬어서 일어나지 못한다(치료나 회복으로만 일어난다).
    natural 이 None 이면 쉬지 않고는 회복하지 않는다.
    """

    short: ShortRest
    long: LongRest
    revive: Revive | None
    natural: NaturalRecovery | None

    @model_validator(mode='after')
    def require_short_shorter_than_long(self) -> Self:
        """짧은 휴식은 긴 휴식보다 짧아야 한다. 같거나 길면 둘을 가를 까닭이 없다."""
        if self.short.minutes >= self.long.minutes:
            raise ValueError('짧은 휴식의 시간이 긴 휴식보다 짧지 않습니다.')
        return self


class DullKind(Part):
    """훔치기가 쉬워지는 둔한 타입 하나. 대상의 타입(몬스터 항목의 타입)이 kind 이면 목표값이 amount 만큼 내려간다."""

    kind: Key
    amount: Number


class ItemCheck(Part):
    """
    물건을 인물이나 몬스터에게 쓸 때 맞히는 판정(#800). 어느 능력으로, 어느 난이도에 도전하는가.

    물건을 자기와 동료에게 쓸 때는 굴리지 않는다. 인물(NPC)과 몬스터에게는 이로운 것이어도 늘 굴린다
    (잘못 먹이거나 엉뚱한 곳에 바를 수 있다). 맞히면 효과가 든다. 빗나가도 물건은 하나 없어진다.
    """

    ability: Key
    difficulty: Key


class Steal(Part):
    """
    훔치기(app/rounds/steals.py). 어느 능력으로 판정하고, 무엇이 목표값을 올리고 내리는가.

    목표값은 difficulty 의 목표값에서 시작한다. 더하는 것과 빼는 것은 걸리는 만큼 모두 더한다. 1 보다 낮아지지 않는다.
      - 대상의 눈치(awareness): 대상의 그 능력치의 보정만큼 더한다(둔하면 음수라 내려간다). None 이면 보지 않는다.
      - 장비(equipped): 걸치거나 쥔 것을 훔치면 더한다.
      - 등급(rarity_step): 물건의 등급이 노말에서 한 단계 오를 때마다 더한다.
      - 둔한 타입(dull_kinds): 대상의 타입이 그것이면 뺀다. 둔함 표시(dull): 판에 둔하다고 적은 대상이면 뺀다.
      - 싸움 전(unwary): 대상이 아직 아무와도 싸우지 않았으면(쓰러져 있어도) 뺀다.
      - 정신이 팔림(distracted): 이번 라운드에 도둑의 차례 전에 대상이 다른 사람과 싸웠으면 뺀다.
    """

    ability: Key
    difficulty: Key
    awareness: Key | None
    equipped: Number
    rarity_step: Number
    dull_kinds: Annotated[tuple[DullKind, ...], Field(max_length=RULESET_MAX_DULL_KINDS)]
    dull: Number
    unwary: Number
    distracted: Number

    @model_validator(mode='after')
    def reject_duplicate_kinds(self) -> Self:
        """같은 타입이 두 번 있으면 얼마를 뺄지 정할 수 없다."""
        duplicates = find_duplicates([dull.kind for dull in self.dull_kinds])
        if duplicates:
            raise ValueError(f'훔치기의 둔한 타입이 두 번 있습니다: {", ".join(duplicates)}')
        return self


class RobbedWake(Part):
    """
    쓰러져 있는 동안 물건을 빼앗긴 NPC 가 깨어날 때의 반응(#494). 백면체를 한 번 굴려 정한다.

    hostile(%) 이하면 적대, 그다음 wary(%) 만큼이면 경계, 나머지는 눈치채지 못한다. 둘의 합은 100 을 넘지 않는다.
    """

    hostile: Annotated[int, Field(ge=0, le=100)]
    wary: Annotated[int, Field(ge=0, le=100)]

    @model_validator(mode='after')
    def reject_over_hundred(self) -> Self:
        """적대와 경계의 확률을 더해 100 을 넘으면 굴림이 맞지 않는다."""
        if self.hostile + self.wary > 100:
            raise ValueError('깨어날 때의 적대와 경계의 확률을 더하면 100 을 넘습니다.')
        return self


class EffectKind(enum.StrEnum):
    """
    부상이 엔진에 주는 효과의 종류. 엔진이 실제로 집행하는 것은 이것뿐이다.

    "그 손을 못 쓴다" 같은 것은 엔진이 알 수 없다. 행동에는 능력만 있고 몸의 부위는 없다.
    그런 것은 부상의 사실(Injury.fact)로 서술자에게 준다.
    """

    # 정한 능력의 판정에 보정 -amount
    PENALTY = 'penalty'
    # 정한 능력의 판정에서 주사위를 두 번 굴려 낮은 눈을 쓴다
    DISADVANTAGE = 'disadvantage'
    # 행동을 붙일 수 없다. 글만 낼 수 있다(쓰러진 것과 같다)
    NO_ACTIONS = 'no_actions'


class Effect(Part):
    """
    부상의 효과 하나.

    abilities 는 영향을 받는 능력이다. 비우면 모든 능력이다. 행동 불가에는 능력이 없다.
    amount 는 보정을 깎는 크기다. 보정 깎기에만 있다.
    """

    kind: EffectKind
    abilities: Annotated[tuple[Key, ...], Field(max_length=RULESET_MAX_ABILITIES)] = ()
    amount: Annotated[int, Field(ge=0, le=RULESET_MAX_NUMBER)] = 0

    @model_validator(mode='after')
    def require_amount_for_penalty(self) -> Self:
        """보정 깎기에는 크기가 있어야 하고, 다른 효과에는 크기가 없다."""
        if (self.kind == EffectKind.PENALTY) != (self.amount > 0):
            raise ValueError('amount 는 penalty 에만, 1 이상으로 적습니다.')
        return self

    @model_validator(mode='after')
    def reject_abilities_for_no_actions(self) -> Self:
        """행동 불가는 능력을 가리지 않는다."""
        if self.kind == EffectKind.NO_ACTIONS and self.abilities:
            raise ValueError('no_actions 에는 abilities 를 적지 않습니다.')
        return self


class Healing(enum.StrEnum):
    """부상이 낫는 방식."""

    # 짧은 것. 정한 라운드가 지나면 저절로 풀린다(기절, 중독). "한 장면 동안"이라 라운드로 센다
    ROUNDS = 'rounds'
    # 오래 가는 것. 정한 게임 안의 시간(분)이 지나면 낫는다. 치료에 성공하면 그 시간이 줄어든다.
    # 나을 때 후유증 표를 굴린다(골절). "며칠"이라 시간으로 센다(app/calendar/)
    HEALS = 'heals'
    # 결손. 낫지 않는다(손을 잃음)
    PERMANENT = 'permanent'


class Nature(Part):
    """
    성질 하나(#799, #886). 독, 기절, 화염 같은 것이다. 룰북이 정한다. 개수도 이름도 제작자의 것이다.

    부상(injuries[].natures)이 성질을 가지고, 몬스터는 성질에 면역이다(타입마다의 monster_immunities, 시트의 immune).
    category 는 묶음의 이름(원소, 상태이상, 몸)이다. 화면에서 묶어 보여 주고 서술에 준다. 엔진은 보지 않는다.
    """

    key: Key
    name: Name
    category: Name | None = None


def reject_repeated_keys(keys: tuple[str, ...]) -> tuple[str, ...]:
    """같은 이름표를 두 번 적지 않는다."""
    if len(set(keys)) != len(keys):
        raise ValueError('같은 성질을 두 번 적었습니다.')
    return keys


# 성질들의 이름표(#886). 규칙의 natures 에 있어야 한다(규칙이 본다)
NatureKeys = Annotated[tuple[Key, ...], Field(max_length=RULESET_MAX_NATURES), AfterValidator(reject_repeated_keys)]


class KindImmunity(Part):
    """
    몬스터의 타입 하나가 걸리지 않는 성질들(#886). 언데드는 독에, 구조물은 독과 정신에 걸리지 않는다.

    예전에는 엔진에 박혀 있었다. 이제 룰북이 정한다. 몬스터의 시트가 더하거나(immune) 뺀다(vulnerable).
    """

    kind: MonsterKind
    natures: NatureKeys


class ResistLevel(enum.StrEnum):
    """저항의 단계(#886 ②). 그 성질의 해로운 것을 얼마나 받는가."""

    # 저항. 그 성질의 부상과 수치를 내리는 맞추기를 받지 않는다. 피해는 반을 받는다(내림, #886 ③)
    RESIST = 'resist'
    # 면역. 그 성질의 부상과 수치를 내리는 맞추기를 받지 않는다. 피해도 받지 않는다(0, #886 ③)
    IMMUNE = 'immune'
    # 약점. 부상과 맞추기에는 아무것도 하지 않는다. 피해를 두 배로 받는다(#886 ③)
    VULNERABLE = 'vulnerable'


# 그 성질의 부상과 수치를 내리는 맞추기를 막는 단계
BLOCKING_LEVELS = frozenset({ResistLevel.RESIST, ResistLevel.IMMUNE})


class Resistance(Part):
    """
    저항 한 줄(#886 ②). 성질(nature, 규칙의 natures 의 이름표)과 그 단계(level)다.

    캐릭터와 NPC 의 시트, 착용한 장비의 아이템 규칙, 부상(상태)의 정의에 단다. 입고 있는 동안 저항이 생긴다.
    """

    nature: Key
    level: ResistLevel


def reject_repeated_resistances(resistances: tuple[Resistance, ...]) -> tuple[Resistance, ...]:
    """한 성질의 저항은 한 줄만 적는다. 두 줄이면 어느 단계인지 정할 수 없다."""
    if len({one.nature for one in resistances}) != len(resistances):
        raise ValueError('같은 성질의 저항을 두 번 적었습니다.')
    return resistances


# 저항들(#886 ②). 성질마다 한 줄이다. 성질이 규칙에 있는지는 규칙(부상)이나 게시(시트, 물건)가 본다
Resistances = Annotated[
    tuple[Resistance, ...], Field(max_length=RULESET_MAX_NATURES), AfterValidator(reject_repeated_resistances)
]


def damage_level(resistances, nature: str, immune: frozenset[str] = frozenset()) -> ResistLevel | None:
    """
    그 성질의 피해를 받는 단계(#886 ③). 여러 곳에서 온 저항들(resistances)과, 몬스터의 면역(immune)을 함께 본다.

    하나라도 면역이면(면역의 성질에 들었으면) 면역이다. 아니면 저항과 약점이 함께 있으면 서로 지워 그대로(None),
    하나만 있으면 그것이다. 같은 단계는 여러 곳에서 와도 한 번이다.
    """
    levels = {one.level for one in resistances if one.nature == nature}
    if nature in immune or ResistLevel.IMMUNE in levels:
        return ResistLevel.IMMUNE
    resist, weak = ResistLevel.RESIST in levels, ResistLevel.VULNERABLE in levels
    if resist == weak:
        return None
    return ResistLevel.RESIST if resist else ResistLevel.VULNERABLE


def blocked_natures(resistances) -> frozenset[str]:
    """저항들 가운데 막는 단계(저항, 면역)인 성질들. 여러 곳에서 온 저항을 함께 받는다. 하나라도 막으면 막는다."""
    return frozenset(one.nature for one in resistances if one.level in BLOCKING_LEVELS)


def require_every_face(rows: tuple, sides: int, label: str) -> None:
    """
    표의 줄(low, high)이 1 부터 sides 까지를 빈틈도 겹침도 없이 차례로 덮는지 본다. 아니면 ValueError.

    부상 표와 치료 실패 표가 함께 쓴다. 어느 눈이 나와도 줄이 하나로 정해져야 한다.
    """
    expected = 1
    for row in rows:
        if row.low != expected or row.high < row.low:
            raise ValueError(f'{label}의 줄이 {expected} 부터 이어지지 않습니다.')
        expected = row.high + 1
    if expected != sides + 1:
        raise ValueError(f'{label}가 1 부터 {sides} 까지를 덮지 않습니다.')


class TableRow(Part):
    """부상 표의 한 줄. 눈이 low 이상 high 이하면 이 줄이다. injury 가 None 이면 부상이 없다."""

    low: Annotated[int, Field(ge=1, le=RULESET_MAX_DIE)]
    high: Annotated[int, Field(ge=1, le=RULESET_MAX_DIE)]
    injury: Key | None


class InjuryTable(Part):
    """
    부상 표. sides 면 주사위를 한 번 굴려, 그 눈이 든 줄의 부상이 생긴다.

    모든 눈이 정확히 한 줄에 든다. 줄은 낮은 눈부터 빈틈없이 이어진다. "부상 없음" 줄을 넉넉히 두면 자주 다치지 않는다.
    """

    sides: Annotated[int, Field(ge=RULESET_MIN_DIE, le=RULESET_MAX_DIE)]
    rows: Annotated[tuple[TableRow, ...], Field(min_length=1, max_length=RULESET_MAX_TABLE_ROWS)]

    @model_validator(mode='after')
    def require_every_face_once(self) -> Self:
        """줄이 1 부터 sides 까지를 빈틈도 겹침도 없이 차례로 덮어야 한다. 어느 눈이 나와도 줄이 하나로 정해진다."""
        require_every_face(self.rows, self.sides, '부상 표')
        return self

    def injury_keys(self) -> set[str]:
        """표에 나오는 부상들."""
        return {row.injury for row in self.rows if row.injury is not None}


class InjuryDamage(Part):
    """
    짧은 부상(상태 이상)이 라운드마다 입히는 피해(#254). 독, 출혈, 화상 같은 것이다.

    magnitude 는 피해의 양의 등급(규칙의 Magnitude.key)이다. 다른 피해처럼 그 등급의 주사위를 굴려 정한다.
    nature 는 피해의 성질(규칙의 Nature.key)이다. 입은 쪽의 저항과 면역을 따른다(#886 ③). 비우면 성질이 없는 피해다.
    """

    magnitude: Key
    nature: Key | None = None


class InjuryEscape(Part):
    """
    짧은 부상(상태 이상)에서 판정으로 벗어나기(#254). 라운드가 닫힐 때마다 입은 쪽이 굴리고, 성공하면 바로 풀린다.

    ability 는 굴리는 능력치(규칙의 Ability.key), difficulty 는 난이도의 단계(규칙의 Difficulty.key)다.
    난이도를 비우면 규칙의 기본 난이도다. 입은 부상의 영향(보정 깎기, 불리함)을 받는다.
    """

    ability: Key
    difficulty: Key | None = None


class Injury(Part):
    """
    부상 하나. 예: 팔 골절.

    효과(effects)는 엔진이 판정에 적용하고, 사실(fact)은 서술자가 지킨다. 둘을 함께 적는다.
    rounds 는 짧은 것이 풀리기까지의 라운드 수다. 짧은 것에만 있다.
    heal_minutes 는 오래 가는 것이 저절로 낫기까지의 게임 안의 시간(분)이다. 오래 가는 것에만 있다.
    짧은 것은 "한 장면 동안"이라 라운드로, 오래 가는 것은 "며칠"이라 시간으로 센다(판 형식 25). 결손은 둘 다 없다.
    aftermath 는 오래 가는 것이 나을 때 굴리는 후유증 표다. 없으면 깨끗이 낫는다.
    aimable 은 노려 쳐서 일부러 입힐 수 있는 부상인가다.
    treat_difficulty 와 treat_minutes 는 치료다. 치료에 성공하면 나을 시각이 treat_minutes 만큼 앞당겨진다(#114 다).
    natures 는 부상의 성질이다(#799). 규칙의 성질(natures, #886)의 이름표다. 그 성질에 면역이면 이 부상을 입지 않는다.
    resistances 는 이 부상을 입고 있는 동안 생기는 저항이다(#886 ②).
    damage 는 짧은 것이 라운드마다 입히는 피해다(#254, app/rounds/injury_ticks.py). 짧은 것에만 있다.
    escape 는 짧은 것에서 판정으로 벗어나는 법이다(#254, app/rounds/injury_escapes.py). 짧은 것에만 있다.
    """

    key: Key
    name: Name
    fact: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=INJURY_FACT_MAX_LENGTH)]
    effects: Annotated[tuple[Effect, ...], Field(max_length=RULESET_MAX_EFFECTS)] = ()
    healing: Healing
    rounds: Annotated[int, Field(ge=1, le=RULESET_MAX_INJURY_ROUNDS)] | None = None
    heal_minutes: Annotated[int, Field(ge=1, le=RULESET_MAX_HEAL_MINUTES)] | None = None
    aftermath: InjuryTable | None = None
    aimable: bool = False
    # 치료의 난이도. 규칙의 Difficulty.key 다. 비우면 치료할 수 없는 부상이다(시간이 지나야 낫는다)
    treat_difficulty: Key | None = None
    # 치료에 한 번 성공할 때마다 나을 시각을 앞당기는 게임 안의 시간(분)
    treat_minutes: Annotated[int, Field(ge=1, le=RULESET_MAX_HEAL_MINUTES)] | None = None
    # 부상의 성질(#799). 비우면 어느 면역에도 걸리지 않는다(누구나 입는다)
    natures: NatureKeys = ()
    # 이 부상(상태)을 입고 있는 동안 생기는 저항(#886 ②). 예: 돌 피부(몸에 저항), 화염 약점
    resistances: Resistances = ()
    # 라운드마다 입히는 피해(#254). 짧은 것에만 적는다. 비우면 피해가 없다
    damage: InjuryDamage | None = None
    # 라운드마다 판정으로 벗어나기(#254). 짧은 것에만 적는다. 비우면 정한 라운드가 지나야 풀린다
    escape: InjuryEscape | None = None

    @model_validator(mode='after')
    def require_treatment_pair_on_healing(self) -> Self:
        """
        치료의 난이도와 앞당기는 시간은 함께 적는다. 오래 가는 부상(heals)에만 있다.

        짧은 것은 금방 풀리고, 결손은 치료해도 낫지 않는다.
        """
        if (self.treat_difficulty is None) != (self.treat_minutes is None):
            raise ValueError('treat_difficulty 와 treat_minutes 는 함께 적습니다.')
        if self.treat_difficulty is not None and self.healing != Healing.HEALS:
            raise ValueError('treat_difficulty 는 오래 가는 부상(heals)에만 적습니다.')
        return self

    @model_validator(mode='after')
    def require_rounds_only_when_short(self) -> Self:
        """짧은 것에는 라운드 수가 있어야 하고, 다른 것에는 없다."""
        if (self.healing == Healing.ROUNDS) != (self.rounds is not None):
            raise ValueError('rounds 는 짧은 부상(rounds)에만 적습니다.')
        return self

    @model_validator(mode='after')
    def require_minutes_only_when_healing(self) -> Self:
        """오래 가는 것에는 낫기까지의 시간이 있어야 하고, 다른 것에는 없다."""
        if (self.healing == Healing.HEALS) != (self.heal_minutes is not None):
            raise ValueError('heal_minutes 는 오래 가는 부상(heals)에만 적습니다.')
        return self

    @model_validator(mode='after')
    def allow_damage_only_when_short(self) -> Self:
        """라운드마다의 피해는 짧은 것에만 있다. 라운드로 세는 것만 라운드마다 깎을 수 있다."""
        if self.damage is not None and self.healing != Healing.ROUNDS:
            raise ValueError('damage 는 짧은 부상(rounds)에만 적습니다.')
        return self

    @model_validator(mode='after')
    def allow_escape_only_when_short(self) -> Self:
        """판정으로 벗어나기는 짧은 것에만 있다. 오래 가는 것은 치료로, 결손은 낫지 않는다."""
        if self.escape is not None and self.healing != Healing.ROUNDS:
            raise ValueError('escape 는 짧은 부상(rounds)에만 적습니다.')
        return self

    @model_validator(mode='after')
    def allow_aftermath_only_when_healing(self) -> Self:
        """후유증 표는 오래 가는 부상에만 있다. 짧은 것은 흔적 없이 풀리고, 결손은 낫지 않는다."""
        if self.aftermath is not None and self.healing != Healing.HEALS:
            raise ValueError('aftermath 는 오래 가는 부상(heals)에만 적습니다.')
        return self


class InjuryTriggers(Part):
    """
    부상 표를 언제 굴리는가. 룰북이 골라 켜고 끈다.

    big_hit_percent: 한 번의 피해(주사위가 정한 양)가 최대 HP 의 이 비율(%) 이상이면 굴린다. None 이면 끈다.
    downed: HP 가 0 이 되어 쓰러질 때 굴린다.
    called_shot: 노려 치기를 허용한다(#114 나).
    한 번의 피해에 여럿이 맞아도 한 번만 굴린다. 죽은 대상에게는 굴리지 않는다.
    """

    big_hit_percent: Annotated[int, Field(ge=1, le=100)] | None
    downed: bool
    called_shot: bool


class CalledShotMode(enum.StrEnum):
    """노려 치기가 판정을 어렵게 하는 방식."""

    # 난이도의 목표값에 amount 를 더한다. 보정이 큰 캐릭터가 유리하다
    TARGET_PLUS = 'target_plus'
    # 주사위를 두 번 굴려 낮은 눈을 쓴다. 능력치와 상관없이 일정하게 어렵다
    DISADVANTAGE = 'disadvantage'


class CalledShot(Part):
    """노려 치기의 어려움. 목표값을 올리는 크기(amount)는 그 방식에만 있다."""

    mode: CalledShotMode
    amount: Annotated[int, Field(ge=0, le=RULESET_MAX_NUMBER)] = 0

    @model_validator(mode='after')
    def require_amount_for_target_plus(self) -> Self:
        """목표값을 올리는 방식에는 크기가 있어야 하고, 불리함에는 없다."""
        if (self.mode == CalledShotMode.TARGET_PLUS) != (self.amount > 0):
            raise ValueError('amount 는 target_plus 에만, 1 이상으로 적습니다.')
        return self


class Mishap(enum.StrEnum):
    """치료에 실패했을 때 일어나는 일의 종류. 치료 실패 표의 한 줄이 이 중 하나다."""

    # 아무 일도 없다
    NOTHING = 'nothing'
    # 좀 아프다. 치료받는 쪽이 magnitude 만큼 피해를 입는다
    PAIN = 'pain'
    # 덧난다. 나을 시각이 delay_minutes 만큼 늦춰진다. magnitude 가 있으면 그만큼 피해도 입는다
    WORSEN = 'worsen'
    # 치료받는 쪽이 그 자리에서 죽는다
    FATAL = 'fatal'


class MishapRow(Part):
    """치료 실패 표의 한 줄. 눈이 low 이상 high 이하면 이 줄이다."""

    low: Annotated[int, Field(ge=1, le=RULESET_MAX_DIE)]
    high: Annotated[int, Field(ge=1, le=RULESET_MAX_DIE)]
    kind: Mishap
    # 덧날 때 늦춰지는 게임 안의 시간(분). 덧남에만 있다
    delay_minutes: Annotated[int, Field(ge=1, le=RULESET_MAX_HEAL_MINUTES)] | None = None
    # 피해의 등급. 규칙의 Magnitude.key 다. 좀 아픔에는 있어야 하고, 덧남에는 있어도 된다
    magnitude: Key | None = None

    @model_validator(mode='after')
    def require_fields_for_kind(self) -> Self:
        """종류마다 필요한 칸만 적는다."""
        if (self.kind == Mishap.WORSEN) != (self.delay_minutes is not None):
            raise ValueError('delay_minutes 는 worsen 에만 적습니다.')
        if self.kind == Mishap.PAIN and self.magnitude is None:
            raise ValueError('pain 에는 magnitude 를 적습니다.')
        if self.kind in (Mishap.NOTHING, Mishap.FATAL) and self.magnitude is not None:
            raise ValueError('nothing 과 fatal 에는 magnitude 를 적지 않습니다.')
        return self


class MishapTable(Part):
    """치료 실패 표. 치료 판정에 실패하면 sides 면 주사위를 한 번 굴려, 그 눈이 든 줄의 일이 일어난다."""

    sides: Annotated[int, Field(ge=RULESET_MIN_DIE, le=RULESET_MAX_DIE)]
    rows: Annotated[tuple[MishapRow, ...], Field(min_length=1, max_length=RULESET_MAX_TABLE_ROWS)]

    @model_validator(mode='after')
    def require_every_face_once(self) -> Self:
        """줄이 1 부터 sides 까지를 빈틈도 겹침도 없이 차례로 덮어야 한다."""
        require_every_face(self.rows, self.sides, '치료 실패 표')
        return self


class Treatment(Part):
    """
    치료의 규칙. 어느 능력으로 판정하고, 실패하면 무엇이 일어나는지.

    난이도와 앞당기는 시간은 부상마다 다르다(Injury.treat_difficulty, treat_minutes).
    """

    # 치료 판정에 쓰는 능력. 규칙의 Ability.key 다
    ability: Key
    # 실패하면 굴리는 표
    mishaps: MishapTable


class Outcome(enum.StrEnum):
    """
    판정 결과의 단계. 엔진의 판정(app/engine/check.py)이 내는 것이다.

    지금의 판정은 성공과 실패 둘이다. 부분 성공 같은 단계는 엔진이 그 단계를 정하게 될 때 더한다.
    """

    SUCCESS = 'success'
    FAILURE = 'failure'


class OutcomeGuide(Part):
    """판정 결과 한 단계를 어떻게 그리는가. 예: 실패하면 상황이 나빠지는 것을 감각으로 보여 준다."""

    outcome: Outcome
    guide: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NARRATION_OUTCOME_MAX_LENGTH)
    ]


AvoidLine = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NARRATION_AVOID_MAX_LENGTH)
]


class NarrationGuide(Part):
    """
    서술 지침(#616). 이 규칙으로 하는 판을 어떤 분위기로, 판정 결과를 어떻게 그리는가, 무엇을 하지 않는가.

    엔진은 보지 않는다. 서술자의 시스템 지시에 들어갈 뿐이다(app/rounds/prompt.py).
    판정을 바꾸지 못한다. 성공과 실패는 엔진이 이미 정했고, 지침은 그것을 그리는 법만 말한다.
    결과 단계마다 지침은 하나다. 적지 않은 단계는 공통의 지시대로 그린다.
    """

    tone: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=NARRATION_TONE_MAX_LENGTH)]
    outcomes: Annotated[tuple[OutcomeGuide, ...], Field(max_length=len(Outcome))]
    avoid: Annotated[tuple[AvoidLine, ...], Field(max_length=NARRATION_MAX_AVOIDS)]

    @model_validator(mode='after')
    def reject_duplicate_outcomes(self) -> Self:
        """한 단계의 지침이 둘이면 어느 것을 따를지 알 수 없다."""
        duplicates = find_duplicates([guide.outcome.value for guide in self.outcomes])
        if duplicates:
            raise ValueError(f'같은 결과 단계의 지침이 두 번 있습니다: {", ".join(duplicates)}')
        return self


class EquipmentSlot(Part):
    """
    장비의 칸 하나(#276). 캐릭터가 물건을 착용하는 자리다. 예: 주손, 보조손, 몸.

    칸마다 하나의 물건이 들어간다. 어느 물건이 어느 칸에 들어가는지는 시나리오의 아이템 규칙이 정한다.
    """

    key: Key
    name: Name
    # 공격이 이 칸(부위)에 맞을 가중치. 서버가 칸마다의 가중치대로 부위를 굴린다(app/engine/armor.py).
    # 0 이면 맞지 않는 칸이다(반지 같은 것). 노려서 칠 수도 없다
    hit_weight: Annotated[int, Field(ge=0, le=RULESET_MAX_HIT_WEIGHT)] = 1


class ArmorMode(enum.StrEnum):
    """방어구가 공격을 막는 방식(#276). 룰북이 고른다."""

    # 맞히기 어렵게 한다. 맞은 부위의 방어만큼 맞히는 목표값이 오른다(D&D 의 AC)
    AC = 'ac'
    # 피해를 깎는다. 맞은 부위의 방어만큼 굴린 피해에서 뺀다. 0 아래로는 가지 않는다(WFRP 의 방어 점수)
    REDUCE = 'reduce'
    # 세이브. 맞은 뒤 맞는 쪽이 판정의 주사위를 굴린다. 눈 + 방어가 세이브의 목표값 이상이면 막는다(워해머 40K)
    SAVE = 'save'


# 관통의 기준값의 기본. 관통 굴림의 눈 + 관통력이 맞은 부위의 방어 + 이 값 이상이면 관통한다
DEFAULT_PIERCE_BASE = 10


class Armor(Part):
    """
    방어구의 규칙(#276). 어떤 방식으로 막는지다. 방어의 크기는 판의 아이템 규칙과 몬스터 시트가 정한다.

    save_target 은 세이브의 목표값이다. save 방식에만 적는다.
    pierce_base 는 관통의 기준값이다. 관통력(ap)이 있는 무기로 칠 때 쓴다. 방식을 가리지 않는다.
    """

    mode: ArmorMode
    save_target: Annotated[int, Field(ge=1, le=RULESET_MAX_NUMBER)] | None = None
    pierce_base: Annotated[int, Field(ge=0, le=RULESET_MAX_NUMBER)] = DEFAULT_PIERCE_BASE

    @model_validator(mode='after')
    def save_target_only_for_save(self) -> Self:
        """세이브의 목표값은 세이브 방식에 있어야 하고, 다른 방식에는 없다."""
        if (self.mode == ArmorMode.SAVE) != (self.save_target is not None):
            raise ValueError('save_target 은 mode 가 save 일 때만, 반드시 적습니다.')
        return self


class ResourceHolder(enum.StrEnum):
    """수치를 누가 가지나(#804). 수치마다 하나 이상이다."""

    # 앉은 사람의 캐릭터(시트)
    CHARACTERS = 'characters'
    # 테이블의 NPC(인물)
    NPCS = 'npcs'
    # 테이블의 몬스터
    MONSTERS = 'monsters'


class ResourceVisibility(enum.StrEnum):
    """수치를 누가 보나(#804). 방장도 이 규칙대로만 본다. 숨긴 수치도 서술자에게는 말(네 단계)로 간다."""

    # 앉은 사람 모두. 시트, 라운드의 결과, 이벤트에 숫자가 실린다
    EVERYONE = 'everyone'
    # 가진 사람만. 자기 시트에서만 숫자를 본다. 결과와 이벤트에는 숫자가 없다
    OWNER = 'owner'
    # 엔진만. 아무도 숫자를 보지 않는다. 바뀐 것도 이벤트에 적지 않는다
    ENGINE = 'engine'


class ResourceStart(enum.StrEnum):
    """수치의 시작 값(#804). 시트를 받을 때 이 값으로 둔다."""

    # 가득(최대)에서 시작한다. 마나, 스태미나
    MAX = 'max'
    # 비운 채(최소)로 시작한다. 광기, 피로
    MIN = 'min'


class ResourceShiftKind(enum.StrEnum):
    """쉬기가 수치에 하는 일(#804)."""

    # amount 만큼 올린다
    RAISE = 'raise'
    # amount 만큼 내린다
    LOWER = 'lower'
    # 최대로 채운다
    FILL = 'fill'
    # 최소로 비운다
    EMPTY = 'empty'


class ResourceShift(Part):
    """쉬기 하나나 라운드 하나가 수치에 하는 일. 올리기와 내리기에만 양(amount)이 있다. 범위 밖으로는 가지 않는다."""

    kind: ResourceShiftKind
    amount: Annotated[int, Field(ge=1, le=RESOURCE_MAX_VALUE)] | None = None

    @model_validator(mode='after')
    def require_amount_for_steps(self) -> Self:
        """올리기와 내리기에는 양이 있어야 하고, 채우기와 비우기에는 없다."""
        stepping = self.kind in (ResourceShiftKind.RAISE, ResourceShiftKind.LOWER)
        if stepping != (self.amount is not None):
            raise ValueError('amount 는 kind 가 raise 나 lower 일 때만, 반드시 적습니다.')
        return self


class ResourceRest(Part):
    """수치가 쉬기에 따라 바뀌는 것. 비우면 그 휴식은 이 수치를 바꾸지 않는다."""

    short: ResourceShift | None = None
    long: ResourceShift | None = None


class ResourceMax(Part):
    """
    수치의 최대. base 에 능력치(ability)의 보정을 더하고, cap 이 있으면 그것을 넘지 않는다.

    능력치를 비우면 base 그대로다(고정값). 플레이어가 능력치를 정한 캐릭터의 최대 HP 와 같은 식이다.
    보정이 음수라 최소보다 작아지면 최소다.
    """

    base: Annotated[int, Field(ge=0, le=RESOURCE_MAX_VALUE)]
    ability: Key | None = None
    cap: Annotated[int, Field(ge=1, le=RESOURCE_MAX_VALUE)] | None = None


class Resource(Part):
    """
    HP 말고 캐릭터가 가지는 수치 하나(#804). 마나, 스태미나, 광기, 피로 같은 것이다.

    key 는 효과(adjust)와 시트가 가리키는 이름표, name 은 보이는 이름이다.
    min 이 바닥이고, 최대는 max 가 정한다(능력치에서 올 수 있다). start 가 시트를 받을 때의 값이다.
    rest 는 짧은 휴식과 긴 휴식이 이 수치에 하는 일이다. 값은 엔진만 바꾼다(쉬기, 물건의 adjust).
    each_round 는 라운드가 닫힐 때마다 저절로 하는 일이다(#804, 광기 +1, 마나 +1). 없으면 저절로 바뀌지 않는다.
    at_min 과 at_max 는 문턱이다(#804). 값이 최소(최대)에 닿아 있는 동안 그 부상(규칙의 injuries 의 key)을 입는다.
    문턱을 벗어나면 바로 풀린다. 부상은 수치의 그림자다(app/rounds/resource_rounds.py).
    visibility 는 누가 숫자를 보나다(#804). 비우면 모두다.
    holders 는 누가 이 수치를 가지나다(#804, 캐릭터·NPC·몬스터). 비우면 캐릭터만이다. 최대는 각자의 능력치로 정한다.
    """

    key: Key
    name: Name
    min: Annotated[int, Field(ge=0, le=RESOURCE_MAX_VALUE)] = 0
    max: ResourceMax
    start: ResourceStart = ResourceStart.MAX
    rest: ResourceRest = ResourceRest()
    each_round: ResourceShift | None = None
    at_min: Key | None = None
    at_max: Key | None = None
    visibility: ResourceVisibility = ResourceVisibility.EVERYONE
    holders: Annotated[tuple[ResourceHolder, ...], Field(min_length=1, max_length=len(ResourceHolder))] = (
        ResourceHolder.CHARACTERS,
    )

    @model_validator(mode='after')
    def reject_repeated_holders(self) -> Self:
        """같은 쪽을 두 번 적지 않는다."""
        if len(set(self.holders)) != len(self.holders):
            raise ValueError('같은 가진 쪽(holders)을 두 번 적었습니다.')
        return self

    @model_validator(mode='after')
    def require_room_above_min(self) -> Self:
        """최대의 상한(cap)이나 고정값은 최소보다 커야 한다. 아니면 늘 같은 값이라 수치가 아니다."""
        ceiling = self.max.cap if self.max.cap is not None else (self.max.base if self.max.ability is None else None)
        if ceiling is not None and ceiling <= self.min:
            raise ValueError('수치의 최대가 최소보다 커야 합니다.')
        return self


class SkillTarget(enum.StrEnum):
    """기술을 누구에게 쓰나(#805)."""

    # 쓰는 사람 자신에게만
    SELF = 'self'
    # 자신이나 같은 테이블의 동료에게. 비우면 자신이다
    ALLY = 'ally'
    # 상대에게. 이번 장면의 인물(NPC)이나 같은 장소의 몬스터 하나다. 늘 맞히는 판정을 거친다(#805 ②)
    FOE = 'foe'


class SkillCost(Part):
    """기술 한 번의 비용(#805). 쓰는 사람의 수치(resources 의 key) 하나를 그만큼 낸다."""

    resource: Key
    amount: Annotated[int, Field(ge=1, le=SKILL_MAX_COST)]


class SkillCheck(Part):
    """
    기술의 맞히는 판정(#805 ②). 어느 능력으로, 어느 난이도에 도전하는가. 난이도를 비우면 룰북의 기본 난이도다.

    물건의 던지는 판정(items[].throw)과 같다. 능력치와 난이도가 규칙에 있는지는 규칙(Ruleset)이 본다.
    """

    ability: Key
    difficulty: Key | None = None


class Skill(Part):
    """
    기술이나 주문 하나(#805). 예: 치유의 손길(마나 2, 동료, 가볍게 회복), 기합(스태미나 1, 자신, 마나 +1),
    마력 화살(마나 1, 상대, 맞히면 가벼운 피해).

    key 는 시트(아는 기술)와 행동이 가리키는 이름표, name 은 보이는 이름이다.
    cost 는 쓸 때 내는 비용이다. 비우면 공짜다. 빗나가도 낸다. 모자라면 쓰지 못한다.
    target 은 누구에게 쓰나다. effects 는 대상에게 적힌 차례대로 드는 일들이다. 소모품의 효과와 같다
    (app/engine/item_effects.py, 화염구와 화염병이 같은 damage). 효과가 없으면 쓰고 아무 일도 없다(서술이 맡는다).
    check 는 맞히는 판정이다(#805 ②). 자기 자신에게는 굴리지 않는다. 그래서 자신에게만 쓰는 기술에는 적지 않는다.
      - 동료에게 쓰는 기술: 적으면 자기 아닌 동료에게 쓸 때 굴린다(동료에게 물건을 던지는 것과 같다).
        비우면 굴리지 않는다.
      - 상대에게 쓰는 기술: 늘 굴린다. 비우면 룰북의 맞히는 판정(rules.item_check)이다.
    맞히면 효과가 든다. 피해가 있으면 그 등급의 타격으로 판정해 방어, 세이브, 부상 표, 드롭이 치기와 같다.
    """

    key: Key
    name: Name
    cost: SkillCost | None = None
    target: SkillTarget = SkillTarget.SELF
    effects: Effects = []
    check: SkillCheck | None = None

    @model_validator(mode='after')
    def reject_check_on_self(self) -> Self:
        """자신에게만 쓰는 기술은 굴리지 않는다. 판정을 적지 않는다."""
        if self.target == SkillTarget.SELF and self.check is not None:
            raise ValueError('자신에게만 쓰는 기술에는 맞히는 판정이 없습니다.')
        return self


class LevelStep(Part):
    """
    레벨표의 한 줄(#286). 그 레벨이 되는 누적 경험치(xp)와, 그 레벨에 오를 때 받는 것이다.

    max_hp 는 오를 때 최대 HP 에 더하는 양이다. 지금 HP 도 그만큼 오른다(쓰러져 있으면 최대만 오른다).
    points 는 오를 때 받는 능력치 점수다. 플레이어가 능력치에 놓을 때까지 시트에 쌓여 있다.
    """

    xp: Annotated[int, Field(ge=1, le=PROGRESSION_MAX_XP)]
    max_hp: Annotated[int, Field(ge=0, le=LEVEL_MAX_HP_GAIN)] = 0
    points: Annotated[int, Field(ge=0, le=LEVEL_MAX_POINTS)] = 0


class Progression(Part):
    """
    성장(#286). 경험치를 모아 레벨이 오른다. 캐릭터는 레벨 1, 경험치 0 에서 시작한다.

    levels 는 레벨 2 부터 차례로 그 레벨이 되는 누적 경험치와 받는 것이다. 경험치는 줄마다 커야 한다.
    경험치를 주는 것(퀘스트의 보상 …)은 판이 적고, 레벨을 올리는 것은 엔진만 한다(app/tables/growth.py).
    """

    levels: Annotated[tuple[LevelStep, ...], Field(min_length=1, max_length=RULESET_MAX_LEVEL - 1)]

    @model_validator(mode='after')
    def require_rising_xp(self) -> Self:
        """뒤의 레벨일수록 더 많은 경험치가 든다. 같거나 적으면 두 레벨을 한꺼번에 오르게 되어 표가 뜻이 없다."""
        needed = [level.xp for level in self.levels]
        if any(later <= earlier for earlier, later in zip(needed, needed[1:], strict=False)):
            raise ValueError('레벨표의 경험치는 줄마다 커야 합니다.')
        return self


class Ruleset(Part):
    """
    규칙 한 벌.

    template 은 어느 템플릿에서 왔는지를 적어 둔 것이다(app/engine/templates/). 엔진은 이 값을 보지 않는다.
    narration(서술 지침)도 엔진은 보지 않는다. 서술자만 읽는다.
    """

    template: Key
    # 능력치들. 시트는 이 목록의 능력치를 빠짐없이 가져야 한다
    abilities: Annotated[tuple[Ability, ...], Field(min_length=1, max_length=RULESET_MAX_ABILITIES)]
    # 능력치의 점수가 가질 수 있는 범위
    score_min: Number
    score_max: Number
    modifier: Modifier
    # 판정에 굴리는 주사위의 면 수. 20 이면 d20 이다
    die: Annotated[int, Field(ge=RULESET_MIN_DIE, le=RULESET_MAX_DIE)]
    # 굴리는 주사위의 개수와 성공을 가르는 쪽(#404). 칸 자체는 늘 있어야 한다
    roll: Roll
    # 난이도의 단계들. 행동은 숫자가 아니라 이 중 하나를 고른다
    difficulties: Annotated[tuple[Difficulty, ...], Field(min_length=1, max_length=RULESET_MAX_DIFFICULTIES)]
    # 행동이 난이도를 고르지 않았을 때 쓰는 단계
    default_difficulty: Key
    # 피해와 회복의 양을 나타내는 등급들. 행동은 숫자가 아니라 이 중 하나를 고른다
    magnitudes: Annotated[tuple[Magnitude, ...], Field(min_length=1, max_length=RULESET_MAX_MAGNITUDES)]
    # 최대 HP 에 보정을 더하는 능력치. 플레이어가 능력치를 정한 캐릭터의 최대 HP 를 구할 때 쓴다.
    # None 이면 능력치가 최대 HP 에 닿지 않는다. 칸 자체는 늘 있어야 한다(기본값이 없다)
    hp_ability: Key | None
    # 차례를 정하는 능력치(민첩성). 라운드를 닫을 때 몬스터와 섞여 차례를 받으면 이 점수가 높은 쪽이 먼저다.
    # 기습한 쪽은 이보다 먼저다. None 이면 능력치로 차례를 정하지 않는다. 칸 자체는 늘 있어야 한다(기본값이 없다)
    initiative_ability: Key | None
    # 점수제. None 이면 이 규칙에는 점수제가 없다. 칸 자체는 늘 있어야 한다(기본값이 없다)
    point_buy: PointBuy | None
    # 능력치의 점수를 주사위로 정하는 법. None 이면 이 규칙에는 그런 방식이 없다. 칸 자체는 늘 있어야 한다
    score_roll: ScoreRoll | None
    # 죽음의 굴림. None 이면 이 규칙에서는 주사위가 캐릭터를 죽이지 않는다. 쓰러진 채로 있다.
    # 칸 자체는 늘 있어야 한다
    death_save: DeathSave | None
    # 부상들. 비어 있으면 이 규칙에는 부상이 없다
    injuries: Annotated[tuple[Injury, ...], Field(max_length=RULESET_MAX_INJURIES)]
    # 큰 타격이나 쓰러짐에 굴리는 부상 표. None 이면 표가 없다
    injury_table: InjuryTable | None
    # 부상 표를 언제 굴리는가
    injury_triggers: InjuryTriggers
    # 노려 치기의 어려움. None 이면 노려 치기가 없다
    called_shot: CalledShot | None
    # 치료. None 이면 이 규칙에는 치료가 없다(오래 가는 부상은 시간이 지나야 낫는다). 칸 자체는 늘 있어야 한다
    treatment: Treatment | None
    # 쉬기. None 이면 이 규칙에는 쉬는 행동이 없다. 칸 자체는 늘 있어야 한다
    rest: Rest | None
    # 훔치기. None 이면 이 규칙에는 훔치는 행동이 없다. 칸 자체는 늘 있어야 한다
    steal: Steal | None
    # 쓰러져 있는 동안 빼앗긴 NPC 가 깨어날 때의 반응. None 이면 반응이 없다. 칸 자체는 늘 있어야 한다
    robbed_wake: RobbedWake | None
    # 서술 지침(#616). 엔진은 보지 않는다. None 이면 공통의 지시만으로 서술한다. 칸 자체는 늘 있어야 한다
    narration: NarrationGuide | None
    # 장비의 칸들(#276). 비어 있으면 이 규칙에는 착용이 없다. 칸 자체는 늘 있어야 한다
    equipment_slots: Annotated[tuple[EquipmentSlot, ...], Field(max_length=RULESET_MAX_EQUIPMENT_SLOTS)]
    # 방어구의 규칙(#276). None 이면 방어구가 공격을 막지 않고, 부위도 굴리지 않는다. 칸 자체는 늘 있어야 한다
    armor: Armor | None
    # 물건을 인물이나 몬스터에게 쓸 때 맞히는 판정(#800). None 이면 물건을 자기와 동료에게만 쓴다.
    # 칸 자체는 늘 있어야 한다
    item_check: ItemCheck | None
    # HP 말고 캐릭터가 가지는 수치들(#804). 비어 있으면 HP 뿐이다. 칸 자체는 늘 있어야 한다
    resources: Annotated[tuple[Resource, ...], Field(max_length=RULESET_MAX_RESOURCES)]
    # 기술과 주문들(#805). 비어 있으면 기술이 없다. 누가 아는지는 시나리오의 시트에 적는다. 칸 자체는 늘 있어야 한다
    skills: Annotated[tuple[Skill, ...], Field(max_length=RULESET_MAX_SKILLS)]
    # 성질들(#886). 부상과 면역이 가리키는 이름표의 목록이다. 칸 자체는 늘 있어야 한다
    natures: Annotated[tuple[Nature, ...], Field(max_length=RULESET_MAX_NATURES)]
    # 몬스터의 타입마다 걸리지 않는 성질(#886). 적지 않은 타입은 면역이 없다. 칸 자체는 늘 있어야 한다
    monster_immunities: Annotated[tuple[KindImmunity, ...], Field(max_length=len(MonsterKind))]
    # 성장(#286). 경험치와 레벨표다. None 이면 이 규칙에서는 캐릭터가 성장하지 않는다. 칸 자체는 늘 있어야 한다
    progression: Progression | None
    # 맞서는 굴림(#254). None 이면 공격은 고정 난이도로 가른다(그 전에 굳힌 판). 칸 자체는 늘 있어야 한다
    defense: Defense | None

    @model_validator(mode='after')
    def reject_unknown_natures(self) -> Self:
        """
        성질의 이름표가 겹치지 않고, 부상(성질과 저항)과 타입마다의 면역이 가리키는 성질이 이 규칙에 있어야 한다(#886).

        한 타입은 한 번만 적는다.
        """
        keys = [nature.key for nature in self.natures]
        duplicates = find_duplicates(keys)
        if duplicates:
            raise ValueError(f'같은 성질이 두 번 있습니다: {", ".join(duplicates)}')
        known = set(keys)
        strangers = [
            injury.key
            for injury in self.injuries
            if not set(injury.natures) <= known
            or not {one.nature for one in injury.resistances} <= known
            or (injury.damage is not None and injury.damage.nature is not None and injury.damage.nature not in known)
        ]
        if strangers:
            raise ValueError(f'부상의 성질이 규칙에 없습니다: {", ".join(strangers)}')
        kinds = find_duplicates([immunity.kind for immunity in self.monster_immunities])
        if kinds:
            raise ValueError(f'같은 타입의 면역이 두 번 있습니다: {", ".join(kinds)}')
        unknown = [one.kind for one in self.monster_immunities if not set(one.natures) <= known]
        if unknown:
            raise ValueError(f'타입의 면역이 규칙에 없는 성질을 가리킵니다: {", ".join(unknown)}')
        return self

    @model_validator(mode='after')
    def reject_unknown_skills(self) -> Self:
        """
        기술의 이름표가 겹치지 않고, 비용의 수치와 효과가 가리키는 것(등급, 부상, 수치)이 이 규칙에 있어야 한다(#805).

        비용은 쓰는 사람(캐릭터)이 내므로 그 수치를 캐릭터가 가져야 한다.
        """
        duplicates = find_duplicates([skill.key for skill in self.skills])
        if duplicates:
            raise ValueError(f'같은 기술이 두 번 있습니다: {", ".join(duplicates)}')
        payable = {r.key for r in self.resources if ResourceHolder.CHARACTERS in r.holders}
        unpaid = [skill.key for skill in self.skills if skill.cost is not None and skill.cost.resource not in payable]
        if unpaid:
            raise ValueError(f'기술의 비용이 캐릭터의 수치가 아닙니다: {", ".join(unpaid)}')
        strangers = [skill.key for skill in self.skills if not effects_fit(self, skill.effects)]
        if strangers:
            raise ValueError(f'기술의 효과가 이 규칙에 없는 것을 가리킵니다: {", ".join(strangers)}')
        return self

    @model_validator(mode='after')
    def require_skill_checks(self) -> Self:
        """
        기술의 맞히는 판정(#805 ②)의 능력은 능력치에, 난이도는 난이도의 단계에 있어야 한다.

        상대에게 쓰는 기술이 판정을 비웠으면 룰북의 맞히는 판정(item_check)으로 굴린다. 그것도 없으면 굴릴 수 없다.
        """
        abilities = {ability.key for ability in self.abilities}
        difficulties = {difficulty.key for difficulty in self.difficulties}
        checks = [(skill.key, skill.check) for skill in self.skills if skill.check is not None]
        strangers = [
            key
            for key, check in checks
            if check.ability not in abilities or (check.difficulty is not None and check.difficulty not in difficulties)
        ]
        if strangers:
            raise ValueError(
                f'기술의 맞히는 판정이 이 규칙에 없는 능력치나 난이도를 가리킵니다: {", ".join(strangers)}'
            )
        unrolled = [s.key for s in self.skills if s.target == SkillTarget.FOE and s.check is None]
        if unrolled and self.item_check is None:
            raise ValueError(f'상대에게 쓰는 기술에 맞히는 판정이 없습니다: {", ".join(unrolled)}')
        return self

    @model_validator(mode='after')
    def reject_unknown_resources(self) -> Self:
        """수치의 이름표가 겹치지 않고, 최대에 쓰는 능력치와 문턱에 입히는 부상이 이 규칙에 있어야 한다."""
        duplicates = find_duplicates([resource.key for resource in self.resources])
        if duplicates:
            raise ValueError(f'같은 수치가 두 번 있습니다: {", ".join(duplicates)}')
        known = {ability.key for ability in self.abilities}
        unknown = [r.key for r in self.resources if r.max.ability is not None and r.max.ability not in known]
        if unknown:
            raise ValueError(f'수치의 최대에 쓰는 능력치가 규칙에 없습니다: {", ".join(unknown)}')
        injuries = {injury.key for injury in self.injuries}
        strangers = [
            r.key
            for r in self.resources
            if any(key is not None and key not in injuries for key in (r.at_min, r.at_max))
        ]
        if strangers:
            raise ValueError(f'수치의 문턱에 입히는 부상이 규칙에 없습니다: {", ".join(strangers)}')
        return self

    @model_validator(mode='after')
    def reject_unknown_injury_damage(self) -> Self:
        """부상이 라운드마다 입히는 피해(#254)의 등급은 이 규칙의 등급에 있어야 한다."""
        known = {magnitude.key for magnitude in self.magnitudes}
        strangers = [i.key for i in self.injuries if i.damage is not None and i.damage.magnitude not in known]
        if strangers:
            raise ValueError(f'부상의 라운드마다의 피해가 규칙에 없는 등급을 가리킵니다: {", ".join(strangers)}')
        return self

    @model_validator(mode='after')
    def reject_unknown_injury_escape(self) -> Self:
        """부상에서 벗어나는 판정(#254)의 능력치와 난이도는 이 규칙에 있어야 한다."""
        abilities = {ability.key for ability in self.abilities}
        difficulties = {difficulty.key for difficulty in self.difficulties}
        strangers = [
            injury.key
            for injury in self.injuries
            if injury.escape is not None
            and (
                injury.escape.ability not in abilities
                or (injury.escape.difficulty is not None and injury.escape.difficulty not in difficulties)
            )
        ]
        if strangers:
            raise ValueError(
                f'부상에서 벗어나는 판정이 규칙에 없는 능력치나 난이도를 가리킵니다: {", ".join(strangers)}'
            )
        return self

    @model_validator(mode='after')
    def reject_duplicate_slots(self) -> Self:
        """같은 칸이 두 번 있으면 거부한다. 어느 칸에 끼웠는지 알 수 없다."""
        duplicates = find_duplicates([slot.key for slot in self.equipment_slots])
        if duplicates:
            raise ValueError(f'같은 장비의 칸이 두 번 있습니다: {", ".join(duplicates)}')
        return self

    @model_validator(mode='after')
    def reject_duplicate_abilities(self) -> Self:
        """같은 이름의 능력치가 둘이면 시트가 어느 것을 가리키는지 알 수 없다."""
        duplicates = find_duplicates([ability.key for ability in self.abilities])
        if duplicates:
            raise ValueError(f'같은 능력치가 두 번 있습니다: {", ".join(duplicates)}')
        return self

    @model_validator(mode='after')
    def reject_duplicate_difficulties(self) -> Self:
        """같은 이름의 난이도가 둘이면 행동이 어느 것을 고른 것인지 알 수 없다."""
        duplicates = find_duplicates([difficulty.key for difficulty in self.difficulties])
        if duplicates:
            raise ValueError(f'같은 난이도가 두 번 있습니다: {", ".join(duplicates)}')
        return self

    @model_validator(mode='after')
    def reject_duplicate_magnitudes(self) -> Self:
        """같은 이름의 등급이 둘이면 행동이 어느 것을 고른 것인지 알 수 없다."""
        duplicates = find_duplicates([magnitude.key for magnitude in self.magnitudes])
        if duplicates:
            raise ValueError(f'같은 양의 등급이 두 번 있습니다: {", ".join(duplicates)}')
        return self

    @model_validator(mode='after')
    def require_known_hp_ability(self) -> Self:
        """최대 HP 에 닿는 능력치는 능력치 중 하나여야 한다."""
        if self.hp_ability is not None and self.hp_ability not in [ability.key for ability in self.abilities]:
            raise ValueError(f'최대 HP 에 닿는 능력치가 능력치에 없습니다: {self.hp_ability}')
        return self

    @model_validator(mode='after')
    def require_known_defense_ability(self) -> Self:
        """막는 능력치는 능력치 중 하나여야 한다(#254)."""
        known = [ability.key for ability in self.abilities]
        if self.defense is not None and self.defense.ability not in known:
            raise ValueError(f'막는 능력치가 능력치에 없습니다: {self.defense.ability}')
        return self

    @model_validator(mode='after')
    def require_known_initiative_ability(self) -> Self:
        """차례를 정하는 능력치는 능력치 중 하나여야 한다."""
        known = [ability.key for ability in self.abilities]
        if self.initiative_ability is not None and self.initiative_ability not in known:
            raise ValueError(f'차례를 정하는 능력치가 능력치에 없습니다: {self.initiative_ability}')
        return self

    @model_validator(mode='after')
    def require_purchasable_scores_in_range(self) -> Self:
        """점수제로 살 수 있는 점수는 규칙의 점수 범위 안이어야 한다. 범위 밖의 점수는 시트에 넣을 수 없다."""
        if self.point_buy is None:
            return self
        outside = [entry.score for entry in self.point_buy.costs if not self.score_min <= entry.score <= self.score_max]
        if outside:
            raise ValueError(f'점수제의 값표에 점수의 범위를 벗어난 점수가 있습니다: {outside}')
        return self

    @model_validator(mode='after')
    def require_rolled_scores_in_range(self) -> Self:
        """
        주사위로 나올 수 있는 점수는 모두 규칙의 점수 범위 안이어야 한다.

        가장 작은 것은 더하는 주사위가 모두 1 일 때, 가장 큰 것은 모두 가장 큰 눈일 때다.
        범위 밖의 점수가 나올 수 있으면, 서버가 굴린 값을 시트에 넣지 못하는 일이 생긴다.
        """
        if self.score_roll is None:
            return self
        lowest, highest = self.score_roll.keep, self.score_roll.keep * self.score_roll.sides
        if lowest < self.score_min or highest > self.score_max:
            raise ValueError(f'주사위로 나올 수 있는 점수({lowest}~{highest})가 점수의 범위를 벗어납니다.')
        return self

    @model_validator(mode='after')
    def require_item_check_setup(self) -> Self:
        """물건을 쓰는 판정의 능력은 능력치에, 난이도는 난이도의 단계에 있어야 한다(#800)."""
        if self.item_check is None:
            return self
        if self.item_check.ability not in {ability.key for ability in self.abilities}:
            raise ValueError(f'물건을 쓰는 판정의 능력치가 능력치에 없습니다: {self.item_check.ability}')
        if self.item_check.difficulty not in {difficulty.key for difficulty in self.difficulties}:
            raise ValueError(f'물건을 쓰는 판정의 난이도가 난이도에 없습니다: {self.item_check.difficulty}')
        return self

    @model_validator(mode='after')
    def require_steal_setup(self) -> Self:
        """훔치기의 능력과 눈치는 능력치에, 난이도는 난이도의 단계에 있어야 한다."""
        if self.steal is None:
            return self
        abilities = {ability.key for ability in self.abilities}
        used = {self.steal.ability, *([self.steal.awareness] if self.steal.awareness is not None else [])}
        if used - abilities:
            raise ValueError(f'훔치기의 능력치가 능력치에 없습니다: {", ".join(sorted(used - abilities))}')
        if self.steal.difficulty not in {difficulty.key for difficulty in self.difficulties}:
            raise ValueError(f'훔치기의 난이도가 난이도에 없습니다: {self.steal.difficulty}')
        return self

    @model_validator(mode='after')
    def require_rest_setup(self) -> Self:
        """
        쉬기의 회복 등급은 규칙에 있는 것이어야 하고, 되살아나기는 성공할 수 있어야 한다.

        되살아나기의 목표값이 주사위의 가장 큰 눈보다 크면 쓰러진 캐릭터는 쉬어서 결코 일어나지 못한다.
        그것을 바라면 revive 를 비운다.
        """
        if self.rest is None:
            return self
        magnitudes = {magnitude.key for magnitude in self.magnitudes}
        used = {self.rest.short.heal, *([self.rest.natural.heal] if self.rest.natural is not None else [])}
        if used - magnitudes:
            raise ValueError(f'쉬기의 회복 등급이 등급에 없습니다: {", ".join(sorted(used - magnitudes))}')
        if self.rest.revive is not None and not self.reachable(self.rest.revive.target):
            raise ValueError('되살아나기의 목표값에 주사위가 닿지 못합니다.')
        return self

    def reachable(self, target: int) -> bool:
        """
        보정 없이 굴려서 목표값에 닿을 수 있는가. over 면 가장 큰 합이 목표 이상, under 면 가장 작은 합이 목표 이하다.
        """
        if self.roll.style == RollStyle.UNDER:
            return self.roll.count <= target
        return target <= self.roll.count * self.die

    @model_validator(mode='after')
    def require_survivable_death_save(self) -> Self:
        """죽음의 굴림은 성공할 수 있어야 한다. 목표값에 주사위가 닿지 못하면 쓰러진 캐릭터는 반드시 죽는다."""
        if self.death_save is not None and not self.reachable(self.death_save.target):
            raise ValueError('죽음의 굴림의 목표값에 주사위가 닿지 못합니다.')
        return self

    @model_validator(mode='after')
    def require_roll_shifts(self) -> Self:
        """
        under 의 기량에 더하는 값은 난이도마다 하나씩 있어야 한다(#404). 없는 난이도의 값은 받지 않는다.

        under 와 방어 방식은 함께 쓰지 못한다(2026-11-08 결정). 관통, 세이브, AC 는 눈 + 보정 ≥ 목표에 맞춰 정했다.
        """
        if self.roll.style == RollStyle.OVER:
            return self
        keys = {difficulty.key for difficulty in self.difficulties}
        if set(self.roll.shifts) != keys:
            raise ValueError('under 의 shifts 에 난이도마다 하나씩, 규칙에 있는 난이도만 적습니다.')
        if self.armor is not None:
            raise ValueError('under 규칙은 아직 방어 방식(armor)을 쓰지 못합니다.')
        return self

    @model_validator(mode='after')
    def require_score_range(self) -> Self:
        """점수의 범위가 뒤집혀 있으면 어떤 점수도 들어갈 수 없다."""
        if self.score_min > self.score_max:
            raise ValueError('점수의 가장 작은 값이 가장 큰 값보다 큽니다.')
        return self

    @model_validator(mode='after')
    def reject_duplicate_injuries(self) -> Self:
        """같은 이름의 부상이 둘이면 표와 기록이 어느 것을 가리키는지 알 수 없다."""
        duplicates = find_duplicates([injury.key for injury in self.injuries])
        if duplicates:
            raise ValueError(f'같은 부상이 두 번 있습니다: {", ".join(duplicates)}')
        return self

    @model_validator(mode='after')
    def require_known_effect_abilities(self) -> Self:
        """부상의 효과가 가리키는 능력은 능력치 중 하나여야 한다."""
        known = {ability.key for ability in self.abilities}
        unknown = sorted(
            {key for injury in self.injuries for effect in injury.effects for key in effect.abilities} - known
        )
        if unknown:
            raise ValueError(f'부상의 효과가 가리키는 능력이 능력치에 없습니다: {", ".join(unknown)}')
        return self

    @model_validator(mode='after')
    def require_known_table_injuries(self) -> Self:
        """부상 표와 후유증 표에 나오는 부상은 부상 중 하나여야 한다."""
        known = {injury.key for injury in self.injuries}
        tables = [self.injury_table, *(injury.aftermath for injury in self.injuries)]
        unknown = sorted({key for table in tables if table is not None for key in table.injury_keys()} - known)
        if unknown:
            raise ValueError(f'표에 나오는 부상이 부상에 없습니다: {", ".join(unknown)}')
        return self

    @model_validator(mode='after')
    def require_table_for_triggers(self) -> Self:
        """큰 타격이나 쓰러짐에 굴리게 켰으면 굴릴 표가 있어야 한다."""
        triggers = self.injury_triggers
        if (triggers.big_hit_percent is not None or triggers.downed) and self.injury_table is None:
            raise ValueError('부상 표를 굴리게 켰는데 부상 표가 없습니다.')
        return self

    @model_validator(mode='after')
    def require_called_shot_setup(self) -> Self:
        """노려 치기를 켰으면 어려움을 정하는 법과 노릴 수 있는 부상이 하나는 있어야 한다."""
        if not self.injury_triggers.called_shot:
            return self
        if self.called_shot is None or not any(injury.aimable for injury in self.injuries):
            raise ValueError('노려 치기를 켰는데 어려움을 정하는 법이나 노릴 수 있는 부상이 없습니다.')
        return self

    @model_validator(mode='after')
    def require_treatment_setup(self) -> Self:
        """
        치료의 능력, 부상의 치료 난이도, 실패 표의 피해 등급은 규칙에 있는 것이어야 한다.

        치료할 수 있는 부상이 있으면 치료의 규칙도 있어야 한다. 없으면 무엇으로 판정할지 알 수 없다.
        """
        treatable = [injury for injury in self.injuries if injury.treat_difficulty is not None]
        if self.treatment is None:
            if treatable:
                raise ValueError('치료할 수 있는 부상이 있는데 치료의 규칙(treatment)이 없습니다.')
            return self
        if self.treatment.ability not in [ability.key for ability in self.abilities]:
            raise ValueError(f'치료의 능력이 능력치에 없습니다: {self.treatment.ability}')
        difficulties = {difficulty.key for difficulty in self.difficulties}
        unknown = sorted(
            {injury.treat_difficulty for injury in treatable if injury.treat_difficulty is not None} - difficulties
        )
        if unknown:
            raise ValueError(f'부상의 치료 난이도가 난이도에 없습니다: {", ".join(unknown)}')
        magnitudes = {magnitude.key for magnitude in self.magnitudes}
        used = {row.magnitude for row in self.treatment.mishaps.rows if row.magnitude is not None}
        if used - magnitudes:
            raise ValueError(f'치료 실패 표의 피해 등급이 등급에 없습니다: {", ".join(sorted(used - magnitudes))}')
        return self

    @model_validator(mode='after')
    def require_known_default(self) -> Self:
        """기본 난이도는 난이도의 단계 중 하나여야 한다."""
        if self.default_difficulty not in [difficulty.key for difficulty in self.difficulties]:
            raise ValueError(f'기본 난이도가 난이도의 단계에 없습니다: {self.default_difficulty}')
        return self
