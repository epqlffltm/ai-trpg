# trpg-server/app/rounds/moves.py

"""
닫히는 라운드에서 각자 한 일을 서술자에게 줄 모양(app/rounds/narrator.py)으로 만든다.

닫기 시작할 때 한 번 만들어 라운드에 굳힌다(build_moves). 서술은 지금 앉은 사람이 아니라 굳혀 둔 것을 읽는다
(frozen_moves). 그사이에 누가 나가도 장면에서 빠지지 않는다. 문체도 그때 굳힌다(frozen_style).
판정의 결과와 HP 의 변화, 지목의 결과는 선언에 적힌 것을, 죽음의 굴림은 라운드에 적힌 것을 읽는다. 여기서 굴리지 않는다.
DB 를 모른다.
"""

import uuid
from dataclasses import dataclass

from app.assets.models import NarrationStyle
from app.assets.scenarios.snapshot import CurrencySnapshot, Snapshot, containers_of, place_entries
from app.engine.check import known_ability
from app.engine.injury import find_injury
from app.engine.monster_kinds import MonsterKind
from app.engine.resources import Level, band_of, holds, is_open
from app.engine.ruleset import ResourceHolder, Ruleset
from app.rounds import injuries as round_injuries
from app.rounds import narration_request
from app.rounds.cast import CastMember, condition_of
from app.rounds.models import Declaration, Round
from app.rounds.monster_scene import SceneMonster
from app.rounds.monster_scene import condition as monster_condition
from app.rounds.move_lines import describe_resource
from app.rounds.narrator import (
    HealNote,
    HurtNote,
    InjuryNote,
    ItemNote,
    MonsterNote,
    Move,
    PersonState,
    PlaceNote,
    ResourceNote,
    WornNote,
)
from app.rounds.rests import NOTHING, Recovered
from app.rounds.state import (
    find_arrival,
    find_declaration,
    has_outcome,
    is_down,
    naming_of,
    pay_of,
    required,
    rules_of,
    trade_of,
)
from app.tables import equipment, injuries, items, money, place_items, places, resources, route_locks, sheets
from app.tables.content import snapshot_of
from app.tables.items import CatalogItem
from app.tables.models import GameTable, TableMember, TurnMode
from app.tables.npc_attitudes import attitude_word
from app.tables.resources import Bearer


def hurt_notes(ticks: list[dict], user_id: uuid.UUID) -> list[HurtNote]:
    """
    이 라운드가 닫힐 때 상태가 이 사람에게 입힌 피해들(#254, app/rounds/injury_ticks.py)을 서술자에게 줄 모양으로.

    깎인 양은 실제로 바뀐 HP 다(저항과 HP 의 바닥까지 든 뒤). 입은 순서다.
    """
    notes = []
    for tick in ticks:
        effect = tick['effect']
        if tick['kind'] != 'pc' or tick['user_id'] != str(user_id) or effect is None:
            continue
        nature = effect.get('nature')
        notes.append(
            HurtNote(
                name=tick['injury_name'], amount=effect['before'] - effect['after'], nature=nature and nature['name']
            )
        )
    return notes


def escaped_names(escapes: list[dict], user_id: uuid.UUID) -> list[str]:
    """이 라운드가 닫힐 때 이 사람이 판정으로 벗어난 상태들의 이름(#254). 입은 순서다."""
    return [
        one['injury_name']
        for one in escapes
        if one['check']['success'] and one['holder'].get('user_id') == str(user_id)
    ]


def healed_notes(ruleset: Ruleset | None, ended: list[round_injuries.Ended], user_id: uuid.UUID) -> list[HealNote]:
    """
    이 라운드가 닫힐 때 시간이 지나 나은 이 사람의 오래 가는 부상들을 서술자에게 줄 모양으로. 생긴 순서다.

    짧은 것이 풀린 것은 넣지 않는다. 지금 입고 있는 부상(injuries)에서 빠지는 것으로 충분하다.
    """
    if ruleset is None:
        return []
    notes = []
    for one in ended:
        if one.reason != round_injuries.EndReason.HEALED or one.holder.get('user_id') != str(user_id):
            continue
        definition = find_injury(ruleset, one.injury.injury)
        if definition is None:
            continue
        aftermath = one.aftermath['name'] if one.aftermath else None
        notes.append(HealNote(name=definition.name, aftermath=aftermath))
    return notes


def movers(table: GameTable, round_: Round) -> list[TableMember]:
    """
    서술자에게 한 일을 줄 사람들. 앉은 사람 모두다(들어온 순서).

    차례대로 진행하는 테이블(#287)이면 차례의 주인뿐이다. 나머지는 그 차례에 아무것도 하지 않았다.
    """
    if round_.actor_id is None and table.turn_mode != TurnMode.TURNS:
        return list(table.members)
    return [member for member in table.members if member.user_id == round_.actor_id]


def build_moves(
    table: GameTable,
    round_: Round,
    ended: list[round_injuries.Ended] | None = None,
    recovered: Recovered = NOTHING,
    quest_changes: list[dict] | None = None,
    met: list[dict] | None = None,
    ticks: list[dict] | None = None,
    escapes: list[dict] | None = None,
    roams: list[dict] | None = None,
) -> list[Move]:
    """
    닫히는 라운드에서 각자 한 일을 서술자에게 줄 모양으로 만든다. 닫기 시작할 때 한 번 만들어 라운드에 굳힌다.

    지금 앉아 있는 사람 모두가 들어간다. 선언을 내지 않은 사람은 아무것도 하지 않은 것으로 들어간다.
    판정의 결과와 HP 의 변화는 선언에 적힌 것을, 죽음의 굴림은 라운드에 적힌 것을 읽는다. 여기서 굴리지 않는다.
    쓰러져 있는지, 죽었는지는 이번 라운드의 결과를 반영한 뒤의 것이다. 그래서 판정과 죽음의 굴림 뒤에 부른다.
    이 라운드에 새로 들어온 캐릭터는 라운드에 적힌 것(arrivals)으로 안다. 누구의 뒤를 잇는지를 함께 준다.
    ended 는 이 라운드가 닫힐 때 끝난 부상들이다(expire_injuries). 시간이 지나 나은 것을 함께 준다.
    recovered 는 이 라운드가 닫힐 때의 되살아나기와 저절로 회복이다(app/rounds/rests.py 의 settle).
    quest_changes 는 이 라운드가 닫힐 때 엔진이 바꾼 퀘스트들이다(app/rounds/quest_goals.py). 가져간 물건을 함께 준다.
    met 은 이 라운드가 닫힐 때 무작위 조우로 나온 무리들이다(app/rounds/wanders.py, #283). 그 장소에 선 사람에게 준다.
    ticks 는 이 라운드가 닫힐 때 상태가 입힌 피해들이다(app/rounds/injury_ticks.py, #254). 입은 사람에게 준다.
    escapes 는 이 라운드가 닫힐 때 굴린 벗어나기다(app/rounds/injury_escapes.py, #254). 벗어난 것만 그 사람에게 준다.
    roams 는 이 라운드가 닫힐 때 캐릭터가 선 곳에 들어온 몬스터들이다(app/rounds/monster_roams.py, #254). 그곳에 선
    사람에게 준다.
    쉬는 행동의 결과는 선언에 적혀 있다.
    """
    ended = ended or []
    quest_changes = quest_changes or []
    met = met or []
    ticks = ticks or []
    escapes = escapes or []
    roams = roams or []
    members = movers(table, round_)
    declarations = [find_declaration(round_, member.user_id) for member in members]
    wounded = any(member.sheet is not None and injuries.active(member.sheet.injuries) for member in table.members)
    needs_rules = wounded or bool(ended) or any(has_outcome(declaration) for declaration in declarations)
    ruleset = rules_of(table) if needs_rules else None
    holding = any(member.sheet is not None and member.sheet.items for member in table.members)
    on_map = any(member.sheet is not None and member.sheet.place_id is not None for member in table.members)
    paying = has_money(table) or any(trade_of(one) or pay_of(one) for one in declarations)
    # 판의 복사본은 통째로 읽는 일이라 싸지 않다. 소지품이나 맵이나 돈이 있을 때만 한 번 읽는다
    snapshot = snapshot_of(table) if holding or on_map or paying else None
    catalog = items.catalog(snapshot) if snapshot is not None else {}
    mapping = map_view(table, snapshot, catalog) if on_map and snapshot is not None else None
    currency = snapshot.currency if snapshot is not None else None
    # 수치(#804)는 규칙에 있다. 이미 읽은 규칙이 없으면 한 번 읽는다
    resource_rules = ruleset or (snapshot.rulebook.rules if snapshot is not None else rules_of(table))

    moves = []
    for member, declaration in zip(members, declarations, strict=True):
        content = declaration.content if declaration else None
        verdict = (
            narration_request.to_verdict(required(ruleset, 'ruleset'), declaration)
            if has_outcome(declaration)
            else None
        )
        arrival = find_arrival(round_, member.user_id)
        moves.append(
            Move(
                character_name=required(member.character_name, 'character_name'),
                content=content,
                text_only=is_text_only(declaration),
                verdict=verdict,
                downed=is_down(member),
                death_save=narration_request.find_death_save(round_, member.user_id, resource_rules.roll.style.value),
                dead=sheets.is_dead(member),
                lost_turn=declaration.outcome.get('turn_lost') if declaration and declaration.outcome else None,
                replaces=arrival['replaces'] if arrival else None,
                injuries=worn_notes(ruleset, member),
                healed=healed_notes(ruleset, ended, member.user_id),
                hurt_by=hurt_notes(ticks, member.user_id),
                escaped=escaped_names(escapes, member.user_id),
                naming=narration_request.to_naming(naming_of(declaration)),
                item_action=narration_request.to_item_action(declaration),
                skill=narration_request.to_skill(declaration),
                throw=narration_request.to_throw(declaration),
                items=held_notes(catalog, member),
                worn=worn_notes_of(snapshot, catalog, member),
                travel=narration_request.to_travel(declaration, snapshot.rulebook.rules if snapshot else None),
                search=narration_request.to_search(declaration),
                door=narration_request.to_door(declaration, snapshot.rulebook.rules if snapshot else None),
                take=narration_request.to_take(declaration),
                put_down=narration_request.to_put_down(declaration),
                trap_set=narration_request.to_trap_set(declaration),
                disarm=narration_request.to_disarm(declaration, snapshot.rulebook.rules if snapshot else None),
                steal=narration_request.to_steal(declaration),
                loot=narration_request.to_loot(declaration),
                trade=narration_request.to_trade(declaration, currency),
                pay=narration_request.to_pay(declaration, currency),
                money=money_note(currency, member),
                resources=resource_notes(resource_rules, member),
                handed_over=narration_request.find_handed_over(quest_changes, member.user_id),
                target_gone=narration_request.to_target_gone(declaration),
                rest=narration_request.to_rest(declaration),
                wait=narration_request.to_wait(declaration),
                cover=narration_request.to_cover(declaration),
                defending=narration_request.to_defending(declaration),
                revival=narration_request.find_revival(recovered.revivals, member.user_id),
                recovery=narration_request.find_recovery(recovered.natural, member.user_id),
                place=place_note(mapping, member),
                wander=narration_request.find_wander(met, member.sheet.place_id if member.sheet else None),
                roamed=narration_request.find_roamed(roams, member.sheet.place_id if member.sheet else None),
            )
        )
    return moves


def is_text_only(declaration: Declaration | None) -> bool:
    """행동을 붙이지 않고 글만 낸 선언인가(F38). 선언을 내지 않았으면 아니다(describe_idle 이 따로 적는다)."""
    return declaration is not None and bool(declaration.content) and declaration.action is None


@dataclass(frozen=True)
class MapView:
    """
    이 라운드의 행동까지 반영한 뒤에 테이블이 아는 맵과, 판의 장소 이름들. 캐릭터마다 서 있는 곳을 적을 때 함께 쓴다.

    아는 맵에는 이 라운드에 찾은 숨긴 길이 들어 있다. 찾기와 가기를 판정한 뒤에 만든다.
    table 은 장소에 남은 물건(app/tables/place_items.py)을, catalog 는 판의 물건의 이름을 찾는다.
    """

    table: GameTable
    snapshot: Snapshot
    known: places.KnownMap | None
    knowledge: places.Knowledge
    names: dict[uuid.UUID, str]
    catalog: dict[uuid.UUID, CatalogItem]


def map_view(table: GameTable, snapshot: Snapshot, catalog: dict[uuid.UUID, CatalogItem]) -> MapView:
    """테이블이 지금 아는 맵을 읽는다. 맵이 없는 판이면 아는 맵이 None 이다."""
    knowledge = places.knowledge(table)
    names = {entry.id: entry.name for entry in place_entries(snapshot)}
    return MapView(table, snapshot, places.known_map(snapshot, knowledge), knowledge, names, catalog)


def item_notes_at(mapping: MapView, place_id: uuid.UUID) -> list[ItemNote]:
    """그 장소에 보이게 놓인 물건들을 서술자에게 줄 모양으로. 같은 물건은 합친다."""
    return [
        ItemNote(name=mapping.catalog[pile.entry_id].name, count=pile.count)
        for pile in place_items.piles_at(mapping.table, place_id)
    ]


def hidden_item_names(mapping: MapView, place_id: uuid.UUID) -> list[str]:
    """그 장소에 아직 찾지 않은 숨긴 물건의 이름들. GM 만 안다. 같은 이름은 한 번만 적는다."""
    names = [mapping.catalog[row.entry_id].name for row in place_items.hidden_rows(mapping.table, place_id)]
    return list(dict.fromkeys(names))


def exit_name(mapping: MapView, here: uuid.UUID, there: uuid.UUID) -> str:
    """
    나가는 길 하나의 이름. 길의 조건이 있으면 이름 뒤에 붙인다(#281).

    예: 광장, 탑(잠긴 문), 절벽 위(넘기: 근력), 창고(빗장 걸림), 지하실(부서진 문).
    무슨 열쇠인지와 실패의 피해는 적지 않는다.
    """
    route = required(places.route_between(mapping.known, here, there), 'route')
    marks = []
    if route_locks.is_broken(mapping.table, route):
        marks.append('부서진 문')
    if route_locks.is_barred(mapping.table, route):
        marks.append('빗장 걸림')
    if route_locks.is_locked(mapping.table, route):
        marks.append('잠긴 문')
    if route.cross is not None:
        ability = known_ability(mapping.snapshot.rulebook.rules, route.cross.ability)
        marks.append(f'넘기: {ability.name}')
    return f'{mapping.names[there]}({", ".join(marks)})' if marks else mapping.names[there]


def known_containers(mapping: MapView, here: uuid.UUID) -> list[str]:
    """
    그 장소를 품은 장소들의 이름(#284). 가장 바깥부터(마을, 여관)이고 테이블이 아는 곳만이다.

    숨긴 통로로 안쪽부터 닿았으면 바깥을 모를 수 있다. 모르는 장소의 이름을 서술에 흘리지 않는다.
    """
    if mapping.known is None:
        return []
    known = mapping.known
    return [mapping.names[place] for place in containers_of(mapping.snapshot, here) if known.has(place)]


def place_note(mapping: MapView | None, member: TableMember) -> PlaceNote | None:
    """
    이 사람의 지금 캐릭터가 서 있는 곳을 서술자에게 줄 모양으로. 맵에 서 있지 않으면 None.

    아는 길로 갈 수 있는 곳(exits)과, 그곳에 닿은 아직 찾지 않은 숨긴 길의 다른 끝(hidden)을 함께 준다.
    그곳에 보이게 놓인 물건(items)과 아직 찾지 않은 숨긴 물건(hidden_items)도 준다.
    hidden 과 hidden_items 는 GM 만 안다. 언어 모델의 맵 절에만 들어간다(app/rounds/prompt.py).
    그곳을 품은 아는 장소들(path, #284)도 준다.
    """
    if mapping is None or member.sheet is None or member.sheet.place_id is None:
        return None
    here = member.sheet.place_id
    exits = places.exits(mapping.known, here)
    hidden = places.hidden_routes_at(mapping.snapshot, mapping.knowledge, here)
    return PlaceNote(
        name=mapping.names[here],
        exits=[exit_name(mapping, here, place) for place in exits],
        hidden=[mapping.names[route.to_place if route.from_place == here else route.from_place] for route in hidden],
        items=item_notes_at(mapping, here),
        hidden_items=hidden_item_names(mapping, here),
        path=known_containers(mapping, here),
    )


def held_notes(catalog: dict[uuid.UUID, CatalogItem], member: TableMember) -> list[ItemNote]:
    """이 사람의 지금 캐릭터가 가진 물건들을 서술자에게 줄 모양으로. 판의 물건 순서다."""
    if member.sheet is None:
        return []
    rows = items.in_catalog_order(member.sheet.items, catalog)
    return [ItemNote(name=catalog[item.entry_id].name, count=item.count) for item in rows]


def worn_notes_of(
    snapshot: Snapshot | None, catalog: dict[uuid.UUID, CatalogItem], member: TableMember
) -> list[WornNote]:
    """이 사람의 지금 캐릭터가 착용한 물건들을 서술자에게 줄 모양으로(#276). 규칙의 칸의 차례, 칸은 이름이다."""
    if snapshot is None or member.sheet is None:
        return []
    rules = snapshot.rulebook.rules
    rows = equipment.in_slot_order(member.sheet.worn, rules)
    return [WornNote(name=catalog[row.entry_id].name, slots=equipment.slot_names(rules, row.slots)) for row in rows]


def has_money(table: GameTable) -> bool:
    """앉은 사람 중 누가 돈을 가졌는가(#278). 돈이 없는 판의 테이블은 늘 거짓이다."""
    return any(member.sheet is not None and member.sheet.money > 0 for member in table.members)


def money_note(currency: CurrencySnapshot | None, member: TableMember) -> str | None:
    """이 사람의 지금 캐릭터가 가진 돈의 글(금화 30닢). 돈이 없는 판이거나 판을 읽지 않았으면 None."""
    if currency is None or member.sheet is None:
        return None
    return money.money_text(currency, member.sheet.money)


def resource_notes(ruleset: Ruleset, member: TableMember) -> list[ResourceNote]:
    """이 사람의 지금 캐릭터의 수치들(#804, 마나 3/6). 규칙의 차례다. 시트가 없으면 비어 있다."""
    if member.sheet is None:
        return []
    return [level_note(level) for level in resources.levels_of(ruleset, member.sheet)]


def level_note(level: Level) -> ResourceNote:
    """수치 하나의 지금(#804). 숨긴 수치는 숫자 없이 네 단계의 말로 준다."""
    if is_open(level.resource):
        return ResourceNote(name=level.resource.name, value=level.value, max=level.maximum)
    return ResourceNote(name=level.resource.name, word=band_of(level.value, level.resource.min, level.maximum))


def worn_notes(ruleset: Ruleset | None, member: TableMember) -> list[InjuryNote]:
    """이 사람의 지금 캐릭터가 입고 있는 부상들을 서술자에게 줄 모양으로. 규칙을 읽지 않았으면 입은 것이 없다."""
    if ruleset is None or member.sheet is None:
        return []
    return round_injuries.notes(ruleset, member.sheet.injuries)


def frozen_style(table: GameTable, round_: Round) -> NarrationStyle:
    """
    닫는 중인 라운드에 굳혀 둔 문체를 읽는다.

    굳혀 둔 것이 없으면 지금 테이블의 문체다. 굳히기 전에 닫기 시작한 라운드만 그렇다.
    """
    return NarrationStyle(round_.narration_style or table.narration_style)


def frozen_moves(table: GameTable, round_: Round) -> list[Move]:
    """
    닫는 중인 라운드에 굳혀 둔 각자 한 일을 읽는다.

    굳혀 둔 것이 없으면 지금 앉은 사람들로 만든다. 굳히기 전에 닫기 시작한 라운드만 그렇다(마이그레이션 c9e1f3a5b7d8).
    """
    if round_.moves is None:
        return build_moves(table, round_)
    return narration_request.read_moves(round_.moves)


def to_people(
    cast: list[CastMember], ruleset: Ruleset, places: dict[uuid.UUID, str] | None = None
) -> list[PersonState]:
    """
    이번 장면의 인물들을 서술자에게 줄 모양으로. 몸 상태를 말로 적는다. 숫자는 주지 않는다. 입은 부상을 함께 준다.

    places 는 판의 장소 항목의 이름이다. 자리가 있는 인물에는 있는 장소의 이름을 붙인다(#282).
    """
    names = places or {}
    return [
        PersonState(
            name=member.name,
            condition=condition_of(member.npc),
            injuries=round_injuries.notes(ruleset, member.npc.injuries),
            attitude=attitude_word(member.npc),
            place=names.get(member.npc.place_id) if member.npc.place_id is not None else None,
            resources=word_notes(ruleset, member.npc, ResourceHolder.NPCS),
        )
        for member in cast
    ]


def word_notes(ruleset: Ruleset, bearer: Bearer, holder: ResourceHolder) -> list[ResourceNote]:
    """
    인물이나 몬스터의 수치들(#804)을 말로. HP 처럼 숫자는 주지 않는다. 보이기와 상관없이 늘 말이다.

    예: 마나 바닥, 광기 넉넉함
    그 쪽이 가지는 수치가 규칙에 없으면(대부분의 판) 가진 쪽을 들여다보지 않고 빈 목록이다.
    """
    if not any(holds(resource, holder) for resource in ruleset.resources):
        return []
    return [
        ResourceNote(name=level.resource.name, word=band_of(level.value, level.resource.min, level.maximum))
        for level in resources.levels_of(ruleset, bearer, holder)
    ]


def place_names(snapshot: Snapshot) -> dict[uuid.UUID, str]:
    """판의 장소 항목마다 이름."""
    return {entry.id: entry.name for entry in place_entries(snapshot)}


# 몬스터의 타입을 서술자에게 보일 말. 기타는 적지 않는다
MONSTER_KINDS = {
    MonsterKind.HUMANOID: '인간형',
    MonsterKind.BEAST: '야수',
    MonsterKind.UNDEAD: '언데드',
    MonsterKind.CONSTRUCT: '구조물',
}


def described_condition(ruleset: Ruleset, monster: SceneMonster) -> str:
    """
    한 마리의 몸 상태. 입고 있는 부상이 있으면 그 이름을 붙인다(#799). 수치(#804)가 있으면 말로 붙인다.
    예: 다침(중독, 팔 골절)
        다침(중독) [마나 바닥]

    부상의 이름은 규칙에 적힌 것이다. 숫자는 주지 않는다.
    """
    condition = monster_condition(monster)
    names = [injury.name for injury in round_injuries.worn(ruleset, monster.state.injuries)]
    described = f'{condition}({", ".join(names)})' if names else condition
    words = word_notes(ruleset, monster.state, ResourceHolder.MONSTERS)
    return f'{described} [{", ".join(describe_resource(note) for note in words)}]' if words else described


def monster_note(ruleset: Ruleset, monsters: list[SceneMonster], place: str) -> MonsterNote:
    """
    같은 장소의 같은 몬스터 마리들(네임드면 한 마리)을 서술자에게 줄 모양으로. 마리마다의 몸 상태를 번호 순서로 준다.
    """
    definition = monsters[0].definition
    return MonsterNote(
        name=definition.name,
        kind=MONSTER_KINDS.get(definition.kind, ''),
        content=definition.content,
        place=place,
        unique=definition.unique,
        conditions=[described_condition(ruleset, monster) for monster in monsters],
    )


def to_monster_notes(snapshot: Snapshot, monsters: list[SceneMonster]) -> list[MonsterNote]:
    """
    이번 장면의 몬스터들을 서술자에게 줄 모양으로. 같은 장소의 같은 몬스터를 하나로 모은다. 장면의 순서다.

    네임드 몹은 판 전체에서 한 마리라 늘 혼자다. 일반 몹은 종류와 마리마다의 몸 상태(와 입은 부상)만 준다.
    숫자(HP, 능력치)는 주지 않는다.
    """
    if not monsters:
        return []
    names = {entry.id: entry.name for entry in place_entries(snapshot)}
    groups: dict[tuple, list[SceneMonster]] = {}
    for monster in monsters:
        groups.setdefault((monster.state.place_id, monster.state.monster_id), []).append(monster)
    ruleset = snapshot.rulebook.rules
    return [monster_note(ruleset, group, names.get(place_id, '')) for (place_id, _), group in groups.items()]
