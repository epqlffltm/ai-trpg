# chat-server/tests/test_image_codes_api.py

"""
캐릭터의 그림 목록(이미지 코드, F28, conversation_core/images.py)을 대화에서 쓰는 것을 검증한다.
실제 DB(chat_test)에서 돈다. asset 서버, 결제 서버, 모델은 가짜다.

보는 것.
  - 카드에 auto 인 그림만 [그림] 으로 간다. 목록이 없으면 블록이 없다
  - 답의 {img:…} 는 이 캐릭터의 코드나 이름이면 코드로 남고, 모르는 것과 주소는 저장할 때 지운다
"""

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from server_core.testing.tokens import SigningKey
from sqlalchemy.ext.asyncio import AsyncSession

from tests.assets import FakeAsset
from tests.test_expressions_api import answering, read, say, start
from tests.turns import bearer

IMAGES = {
    'images': [
        {
            'code': 'ab2cd',
            'name': 'face/smile',
            'description': '웃는 얼굴',
            'image_id': '00000000-0000-4000-8000-0000000000a1',
            'mode': 'auto',
        },
        {
            'code': 'zz9yy',
            'name': '',
            'description': '비밀',
            'image_id': '00000000-0000-4000-8000-0000000000a2',
            'mode': 'manual',
        },
    ]
}


@pytest.fixture
def mine(signing_key: SigningKey) -> dict[str, str]:
    return bearer(signing_key)


@pytest.mark.usefixtures('clean_tables')
async def test_the_card_lists_auto_images_and_the_answer_keeps_known_codes(
    client: AsyncClient, app: FastAPI, session: AsyncSession, asset: FakeAsset, mine: dict
):
    conversation = await start(client, session, asset, mine, IMAGES)
    router = answering(app, ['{img:FACE/SMILE} 반가워요. ', '{img:nope}{img:https://x.y/a.png}', '{img:zz9yy}'])

    events = await say(client, app, mine, conversation)

    card = router.provider.calls[-1][0][0].content
    assert '{img:ab2cd} 웃는 얼굴' in card
    assert 'zz9yy' not in card
    saved = events[-1][1]['message']['content']
    assert saved == '{img:ab2cd} 반가워요. {img:zz9yy}'
    assert (await read(client, mine, conversation))['messages'][-1]['content'] == saved


@pytest.mark.usefixtures('clean_tables')
async def test_without_images_there_is_no_block_and_tokens_go(
    client: AsyncClient, app: FastAPI, session: AsyncSession, asset: FakeAsset, mine: dict
):
    conversation = await start(client, session, asset, mine, None)
    router = answering(app, ['{img:ab2cd}안녕.'])

    events = await say(client, app, mine, conversation)

    assert '[그림]' not in router.provider.calls[-1][0][0].content
    assert events[-1][1]['message']['content'] == '안녕.'
