# asset-server/tests/test_found_items_allowed.py

"""
세계관의 즉흥 물건 허용(found_items_allowed, F27)을 검증한다. 실제 DB(asset_test)에서 돈다.

보는 것.
  - 처음에는 허용한다. 만들 때와 고칠 때 켜고 끈다. null 로 비우지 못한다
  - 게시하면 판의 문서에 굳는다(형식 11)
  - 옛 형식의 판 문서(10 까지)는 허용한 것으로 읽는다
"""

import pytest
from fastapi import status
from httpx import AsyncClient
from server_core.testing.tokens import SigningKey

from app.worlds.documents import DOCUMENT_FORMAT, WorldDocument
from tests.worlds import OWNER, WORLDS_URL, bearer, character, create_world, full_world, publish

pytestmark = pytest.mark.usefixtures('clean_tables')


@pytest.fixture
def owner(signing_key: SigningKey) -> dict:
    return bearer(signing_key, OWNER)


async def test_a_world_allows_found_items_until_turned_off(client: AsyncClient, owner: dict):
    world = await create_world(client, owner, {'name': '여름 학원', 'genre': 'romance'})
    url = f'{WORLDS_URL}/{world["id"]}'

    turned_off = await client.patch(url, json={'found_items_allowed': False}, headers=owner)
    untouched = await client.patch(url, json={'name': '겨울 학원'}, headers=owner)
    cleared = await client.patch(url, json={'found_items_allowed': None}, headers=owner)

    assert world['found_items_allowed'] is True
    assert turned_off.json()['found_items_allowed'] is False
    assert untouched.json()['found_items_allowed'] is False
    assert cleared.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


async def test_publishing_freezes_the_found_items_permission(client: AsyncClient, owner: dict):
    ari, beo = await character(client, owner, '아리'), await character(client, owner, '버')
    world = await create_world(client, owner, {**full_world(ari['id'], beo['id']), 'found_items_allowed': False})

    response = await publish(client, owner, world)

    assert response.status_code == status.HTTP_201_CREATED, response.text
    document = response.json()['document']
    assert (document['format'], document['found_items_allowed']) == (DOCUMENT_FORMAT, False)


def test_an_old_world_document_allows_found_items():
    fields = WorldDocument.model_fields
    assert fields['found_items_allowed'].default is True
