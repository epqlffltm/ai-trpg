# story-server/tests/test_image_codes_api.py

"""
세계관의 그림 목록(이미지 코드, F28, conversation_core/images.py)을 세션에서 쓰는 것을 검증한다.
실제 DB(story_test)에서 돈다. asset 서버, 결제 서버, 모델은 가짜다.

보는 것.
  - 카드에 auto 인 그림만 [그림] 으로 간다
  - 답의 조각의 {img:…} 는 이 판의 코드나 이름이면 코드로 남고, 모르는 것은 지운다. 그림만 있던 조각이 비면 빠진다
  - 세션의 view 에 그림 목록(코드, 이름, 그림)이 실린다
"""

import asyncio

import pytest
from fastapi import FastAPI, status
from httpx import AsyncClient
from server_core.testing.tokens import SigningKey
from sqlalchemy.ext.asyncio import AsyncSession

from tests.assets import FakeAsset
from tests.billing import FakeBillingServer
from tests.models import FakeRouter
from tests.turns import CONVERSATIONS_URL, ME, PRICE_CODE, bearer, parse_sse, start_with_luna, turn_on_luna

pytestmark = pytest.mark.usefixtures('clean_tables')
SMILE = '00000000-0000-4000-8000-0000000000a1'
IMAGES = {
    'images': [
        {'code': 'ab2cd', 'name': 'face/smile', 'description': '웃는 미나', 'image_id': SMILE, 'mode': 'auto'},
        {'code': 'zz9yy', 'description': '비밀', 'image_id': SMILE, 'mode': 'manual'},
    ]
}


@pytest.fixture
def mine(signing_key: SigningKey) -> dict[str, str]:
    return bearer(signing_key)


@pytest.fixture
def router(app: FastAPI) -> FakeRouter:
    fake = FakeRouter()
    app.state.model_router = fake
    return fake


@pytest.fixture(autouse=True)
async def ready(clean_tables: None, session: AsyncSession, app: FastAPI) -> None:
    server = FakeBillingServer(balances={ME: 100})
    server.prices[PRICE_CODE] = 1
    app.state.billing = server.billing(server.make_client())
    await turn_on_luna(session)


async def test_images_go_to_the_card_the_answer_and_the_view(
    app: FastAPI, client: AsyncClient, asset: FakeAsset, mine: dict, router: FakeRouter
):
    conversation = await start_with_luna(client, asset, mine, IMAGES)
    router.provider.pieces = ['@narration: {img:nope}\n', '@mina: {img:FACE/smile} 안녕.\n']

    response = await client.post(
        f'{CONVERSATIONS_URL}/{conversation["id"]}/messages', json={'content': '안녕'}, headers=mine
    )
    await asyncio.gather(*list(app.state.turns))

    assert response.status_code == status.HTTP_200_OK
    card = router.provider.calls[-1][0][0].content
    assert '{img:ab2cd} 웃는 미나' in card
    assert 'zz9yy' not in card
    done = parse_sse(response.text)[-1][1]['message']
    assert [(segment['speaker'], segment['text']) for segment in done['segments']] == [('mina', '{img:ab2cd} 안녕.')]
    view = (await client.get(f'{CONVERSATIONS_URL}/{conversation["id"]}', headers=mine)).json()['view']
    assert view['images'] == [
        {'code': 'ab2cd', 'name': 'face/smile', 'image_id': SMILE},
        {'code': 'zz9yy', 'name': '', 'image_id': SMILE},
    ]
