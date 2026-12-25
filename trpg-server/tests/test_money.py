# trpg-server/tests/test_money.py

"""
돈(#278)의 작은 규칙들을 검증한다. DB 를 쓰지 않는다. 거래를 API 로 보는 것은 tests/test_trades.py 다.

보는 것.
  - 시나리오의 화폐의 모양. 판의 형식 46: 돈을 쓰는 칸은 화폐가 있어야 하고, 옛 판은 돈이 없는 판으로 읽는다.
  - 캐릭터의 돈: 시작 돈(판 + 프리젠, 상한), 더하기와 빼기(상한과 0), 보상처럼 상한까지 주기.
  - 값: 살 때는 값 × 개수, 팔 때는 하나의 값에 백분율을 곱해 내림한 것 × 개수. 돈의 글.
  - 퀘스트의 돈의 보상: 살아 있는 캐릭터마다, 상한에 닿으면 거기까지.
  - 거래를 다시 볼 때의 까닭의 차례, 서술의 줄, 기록의 줄.
"""

import uuid
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import cast

import pytest
from pydantic import ValidationError

from app.assets.models import MONEY_MAX, NpcAttitude
from app.assets.scenarios.schemas import Currency, ItemRule, NpcSheet, Pregen, QuestRule
from app.assets.scenarios.snapshot import CurrencySnapshot, NpcSheetSnapshot, Snapshot
from app.assets.scenarios.upgrades import UPGRADES, upgrade_from_45
from app.engine.action import ActionKind, BuyAction, PayAction, SellAction
from app.events.models import EventType, TableEvent
from app.rounds import moves, prompt, trade_claims, trades
from app.rounds.cast import CastMember
from app.rounds.models import Declaration
from app.rounds.move_lines import describe_move, describe_pay, describe_trade
from app.rounds.narrator import Move, NarrationRequest, PayNote, TradeNote, TravelNote
from app.tables import money, quests
from app.tables.errors import TableConflictError
from app.tables.models import (
    GameTable,
    NpcStatus,
    QuestStatus,
    TableItem,
    TableMember,
    TableNpc,
    TableNpcItem,
    TableSheet,
)
from app.transcripts.labels import Labels
from app.transcripts.markdown import render_event
from tests.sheets import SHEET

GOLD = CurrencySnapshot(name='금화', unit='닢', starting=30, sell_percent=50)
POTION = uuid.UUID('aaaaaaaa-0000-4000-8000-000000000001')
PELT = uuid.UUID('aaaaaaaa-0000-4000-8000-000000000002')
HANS = uuid.UUID('aaaaaaaa-0000-4000-8000-000000000003')


def sheet_with(amount: int = 0, *held: tuple[uuid.UUID, int]) -> TableSheet:
    return TableSheet(money=amount, items=[TableItem(entry_id=entry_id, count=count) for entry_id, count in held])


def member_with(sheet: TableSheet, dead: bool = False) -> TableMember:
    sheet.died_at = datetime(2026, 10, 24, tzinfo=UTC) if dead else None
    # 앉은 사람(TableMember)의 흉내. 지금 캐릭터의 시트는 sheet 와 current_sheet 둘로 읽는다
    return cast(
        TableMember, SimpleNamespace(user_id=uuid.uuid4(), character_name='기사', sheet=sheet, current_sheet=sheet)
    )


# --- 시나리오의 화폐와 판 ---


@pytest.mark.parametrize(
    'body',
    [
        {'name': ''},
        {'name': '금화', 'sell_percent': 101},
        {'name': '금화', 'sell_percent': -1},
        {'name': '금화', 'starting': MONEY_MAX + 1},
        {'name': '금화', 'unit': '닢' * 11},
        {'name': '금화', 'rate': 2},
    ],
)
def test_a_wrong_currency_is_refused(body: dict):
    with pytest.raises(ValidationError):
        Currency.model_validate(body)


def test_a_currency_starts_with_nothing_and_buys_back_at_half():
    assert Currency(name='금화') == Currency(name='금화', unit='', starting=0, sell_percent=50)


@pytest.mark.parametrize(
    ('model', 'body'),
    [
        (ItemRule, {'entry_id': str(POTION), 'price': 0}),
        (ItemRule, {'entry_id': str(POTION), 'price': MONEY_MAX + 1}),
        (Pregen, {'name': '약사', 'money': -1}),
        (QuestRule, {'entry_id': str(POTION), 'reward_money': MONEY_MAX + 1}),
    ],
)
def test_wrong_amounts_are_refused(model, body: dict):
    with pytest.raises(ValidationError):
        model.model_validate(body)


def test_nothing_costs_money_unless_written():
    assert ItemRule(entry_id=POTION).price is None
    assert Pregen(name='약사').money == 0
    assert QuestRule(entry_id=POTION).reward_money == 0
    assert NpcSheet.model_validate({'entry_id': HANS, 'sheet': SHEET}).merchant is False


def test_an_old_snapshot_has_no_money():
    document = {
        'format': 45,
        'items': [{'entry_id': str(POTION), 'kind': 'gear'}],
        'pregens': [{'name': '약사', 'description': '', 'sheet': SHEET, 'items': []}],
        'quests': [{'entry_id': str(PELT), 'reward': []}],
        'npc_sheets': [{'entry_id': str(HANS), 'sheet': SHEET}],
    }

    upgraded = upgrade_from_45(document)

    assert upgraded['format'] == 46
    assert upgraded['currency'] is None
    assert upgraded['items'][0]['price'] is None
    assert upgraded['pregens'][0]['money'] == 0
    assert upgraded['quests'][0]['reward_money'] == 0
    assert upgraded['npc_sheets'][0]['merchant'] is False
    assert 'price' not in document['items'][0]
    assert UPGRADES[45] is upgrade_from_45


# --- 캐릭터의 돈 ---


def snapshot_of(currency: CurrencySnapshot | None, *pregen_money: int) -> Snapshot:
    return cast(
        Snapshot, SimpleNamespace(currency=currency, pregens=[SimpleNamespace(money=amount) for amount in pregen_money])
    )


def test_the_starting_money_adds_the_pregen_s():
    snapshot = snapshot_of(GOLD, 0, 25)

    assert money.starting_money(snapshot, None) == 30
    assert money.starting_money(snapshot, 0) == 30
    assert money.starting_money(snapshot, 1) == 55


def test_the_starting_money_stops_at_the_cap():
    rich = GOLD.model_copy(update={'starting': MONEY_MAX})

    assert money.starting_money(snapshot_of(rich, 1), 0) == MONEY_MAX


def test_without_a_currency_nobody_has_money():
    assert money.starting_money(snapshot_of(None, 25), 0) == 0


def test_a_new_sheet_is_given_its_starting_money():
    sheet = TableSheet()

    money.endow(sheet, snapshot_of(GOLD, 25), 0)

    assert sheet.money == 55


def test_money_is_added_up_to_the_cap_only():
    sheet = sheet_with(MONEY_MAX - 5)

    with pytest.raises(TableConflictError):
        money.add_money(sheet, 6)

    assert sheet.money == MONEY_MAX - 5
    assert money.add_money(sheet, 5) == MONEY_MAX


def test_money_is_never_taken_below_zero():
    sheet = sheet_with(10)

    with pytest.raises(TableConflictError):
        money.remove_money(sheet, 11)

    assert sheet.money == 10
    assert money.remove_money(sheet, 10) == 0


def test_a_reward_fills_up_to_the_cap():
    sheet = sheet_with(MONEY_MAX - 3)

    assert money.add_up_to(sheet, 10) == 3
    assert sheet.money == MONEY_MAX


def test_buying_costs_the_price_times_the_count():
    assert money.buying_price(10, 3) == 30


@pytest.mark.parametrize(('percent', 'gain'), [(50, 6), (100, 15), (0, 0), (34, 3)])
def test_selling_rounds_down_each_one(percent: int, gain: int):
    currency = GOLD.model_copy(update={'sell_percent': percent})

    # 하나의 값 5 에 백분율을 곱해 내림한 것 × 3 개
    assert money.selling_price(currency, 5, 3) == gain


@pytest.mark.parametrize(
    ('currency', 'text'),
    [(GOLD, '금화 1,200닢'), (GOLD.model_copy(update={'unit': ''}), '금화 1,200')],
)
def test_money_reads_in_the_currency(currency: CurrencySnapshot, text: str):
    assert money.money_text(currency, 1200) == text


# --- 퀘스트의 돈의 보상 ---


def quest_with(reward_money: int) -> quests.CatalogQuest:
    return quests.CatalogQuest(
        entry_id=PELT, name='늑대 사냥', start=QuestStatus.ACTIVE, reward=[], reward_money=reward_money
    )


def test_every_living_character_gets_the_reward_money():
    alive, near_cap, dead = sheet_with(5), sheet_with(MONEY_MAX - 2), sheet_with(0)
    members = [member_with(alive), member_with(near_cap), member_with(dead, dead=True)]
    table = cast(GameTable, SimpleNamespace(id=uuid.uuid4(), members=members))

    rewards = quests.give_rewards(table, quest_with(10), {})

    assert [reward['money'] for reward in rewards] == [
        {'count': 10, 'total': 15, 'capped': False},
        {'count': 2, 'total': MONEY_MAX, 'capped': True},
    ]
    assert dead.money == 0


def test_a_quest_without_rewards_gives_nothing():
    table = cast(GameTable, SimpleNamespace(id=uuid.uuid4(), members=[member_with(sheet_with(5))]))

    assert quests.give_rewards(table, quest_with(0), {}) == []


# --- 차례가 왔을 때 다시 보기 ---


def merchant(status: NpcStatus = NpcStatus.ALIVE, attitude: NpcAttitude = NpcAttitude.NEUTRAL, stock: int = 3):
    definition = NpcSheetSnapshot.model_validate(
        {
            'entry_id': HANS,
            'sheet': SHEET,
            'merchant': True,
            'equipment': [{'entry_id': PELT, 'count': 1, 'chance': 100}],
            'inventory': [{'entry_id': POTION, 'count': 3, 'chance': 100}],
        }
    )
    npc = TableNpc(entry_id=HANS, status=status, attitude=attitude, items=[TableNpcItem(slot=1, count=stock)])
    return CastMember(entry_id=HANS, name='상인', npc=npc, definition=definition)


@pytest.mark.parametrize(
    ('seller', 'cash', 'held', 'reason'),
    [
        (merchant(status=NpcStatus.DOWNED, stock=0), 0, 99, trades.Reason.UNAVAILABLE),
        (merchant(attitude=NpcAttitude.HOSTILE), 100, 0, trades.Reason.UNAVAILABLE),
        (merchant(stock=1), 0, 99, trades.Reason.OUT_OF_STOCK),
        (merchant(), 19, 99, trades.Reason.NOT_ENOUGH_MONEY),
        (merchant(), 20, 98, trades.Reason.FULL),
        (merchant(), 20, 97, None),
    ],
)
def test_a_purchase_is_checked_again_in_order(seller: CastMember, cash: int, held: int, reason: str | None):
    buyer = member_with(sheet_with(cash, (POTION, held)))
    action = BuyAction(kind=ActionKind.BUY, npc=HANS, item=POTION, count=2)

    assert trades.buy_shortfall(buyer, seller, action, 20) == reason


@pytest.mark.parametrize(
    ('seller', 'held', 'cash', 'reason'),
    [
        (merchant(status=NpcStatus.DEAD), 0, MONEY_MAX, trades.Reason.UNAVAILABLE),
        (merchant(), 1, MONEY_MAX, trades.Reason.NOT_HELD),
        (merchant(), 2, MONEY_MAX - 7, trades.Reason.TOO_MUCH_MONEY),
        (merchant(), 2, MONEY_MAX - 8, None),
    ],
)
def test_a_sale_is_checked_again_in_order(seller: CastMember, held: int, cash: int, reason: str | None):
    owner = member_with(sheet_with(cash, (PELT, held)))
    action = SellAction(kind=ActionKind.SELL, npc=HANS, item=PELT, count=2)

    assert trades.sell_shortfall(owner, seller, action, 8) == reason


@pytest.mark.parametrize(
    ('cash', 'recipient', 'reason'),
    [
        (9, member_with(sheet_with(0)), trades.Reason.NOT_ENOUGH_MONEY),
        (10, None, trades.Reason.TARGET_GONE),
        (10, member_with(sheet_with(MONEY_MAX - 9)), trades.Reason.TOO_MUCH_MONEY),
        (10, member_with(sheet_with(MONEY_MAX - 10)), None),
    ],
)
def test_a_payment_is_checked_again_in_order(cash: int, recipient, reason: str | None):
    payer = member_with(sheet_with(cash))
    action = PayAction(kind=ActionKind.PAY, target=uuid.uuid4(), amount=10)

    assert trades.pay_shortfall(payer, recipient, action) == reason


def test_a_merchant_sells_only_what_it_carries_in_its_pack():
    seller = merchant()

    assert trades.stock_of(seller, POTION).count == 3
    # 장비로 걸친 가죽은 팔지 않는다
    assert trades.stock_of(seller, PELT) is None


def test_someone_without_a_merchant_sheet_does_not_trade():
    assert not trades.is_merchant(CastMember(entry_id=HANS, name='상인', npc=TableNpc(), definition=None))


# --- 서술과 기록 ---


@pytest.mark.parametrize(
    ('note', 'line'),
    [
        (
            TradeNote('buy', '상인', '치유 물약', 2, '금화 20닢', True),
            '(산 물건: 상인 에게서 치유 물약 2개. 금화 20닢을(를) 냈다)',
        ),
        (
            TradeNote('sell', '상인', '늑대 가죽', 3, '금화 6닢', True),
            '(판 물건: 상인 에게 늑대 가죽 3개. 금화 6닢을(를) 받았다)',
        ),
        (
            TradeNote('buy', '상인', '치유 물약', 2, '금화 20닢', False, 'out_of_stock'),
            '(사려던 물건: 상인 에게서 치유 물약 2개(금화 20닢). 상인에게 그만큼이 없었다)',
        ),
        (
            TradeNote('sell', '상인', '늑대 가죽', 3, '금화 6닢', False, 'unavailable'),
            '(팔려던 물건: 상인 에게 늑대 가죽 3개(금화 6닢). 상인이 거래할 수 없었다)',
        ),
    ],
)
def test_the_trade_line(note: TradeNote, line: str):
    assert describe_trade(note) == line


@pytest.mark.parametrize(
    ('note', 'line'),
    [
        (PayNote('금화 10닢', '영애', True), '(건넨 돈: 금화 10닢 → 영애)'),
        (PayNote('금화 10닢', None, False, 'target_gone'), '(건네려던 돈: 금화 10닢. 받을 사람이 없었다)'),
    ],
)
def test_the_pay_line(note: PayNote, line: str):
    assert describe_pay(note) == line


def test_the_money_held_goes_with_the_move():
    move = Move(character_name='기사', content='산다.', money='금화 10닢')

    assert describe_move(move) == '기사: 산다. [소지금: 금화 10닢]'


def request_with(*moves: Move) -> NarrationRequest:
    return NarrationRequest(round_number=1, scene='시장이다.', moves=list(moves))


def test_the_narrator_is_told_how_to_treat_money_only_when_there_is_money():
    with_money = prompt.round_text(request_with(Move(character_name='기사', content='산다.', money='금화 10닢')))
    without = prompt.round_text(request_with(Move(character_name='기사', content='산다.')))

    assert prompt.MONEY_NOTE in with_money
    assert prompt.MONEY_NOTE not in without


def test_a_text_only_declaration_is_tagged_and_explained():
    # F38: 행동 없이 글만 "붕대를 산다"면 한 일의 줄에 꼬리표가 붙고, 결과의 줄에 없는 거래는 일어나지 않았다고 알린다
    text_only = Move(character_name='도윤', content='붕대를 산다', text_only=True, money='은전 20닢')
    acted = Move(character_name='도윤', content='붕대를 산다', money='은전 20닢')

    told = prompt.round_text(request_with(text_only))
    assert '도윤: 붕대를 산다 (행동 없음: 글만)' in told
    assert prompt.TEXT_ONLY_NOTE in told
    assert prompt.DECLARED_TEXT_NOTE in told
    assert prompt.TEXT_ONLY_NOTE not in prompt.round_text(request_with(acted))
    assert '(행동 없음: 글만)' not in prompt.round_text(request_with(acted))
    # 사람이 보는 결과의 줄(기록, 가짜 서술자)에는 꼬리표가 없다
    assert '(행동 없음: 글만)' not in describe_move(text_only)


def test_a_declaration_with_text_and_another_action_is_told_the_text_is_intent():
    # F43: 행동은 "가기"인데 글이 "붕대를 산다"면, 거래는 결과의 줄에 있을 때만 일어났다고 알린다
    moved = Move(character_name='도윤', content='붕대를 산다', money='은전 20닢')
    silent = Move(character_name='도윤', content='', money='은전 20닢')

    assert prompt.DECLARED_TEXT_NOTE in prompt.round_text(request_with(moved))
    assert prompt.TEXT_ONLY_NOTE not in prompt.round_text(request_with(moved))
    assert prompt.DECLARED_TEXT_NOTE not in prompt.round_text(request_with(silent))


def test_only_a_declaration_without_an_action_is_text_only():
    def declared(content: str | None, action: dict | None) -> Declaration:
        return cast(Declaration, SimpleNamespace(content=content, action=action))

    assert moves.is_text_only(declared('붕대를 산다', None))
    assert not moves.is_text_only(declared('붕대를 산다', {'kind': 'buy'}))
    assert not moves.is_text_only(declared('', None))
    assert not moves.is_text_only(None)


@pytest.mark.parametrize(
    ('scene', 'claims'),
    [
        ('방금 전 거래를 마친 은전 스무 닢이 달그락거렸다.', True),
        ('도윤은 붕대 한 묶음을 샀다.', True),
        ('무진은 붕대를 건넸다.', True),
        ('떠돌이 상인은 붕대를 건네준 뒤, 주머니에서 은전을 꺼내어 받았다.', True),
        ('상인은 은전을 꺼내어 받았다.', True),
        ('도윤은 상인에게서 붕대를 건네받았다.', True),
        ('도윤은 붕대를 건네주려 손을 뻗었다.', False),
        ('도윤은 등대지기의 편지를 받았다.', False),
        ('도윤은 붕대를 사려고 주머니를 뒤졌다.', False),
        ('안개가 짙다.', False),
    ],
)
def test_a_finished_trade_is_found_in_the_scene(scene: str, claims: bool):
    assert trade_claims.claims_trade(scene) is claims


def test_a_trade_in_the_scene_is_unbacked_only_without_an_exchange():
    # 엔진이 바꾼 소지품이나 돈이 없을 때만 어긋난 것으로 센다(로그로만, F38)
    scene = '도윤은 붕대 한 묶음을 샀다.'
    bought = TradeNote(side='buy', merchant='무진', name='붕대', count=1, price='은전 5닢', traded=True)
    idle = Move(character_name='도윤', content='붕대를 산다', text_only=True)

    assert trade_claims.unbacked_trade([idle], scene)
    assert not trade_claims.unbacked_trade([Move(character_name='도윤', content='산다.', trade=bought)], scene)
    assert not trade_claims.unbacked_trade([idle], '안개가 짙다.')


def test_a_trade_written_for_someone_who_only_wrote_it_is_unbacked_beside_a_real_one():
    # 한 사람이 행동으로 실제로 사면 라운드에는 거래가 있다. 그래도 글로만 산다고 한 사람의 거래는 어긋난 것이다
    bought = TradeNote(side='buy', merchant='무진', name='붕대', count=1, price='은전 5닢', traded=True)
    buyer = Move(character_name='도윤', content='붕대를 산다', trade=bought)
    writer = Move(character_name='서하', content='나도 붕대를 하나 산다', text_only=True)

    faithful = '도윤은 무진에게 값을 치르고 붕대를 샀다. 서하는 좌판을 구경했다.'

    assert not trade_claims.unbacked_trade([buyer, writer], faithful)
    assert trade_claims.unbacked_trade([buyer, writer], '도윤은 붕대를 샀다. 서하도 붕대 한 묶음을 샀다.')
    # 행동이 따로 있어도(가기) 글의 사기는 엔진에 없다(F43)
    went = TravelNote(from_place='부두', to_place='시장', moved=True)
    walker = Move(character_name='서하', content='시장으로 가서 붕대를 산다', travel=went)
    assert trade_claims.unbacked_trade([buyer, walker], '시장에 닿은 서하는 붕대를 샀다.')


@pytest.mark.parametrize(
    ('scene', 'caught'),
    [
        # 이름과 마친 말이 한 문장에 있어야 한다
        ('서하는 붕대를 샀다.', True),
        ('"하나 주세요." 서하는 은전을 내밀었고, 무진은 붕대를 건넸다.', True),
        # 다른 문장의 거래, 대명사로 쓴 거래는 잡지 않는다(틀리게 잡는 것보다 놓치는 쪽을 고른다)
        ('서하는 좌판을 구경했다. 도윤은 붕대를 샀다.', False),
        ('도윤은 붕대를 샀다. 그녀도 하나 샀다.', False),
        ('서하는 붕대를 사려고 주머니를 뒤졌다.', False),
    ],
)
def test_a_trade_is_pinned_on_a_name_only_within_one_sentence(scene: str, caught: bool):
    assert trade_claims.claims_trade_by(scene, '서하') is caught


def test_only_those_who_wrote_a_trade_and_made_none_are_looked_at_by_name():
    bought = TradeNote(side='buy', merchant='무진', name='붕대', count=1, price='은전 5닢', traded=True)
    buyer = Move(character_name='도윤', content='붕대를 산다', trade=bought)
    scene = '도윤은 붕대를 샀다. 서하는 도윤이 건네준 붕대를 받아 들었다.'

    # 글에 사고팔 뜻이 없던 사람은 이름이 거래의 문장에 나와도 보지 않는다(건네받는 쪽일 수 있다)
    assert not trade_claims.unbacked_trade([buyer, Move(character_name='서하', content='둑길을 살핀다')], scene)
    assert not trade_claims.unbacked_trade([buyer, Move(character_name='서하', content=None)], scene)
    # 글에 뜻이 있었고 엔진의 결과에 없으면 본다
    wanted = Move(character_name='서하', content='붕대를 건네받아 값을 치른다')
    assert trade_claims.unbacked_trade([buyer, wanted], scene)


def labels_with(name: str = '금화', unit: str = '닢') -> Labels:
    return Labels(currency_name=name, currency_unit=unit)


def event(type_: EventType, payload: dict) -> TableEvent:
    return TableEvent(type=type_, payload=payload)


@pytest.mark.parametrize(
    ('payload', 'text'),
    [
        ({'side': 'buy', 'traded': True}, '기사 · 상인: 치유 물약 2개 삼 (금화 1,200닢)'),
        ({'side': 'sell', 'traded': False}, '기사 · 상인: 치유 물약 2개 팖 (금화 1,200닢) (하지 못함)'),
    ],
)
def test_a_trade_is_written_in_the_currency(payload: dict, text: str):
    trade = {'character_name': '기사', 'npc_name': '상인', 'name': '치유 물약', 'count': 2, 'price': 1200, **payload}

    assert text in render_event(event(EventType.ITEM_TRADED, trade), labels_with())


def test_a_payment_is_written_in_the_currency():
    paid = {'character_name': '기사', 'amount': 10, 'paid': True, 'target': {'character_name': '약사'}}

    assert '기사 → 약사: 금화 10닢' in render_event(event(EventType.MONEY_PAID, paid), labels_with())
    assert '기사 → 약사: 10' in render_event(event(EventType.MONEY_PAID, paid), Labels())
