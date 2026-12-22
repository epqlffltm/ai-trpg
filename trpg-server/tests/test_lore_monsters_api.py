# trpg-server/tests/test_lore_monsters_api.py

"""
로어북의 몬스터 항목(F9)을 검증한다. 몬스터 도감을 로어북에 합쳤다.

로어북과 항목에 공통인 규칙은 로어북의 테스트가 이미 검증한다. 여기서는 몬스터 항목만의 것을 본다.
  - 몬스터 항목은 타입(monster_kind)과 네임드인지(unique)를 더 갖는다. 타입을 적지 않으면 기타다.
  - 다른 종류의 항목은 두 칸을 갖지 않는다. 만들 때 적으면 거부하고, 고쳐서 종류가 바뀌면 서버가 비운다.
  - DB 도 두 칸이 몬스터 항목에만 있게 막는다.
  - 도감의 주소는 없어졌다.
"""

import uuid

import pytest
from fastapi import status
from httpx import AsyncClient
from server_core.testing.tokens import SigningKey, make_access_claims, make_token
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.assets.lorebooks.schemas import LorebookCreate
from app.assets.models import AssetType, Lorebook, LoreEntry
from app.assets.service import build_asset
from app.engine.monster_kinds import MonsterKind
from app.main import API_PREFIX

pytestmark = pytest.mark.usefixtures('clean_tables')

LOREBOOKS_URL = f'{API_PREFIX}/lorebooks'
ME = uuid.UUID('11111111-2222-4333-8444-555555555555')


@pytest.fixture
def my_headers(signing_key: SigningKey) -> dict[str, str]:
    """내 토큰이 실린 머리말."""
    token = make_token(signing_key, make_access_claims(sub=str(ME)))
    return {'Authorization': f'Bearer {token}'}


@pytest.fixture
async def entries_url(client: AsyncClient, my_headers: dict[str, str]) -> str:
    """내 로어북 하나의 항목 주소."""
    response = await client.post(LOREBOOKS_URL, json={'title': '지하 수로의 것들'}, headers=my_headers)
    assert response.status_code == status.HTTP_201_CREATED, response.text
    return f'{LOREBOOKS_URL}/{response.json()["id"]}/entries'


async def add(client: AsyncClient, headers: dict[str, str], url: str, **body) -> dict:
    """항목 하나를 더하고 응답의 본문을 돌려준다."""
    response = await client.post(url, json=body, headers=headers)
    assert response.status_code == status.HTTP_201_CREATED, response.text
    return response.json()


async def test_a_monster_entry_without_a_kind_is_other(client: AsyncClient, my_headers: dict, entries_url: str):
    rat = await add(client, my_headers, entries_url, name='수로 쥐', kind='monster')

    assert (rat['kind'], rat['monster_kind'], rat['unique']) == ('monster', 'other', False)


@pytest.mark.parametrize('monster_kind', list(MonsterKind))
async def test_a_monster_entry_keeps_its_kind(
    client: AsyncClient, my_headers: dict, entries_url: str, monster_kind: MonsterKind
):
    monster = await add(client, my_headers, entries_url, name='몬스터', kind='monster', monster_kind=monster_kind)

    assert monster['monster_kind'] == monster_kind


async def test_a_named_monster_is_unique(client: AsyncClient, my_headers: dict, entries_url: str):
    king = await add(client, my_headers, entries_url, name='늪의 왕', kind='monster', unique=True)

    listed = (await client.get(entries_url, headers=my_headers)).json()

    assert king['unique'] is True
    assert [(entry['name'], entry['unique']) for entry in listed] == [('늪의 왕', True)]


async def test_other_entries_have_no_monster_fields(client: AsyncClient, my_headers: dict, entries_url: str):
    harbor = await add(client, my_headers, entries_url, name='항구', kind='place')

    assert (harbor['monster_kind'], harbor['unique']) == (None, False)


@pytest.mark.parametrize('extra', [{'monster_kind': 'beast'}, {'unique': True}])
async def test_monster_fields_on_another_kind_are_refused(
    client: AsyncClient, my_headers: dict, entries_url: str, extra: dict
):
    response = await client.post(entries_url, json={'name': '항구', 'kind': 'place', **extra}, headers=my_headers)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


async def test_an_unknown_monster_kind_is_refused(client: AsyncClient, my_headers: dict, entries_url: str):
    body = {'name': '용', 'kind': 'monster', 'monster_kind': 'dragon'}

    response = await client.post(entries_url, json=body, headers=my_headers)

    assert response.status_code == status.HTTP_422_UNPROCESSABLE_CONTENT


async def test_changing_the_kind_away_from_monster_clears_the_fields(
    client: AsyncClient, my_headers: dict, entries_url: str
):
    king = await add(
        client, my_headers, entries_url, name='늪의 왕', kind='monster', monster_kind='humanoid', unique=True
    )

    response = await client.patch(f'{entries_url}/{king["id"]}', json={'kind': 'person'}, headers=my_headers)

    assert response.status_code == status.HTTP_200_OK, response.text
    assert (response.json()['kind'], response.json()['monster_kind'], response.json()['unique']) == (
        'person',
        None,
        False,
    )


async def test_making_an_entry_a_monster_gives_it_the_other_kind(
    client: AsyncClient, my_headers: dict, entries_url: str
):
    wolf = await add(client, my_headers, entries_url, name='늑대', kind='species')

    response = await client.patch(f'{entries_url}/{wolf["id"]}', json={'kind': 'monster'}, headers=my_headers)

    assert (response.json()['monster_kind'], response.json()['unique']) == ('other', False)


async def test_the_monster_fields_can_be_changed(client: AsyncClient, my_headers: dict, entries_url: str):
    rat = await add(client, my_headers, entries_url, name='수로 쥐', kind='monster')

    response = await client.patch(
        f'{entries_url}/{rat["id"]}', json={'monster_kind': 'beast', 'unique': True}, headers=my_headers
    )

    assert (response.json()['monster_kind'], response.json()['unique']) == ('beast', True)


@pytest.mark.parametrize('method', ['get', 'post'])
async def test_the_bestiary_addresses_are_gone(client: AsyncClient, my_headers: dict, method: str):
    response = await client.request(method, f'{API_PREFIX}/bestiaries', headers=my_headers)

    assert response.status_code in {status.HTTP_404_NOT_FOUND, status.HTTP_405_METHOD_NOT_ALLOWED}


async def saved_lorebook(session: AsyncSession) -> uuid.UUID:
    """DB 에 로어북 하나를 바로 넣는다. 그 id."""
    asset = build_asset(ME, AssetType.LOREBOOK, LorebookCreate(title='로어북'))
    session.add(Lorebook(asset=asset))
    await session.commit()
    return asset.id


@pytest.mark.parametrize(
    'fields',
    [
        # 몬스터 항목에 타입이 없다
        {'kind': 'monster', 'monster_kind': None},
        # 다른 종류에 타입이 있다
        {'kind': 'place', 'monster_kind': 'beast'},
        # 다른 종류가 네임드다
        {'kind': 'person', 'unique': True},
        # 모르는 타입
        {'kind': 'monster', 'monster_kind': 'dragon'},
    ],
)
async def test_the_database_keeps_monster_fields_on_monsters(session: AsyncSession, fields: dict):
    lorebook_id = await saved_lorebook(session)
    session.add(LoreEntry(lorebook_id=lorebook_id, name='항목', **fields))

    with pytest.raises(IntegrityError):
        await session.commit()
