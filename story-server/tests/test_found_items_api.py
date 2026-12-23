# story-server/tests/test_found_items_api.py

"""
즉흥 물건(F27)의 API 를 검증한다. 실제 DB(story_test)에서 돈다. asset 서버, 결제 서버, 모델은 가짜다.

보는 것.
  - 카드에 즉흥 물건의 지시가 들어간다(판이 허용하고 자리가 있을 때). 허용하지 않으면 없다
  - 모델이 <changes> 에 found 줄을 쓰면 답에 제안(offered)이 붙는다. 본문과 조각에는 섞이지 않는다
  - 판의 물건과 같은 이름, 쓸 수 없는 이름은 제안으로 붙지 않는다
  - found 를 빼먹은 줄도 제안으로 붙는다(F41). 본문 없이 제안만 온 답은 서버의 한 줄 서술로 살리고 값을 받지 않는다(F42)
  - [넣기]면 소지품에 found:이름 이 하나 늘고 다음 차례의 상태에 이어진다. [두기]면 그대로다. 두 번 고르지 못한다
  - 가지의 끝이 아닌 답에서는 고르지 못한다(not_latest). 자리가 차면 막는다(found_full)
  - 버리면 하나 준다. 판의 물건이나 없는 물건은 버리지 못한다
  - 즉흥 물건을 건넬 수 있다(호감도는 그대로다)
"""

import asyncio

import pytest
from fastapi import FastAPI, status
from httpx import AsyncClient
from server_core.testing.tokens import SigningKey
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversations.models import MessageState
from app.engine.found import FOUND_LIMIT
from app.main import API_PREFIX
from tests.assets import FakeAsset
from tests.billing import FakeBillingServer
from tests.models import FakeRouter
from tests.turns import CONVERSATIONS_URL, ME, PRICE_CODE, bearer, parse_sse, start_with_luna, turn_on_luna

pytestmark = pytest.mark.usefixtures('clean_tables')

MESSAGES_URL = f'{API_PREFIX}/messages'
ITEMS = {'items': [{'id': 'rusty_key', 'name': '녹슨 열쇠'}]}
PICKED = ['@narration: 시계를 집었다.\n', '@mina: 그거 예쁘네.\n<changes>\nfound 낡은 회중시계 | 탁자 위에서\n']


@pytest.fixture
def mine(signing_key: SigningKey) -> dict[str, str]:
    return bearer(signing_key)


@pytest.fixture
def router(app: FastAPI) -> FakeRouter:
    fake = FakeRouter()
    app.state.model_router = fake
    return fake


@pytest.fixture
def billing(app: FastAPI) -> FakeBillingServer:
    server = FakeBillingServer(balances={ME: 1000})
    server.prices[PRICE_CODE] = 1
    app.state.billing = server.billing(server.make_client())
    return server


@pytest.fixture(autouse=True)
async def model_on(clean_tables: None, session: AsyncSession, billing: FakeBillingServer) -> None:
    await turn_on_luna(session)


async def say(
    app: FastAPI, client: AsyncClient, headers: dict, conversation: dict, router: FakeRouter, pieces: list[str]
):
    router.provider.pieces = pieces
    response = await client.post(
        f'{CONVERSATIONS_URL}/{conversation["id"]}/messages', json={'content': '시계를 집는다.'}, headers=headers
    )
    assert response.status_code == status.HTTP_200_OK, response.text
    await asyncio.gather(*list(app.state.turns))
    return parse_sse(response.text)[-1][1]['message']


async def decide(client: AsyncClient, headers: dict, message: dict, take: bool):
    return await client.post(f'{MESSAGES_URL}/{message["id"]}/found-item', json={'take': take}, headers=headers)


async def read(client: AsyncClient, headers: dict, conversation: dict) -> dict:
    return (await client.get(f'{CONVERSATIONS_URL}/{conversation["id"]}', headers=headers)).json()


async def test_the_card_asks_for_found_items_only_when_allowed(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter
):
    allowed = await start_with_luna(client, asset, mine, ITEMS)
    closed = await start_with_luna(client, asset, mine, {**ITEMS, 'found_items_allowed': False})

    await say(app, client, mine, allowed, router, ['@mina: 응.'])
    card_allowed = router.provider.calls[-1][0][0].content
    await say(app, client, mine, closed, router, ['@mina: 응.'])
    card_closed = router.provider.calls[-1][0][0].content

    assert '[즉흥 물건]' in card_allowed
    assert '[즉흥 물건]' not in card_closed


async def test_a_proposal_is_offered_then_taken_into_the_items(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter
):
    conversation = await start_with_luna(client, asset, mine, ITEMS)
    answer = await say(app, client, mine, conversation, router, PICKED)

    assert answer['found_item'] == {'name': '낡은 회중시계', 'note': '탁자 위에서', 'status': 'offered'}
    assert '<changes>' not in answer['content']
    assert [segment['text'] for segment in answer['segments']] == ['시계를 집었다.', '그거 예쁘네.']

    taken = await decide(client, mine, answer, True)
    again = await decide(client, mine, answer, False)

    assert taken.status_code == status.HTTP_200_OK, taken.text
    assert taken.json()['found_item']['status'] == 'taken'
    assert taken.json()['state']['items'] == {'found:낡은 회중시계': 1}
    assert (again.status_code, again.json()['code']) == (status.HTTP_409_CONFLICT, 'found_not_offered')
    read_back = await read(client, mine, conversation)
    assert read_back['state']['items'] == {'found:낡은 회중시계': 1}
    assert read_back['messages'][-1]['found_item']['status'] == 'taken'

    await say(app, client, mine, conversation, router, ['@mina: 시간이 맞네.'])
    assert '낡은 회중시계' in router.provider.calls[-1][0][0].content


async def test_leaving_changes_nothing(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter
):
    conversation = await start_with_luna(client, asset, mine, ITEMS)
    answer = await say(app, client, mine, conversation, router, PICKED)

    left = await decide(client, mine, answer, False)

    assert (left.json()['found_item']['status'], left.json()['state']['items']) == ('left', {})


async def test_a_proposal_without_the_keyword_is_offered(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter
):
    # 작은 모델은 found 를 빼먹는다(F41). | 가 있는 줄은 즉흥 물건으로 읽는다
    conversation = await start_with_luna(client, asset, mine, ITEMS)

    picked = ['@narration: 돌을 줍는다.\n<changes>\n조약돌 | 바닥 틈새\n']
    answer = await say(app, client, mine, conversation, router, picked)

    assert answer['found_item'] == {'name': '조약돌', 'note': '바닥 틈새', 'status': 'offered'}


async def test_a_proposal_without_a_body_is_kept_with_a_server_line_and_free(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter, billing: FakeBillingServer
):
    # VM 의 실제 답(F42): 본문 없이 표식과 found 를 빼먹은 줄만 왔다.
    # 서버가 한 줄 서술을 붙여 제안을 살리고 값은 받지 않는다
    conversation = await start_with_luna(client, asset, mine, ITEMS)

    answer = await say(app, client, mine, conversation, router, ['<changes>\n조약돌 | 바닥 틈새'])

    assert [segment['text'] for segment in answer['segments']] == ['당신은 조약돌 하나를 집어 든다.']
    assert answer['found_item'] == {'name': '조약돌', 'note': '바닥 틈새', 'status': 'offered'}
    assert billing.balance(ME) == 1000
    taken = await decide(client, mine, answer, True)
    assert taken.json()['state']['items'] == {'found:조약돌': 1}


async def test_a_body_less_answer_with_a_bad_proposal_stays_empty(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter, billing: FakeBillingServer
):
    # 받을 수 없는 제안(판의 물건과 같은 이름)이면 살리지 않고 빈 답 그대로다
    conversation = await start_with_luna(client, asset, mine, ITEMS)
    router.provider.pieces = ['<changes>\nfound 녹슨 열쇠\n']

    response = await client.post(
        f'{CONVERSATIONS_URL}/{conversation["id"]}/messages', json={'content': '열쇠를 줍는다.'}, headers=mine
    )
    await asyncio.gather(*list(app.state.turns))

    assert parse_sse(response.text)[-1] == ('failed', {'code': 'empty'})
    assert billing.balance(ME) == 1000


@pytest.mark.parametrize('line', ['found 녹슨 열쇠', 'found <b>시계</b>', 'found ' + '가' * 30])
async def test_a_bad_proposal_is_not_offered(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter, line: str
):
    conversation = await start_with_luna(client, asset, mine, ITEMS)

    answer = await say(app, client, mine, conversation, router, [f'@mina: 응.\n<changes>\n{line}\n'])

    assert answer['found_item'] is None


async def test_an_older_answer_cannot_be_decided(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter
):
    conversation = await start_with_luna(client, asset, mine, ITEMS)
    answer = await say(app, client, mine, conversation, router, PICKED)
    await say(app, client, mine, conversation, router, ['@mina: 그다음.'])

    response = await decide(client, mine, answer, True)

    assert (response.status_code, response.json()['code']) == (status.HTTP_409_CONFLICT, 'not_latest')


async def test_a_full_bag_refuses(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter, session: AsyncSession
):
    conversation = await start_with_luna(client, asset, mine, ITEMS)
    answer = await say(app, client, mine, conversation, router, PICKED)
    first = await read(client, mine, conversation)
    full = {**first['state'], 'items': {'found:조약돌': FOUND_LIMIT}}
    session.add(MessageState(message_id=first['messages'][0]['id'], state=full | {'gifts': [], 'seen': []}))
    await session.commit()

    response = await decide(client, mine, answer, True)

    assert (response.status_code, response.json()['code']) == (status.HTTP_422_UNPROCESSABLE_CONTENT, 'found_full')


async def test_dropping_and_giving_found_items(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter
):
    conversation = await start_with_luna(
        client, asset, mine, {**ITEMS, 'start_items': [{'item': 'rusty_key', 'count': 1}]}
    )
    answer = await say(app, client, mine, conversation, router, PICKED)
    await decide(client, mine, answer, True)
    drop_url = f'{CONVERSATIONS_URL}/{conversation["id"]}/found-items/drop'

    world_item = await client.post(drop_url, json={'item': 'rusty_key'}, headers=mine)
    missing = await client.post(drop_url, json={'item': 'found:없음'}, headers=mine)
    assert world_item.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT
    assert (missing.status_code, missing.json()['code']) == (status.HTTP_422_UNPROCESSABLE_CONTENT, 'not_held')

    router.provider.pieces = ['@mina: 고마워.']
    given = await client.post(
        f'{CONVERSATIONS_URL}/{conversation["id"]}/actions',
        json={'kind': 'give', 'cast': 'mina', 'item': 'found:낡은 회중시계'},
        headers=mine,
    )
    await asyncio.gather(*list(app.state.turns))
    turn = parse_sse(given.text)[0][1]
    assert turn['user_message']['content'] == '미나에게 낡은 회중시계을(를) 건넸다.'
    assert turn['state']['items'] == {'rusty_key': 1}

    answer = await say(app, client, mine, conversation, router, PICKED)
    await decide(client, mine, answer, True)
    dropped = await client.post(drop_url, json={'item': 'found:낡은 회중시계'}, headers=mine)
    assert (dropped.status_code, dropped.json()['items']) == (status.HTTP_200_OK, {'rusty_key': 1})
    assert (await read(client, mine, conversation))['state']['items'] == {'rusty_key': 1}


async def test_a_found_item_takes_a_picture_and_loses_it_when_gone(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter
):
    conversation = await start_with_luna(client, asset, mine, ITEMS)
    answer = await say(app, client, mine, conversation, router, PICKED)
    await decide(client, mine, answer, True)
    url = f'{CONVERSATIONS_URL}/{conversation["id"]}/found-items'
    picture = '00000000-0000-4000-8000-0000000000c1'

    pictured = await client.post(
        f'{url}/picture', json={'item': 'found:낡은 회중시계', 'image_id': picture}, headers=mine
    )
    missing = await client.post(f'{url}/picture', json={'item': 'found:없음', 'image_id': picture}, headers=mine)

    assert pictured.json()['found_images'] == {'found:낡은 회중시계': picture}
    assert (missing.status_code, missing.json()['code']) == (status.HTTP_422_UNPROCESSABLE_CONTENT, 'not_held')
    assert (await read(client, mine, conversation))['state']['found_images'] == {'found:낡은 회중시계': picture}

    dropped = await client.post(f'{url}/drop', json={'item': 'found:낡은 회중시계'}, headers=mine)
    assert (dropped.json()['items'], dropped.json()['found_images']) == ({}, {})
