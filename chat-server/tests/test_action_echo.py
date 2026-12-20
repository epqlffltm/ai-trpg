# chat-server/tests/test_action_echo.py

"""
답의 맨 앞에 모델이 흉내 낸 행동 표시([행동])를 떼는 것(F29)과 형식의 지시(F25)를 검증한다.

보는 것.
  - 조각으로 나뉘어 와도 맨 앞의 표시만 떼고, 그 줄의 나머지와 뒤의 글은 남긴다. 표시 뒤의 빈칸·줄바꿈도 뗀다
  - 맨 앞이 아니거나 표시가 아니면(비슷한 대괄호 포함) 그대로다
  - API: 흘린 delta 와 저장한 답 모두 표시가 없다. 표정의 표식 뒤에 온 표시도 뗀다
  - 이어서 출력은 떼지 않는다
  - 카드의 지킬 것에 대사·지문의 형식과 표시를 쓰지 말라는 지시가 있다
DB 를 쓰는 테스트는 실제 DB(chat_test)에서 돈다. asset 서버, 결제 서버, 모델은 가짜다.
"""

import uuid

import pytest
from fastapi import FastAPI
from httpx import AsyncClient
from server_core.testing.tokens import SigningKey
from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.conversations.models import Message
from app.main import API_PREFIX
from app.turns.echo import EchoHead, strip_echo
from app.turns.prompt import ACTION_PREFIX, RULES
from tests.assets import FakeAsset
from tests.test_expressions_api import WORLD, answering, finished, read, say, start
from tests.turns import bearer, parse_sse


def streamed(pieces: list[str]) -> str:
    """조각들을 차례로 흘려 넣고 내보낸 글을 잇는다."""
    head = EchoHead()
    return ''.join(head.feed(piece) for piece in pieces) + head.release()


def test_the_mark_at_the_front_is_removed_even_when_split():
    assert streamed(['[행', '동]', ' *문을 연다*', '\n"들어와."']) == '*문을 연다*\n"들어와."'
    assert streamed(['  ', '[행동]', '\n', '\n', '안녕.']) == '안녕.'


def test_text_without_the_mark_is_left_alone():
    assert strip_echo('*웃는다* "안녕."') == '*웃는다* "안녕."'
    assert strip_echo('[대사] 안녕.') == '[대사] 안녕.'
    assert strip_echo('[행') == '[행'
    assert strip_echo('안녕. [행동] 은 가운데') == '안녕. [행동] 은 가운데'


def test_a_reply_that_is_only_the_mark_becomes_empty():
    assert strip_echo(ACTION_PREFIX) == ''
    assert strip_echo(f' {ACTION_PREFIX} \n') == ''


def test_the_rules_ask_for_the_format_and_forbid_the_mark():
    rules = '\n'.join(RULES)
    assert '큰따옴표' in rules
    assert '*…*' in rules
    assert f'{ACTION_PREFIX} 는 사용자의 행동에만 붙는 표시다' in rules


@pytest.fixture
def mine(signing_key: SigningKey) -> dict[str, str]:
    return bearer(signing_key)


@pytest.mark.usefixtures('clean_tables')
async def test_the_mark_never_reaches_the_screen_or_the_record(
    client: AsyncClient, app: FastAPI, session: AsyncSession, asset: FakeAsset, mine: dict
):
    conversation = await start(client, session, asset, mine, None)
    answering(app, ['[행동', '] *창밖을 본다*', '\n', '"비가 오네요."'])

    events = await say(client, app, mine, conversation)

    text = ''.join(data['text'] for name, data in events if name == 'delta')
    assert text == '*창밖을 본다*\n"비가 오네요."'
    assert events[-1][1]['message']['content'] == text
    assert (await read(client, mine, conversation))['messages'][-1]['content'] == text


@pytest.mark.usefixtures('clean_tables')
async def test_the_mark_after_the_expression_is_removed_too(
    client: AsyncClient, app: FastAPI, session: AsyncSession, asset: FakeAsset, mine: dict
):
    conversation = await start(client, session, asset, mine, WORLD)
    answering(app, ['<expression>웃음</expression>\n', '[행동] *손을 흔든다*'])

    events = await say(client, app, mine, conversation)

    done = events[-1][1]['message']
    assert (done['content'], done['expression']) == ('*손을 흔든다*', '웃음')


@pytest.mark.usefixtures('clean_tables')
async def test_continuing_does_not_strip(
    client: AsyncClient, app: FastAPI, session: AsyncSession, asset: FakeAsset, mine: dict
):
    conversation = await start(client, session, asset, mine, None)
    answering(app, ['그만'])
    reply = (await say(client, app, mine, conversation))[-1][1]['message']
    await session.execute(update(Message).where(Message.id == uuid.UUID(reply['id'])).values(status='partial'))
    await session.commit()
    answering(app, ['[행동] 해요.'])

    response = await client.post(f'{API_PREFIX}/messages/{reply["id"]}/continue', headers=mine)
    await finished(app)

    deltas = ''.join(data['text'] for name, data in parse_sse(response.text) if name == 'delta')
    assert deltas == '[행동] 해요.'
