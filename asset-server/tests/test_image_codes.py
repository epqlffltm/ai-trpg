# asset-server/tests/test_image_codes.py

"""
작품의 그림 목록(이미지 코드, app/image_codes.py, F28)을 검증한다. API 테스트는 실제 DB(asset_test)에서 돈다.

보는 것.
  - 코드가 없는 줄에 겹치지 않는 코드를 짓는다. 보낸 코드는 그대로 둔다
  - 코드나 이름이 겹치거나, 이름이 다른 줄의 코드와 같거나, 모양이 틀리면 거부한다
  - 캐릭터와 세계관에 만들 때와 고칠 때 넣는다. 내 그림이 아니면 막는다
  - 게시하면 판의 문서에 굳는다(캐릭터 형식 13, 세계관 형식 12)
"""

import re
import uuid

import pytest
from fastapi import status
from httpx import AsyncClient
from pydantic import BaseModel, ValidationError
from server_core.testing.tokens import SigningKey
from sqlalchemy.ext.asyncio import AsyncSession

from app.characters.documents import DOCUMENT_FORMAT as CHARACTER_FORMAT
from app.image_codes import CODE_PATTERN, CodedImage, CodedImages
from app.worlds.documents import DOCUMENT_FORMAT as WORLD_FORMAT
from tests.images import own_image
from tests.worlds import CHARACTERS_URL, OWNER, bearer, character, create_world, full_world, publish

pytestmark = pytest.mark.usefixtures('clean_tables')
PICTURE = str(uuid.uuid4())


class Holder(BaseModel):
    """그림 목록 칸 하나를 검사하는 틀(캐릭터와 세계관의 칸과 같은 모양)."""

    images: CodedImages


def validate(rows: list[dict]) -> list[CodedImage]:
    return Holder.model_validate({'images': rows}).images


@pytest.fixture
def owner(signing_key: SigningKey) -> dict:
    return bearer(signing_key, OWNER)


def test_codes_are_made_for_rows_without_one():
    rows = validate(
        [{'image_id': PICTURE, 'description': '웃는 얼굴'}, {'image_id': PICTURE, 'code': 'abcde', 'name': 'SA/E3'}]
    )

    assert re.fullmatch(CODE_PATTERN, rows[0].code or '')
    assert (rows[1].code, rows[1].name, rows[0].mode) == ('abcde', 'SA/E3', 'auto')
    assert rows[0].code != 'abcde'


@pytest.mark.parametrize(
    'rows',
    [
        [{'image_id': PICTURE, 'code': 'abcde'}, {'image_id': PICTURE, 'code': 'abcde'}],
        [{'image_id': PICTURE, 'name': 'map'}, {'image_id': PICTURE, 'name': 'MAP'}],
        [{'image_id': PICTURE, 'code': 'abcde'}, {'image_id': PICTURE, 'name': 'ABCDE'}],
        [{'image_id': PICTURE, 'code': 'ABCDE'}],
        [{'image_id': PICTURE, 'name': '이름 띄어쓰기'}],
        [{'image_id': PICTURE, 'mode': 'random'}],
        [{'image_id': PICTURE, 'url': 'https://example.com/a.png'}],
    ],
)
def test_bad_rows_are_refused(rows: list[dict]):
    with pytest.raises(ValidationError):
        validate(rows)


async def test_a_character_keeps_its_images_and_publishes_them(client: AsyncClient, owner: dict, session: AsyncSession):
    picture = await own_image(session, OWNER)
    made = await character(client, owner, published=False, images=[{'image_id': picture, 'description': '미소'}])
    code = made['images'][0]['code']

    renamed = await client.patch(
        f'{CHARACTERS_URL}/{made["id"]}',
        json={'images': [{'image_id': picture, 'code': code, 'name': 'face/smile', 'mode': 'manual'}]},
        headers=owner,
    )
    published = await client.post(f'{CHARACTERS_URL}/{made["id"]}/versions', json={}, headers=owner)

    assert renamed.json()['images'][0] == {
        'code': code,
        'name': 'face/smile',
        'description': '',
        'image_id': picture,
        'mode': 'manual',
    }
    document = published.json()['document']
    assert (document['format'], document['images'][0]['code']) == (CHARACTER_FORMAT, code)


async def test_someone_elses_picture_is_refused(client: AsyncClient, owner: dict, session: AsyncSession):
    theirs = await own_image(session, uuid.uuid4())

    response = await client.post(
        CHARACTERS_URL,
        json={'genre': 'romance', 'name': '아리', 'images': [{'image_id': theirs}]},
        headers=owner,
    )

    assert response.status_code != status.HTTP_201_CREATED


async def test_a_world_publishes_its_images(client: AsyncClient, owner: dict, session: AsyncSession):
    ari, beo = await character(client, owner, '아리'), await character(client, owner, '버')
    picture = await own_image(session, OWNER)
    world = await create_world(
        client, owner, {**full_world(ari['id'], beo['id']), 'images': [{'image_id': picture, 'name': 'MAP/A1'}]}
    )

    response = await publish(client, owner, world)

    assert response.status_code == status.HTTP_201_CREATED, response.text
    document = response.json()['document']
    assert (document['format'], document['images'][0]['name']) == (WORLD_FORMAT, 'MAP/A1')
    assert world['images'][0]['code'] == document['images'][0]['code']
