# trpg-server/tests/test_vm_seed_tool.py

"""
VM 에 테스트 작품을 채우는 도구(tools/vm_seed.py)가 이 서버의 지금 API 와 맞는지 본다.

도구의 단위 시험(tools/test_vm_seed.py)은 가짜 서버로 돈다. 그래서 API 가 바뀌어도 도구가 낡은 것을 알지 못했다
(몬스터 모음이 로어북으로 들어갔을 때 도구는 없어진 주소를 계속 불렀다). 여기서는 도구의 seed_scenario 를
진짜 앱에 붙여 끝까지 돌린다: 서술 모델 고르기, 룰북, 로어북과 항목(몬스터 항목 포함), 시나리오, 소개 페이지,
게시 점검, 판, 공개. 이 서버의 API 를 바꿔 도구가 깨지면 이 서버의 CI 가 알린다.

도구는 동기 함수이고 표준 라이브러리만 쓴다. 테스트의 클라이언트는 비동기라, 도구를 다른 스레드에서 돌리고
요청은 테스트의 이벤트 루프로 넘긴다.
"""

import asyncio
import importlib
import sys
import uuid
from pathlib import Path

import pytest
from httpx import AsyncClient
from server_core.testing.tokens import SigningKey, make_access_claims, make_token

from app.main import API_PREFIX
from tests.narration_model import TEST_MODEL

pytestmark = pytest.mark.usefixtures('clean_tables')

TOOLS = Path(__file__).resolve().parents[2] / 'tools'
OPERATOR = uuid.UUID('11111111-2222-4333-8444-555555555555')
CALL_TIMEOUT_SECONDS = 30


def load_tool():
    """저장소의 tools/vm_seed.py 를 불러온다. 도구는 곁의 vm_seed_content 를 이름으로 불러와 tools 를 길에 넣는다.

    길의 맨 뒤에 넣는다. 앞에 넣으면 tools 의 파일이 이 서버의 같은 이름 모듈을 가릴 수 있다.
    """
    if str(TOOLS) not in sys.path:
        sys.path.append(str(TOOLS))
    return importlib.import_module('vm_seed')


vm_seed = load_tool()


@pytest.fixture
def operator_headers(signing_key: SigningKey) -> dict[str, str]:
    """운영자의 토큰이 실린 머리말. 도구는 운영자의 토큰으로 만든다."""
    claims = make_access_claims(sub=str(OPERATOR), roles=['operator'])
    return {'Authorization': f'Bearer {make_token(signing_key, claims)}'}


def api_over(client: AsyncClient, headers: dict[str, str], loop: asyncio.AbstractEventLoop):
    """도구가 부를 함수. 다른 스레드에서 불리고, 요청은 테스트의 루프에서 보낸다. 4xx·5xx 는 도구의 오류로 올린다."""

    def call(method: str, path: str, body: dict | None = None) -> dict | list:
        sending = client.request(method, path, json=body, headers=headers)
        response = asyncio.run_coroutine_threadsafe(sending, loop).result(timeout=CALL_TIMEOUT_SECONDS)
        if response.is_error:
            message = f'{method} {path} → {response.status_code}: {response.text}'
            raise vm_seed.SeedError(message, status=response.status_code)
        return response.json() if response.content else {}

    return call


async def seed_scenario(client: AsyncClient, headers: dict[str, str]):
    """도구의 seed_scenario 를 이 앱에 붙여 돌린다."""
    api = api_over(client, headers, asyncio.get_running_loop())
    return await asyncio.to_thread(vm_seed.seed_scenario, api)


def test_the_tool_calls_this_servers_prefix():
    assert vm_seed.GAME == API_PREFIX


async def test_the_tool_makes_and_publishes_the_scenario(client: AsyncClient, operator_headers: dict[str, str]):
    made = await seed_scenario(client, operator_headers)

    assert (made.kind, made.name, made.state) == ('TRPG 시나리오', vm_seed.content.SCENARIO_TITLE, 'created')
    listed = (await client.get(f'{API_PREFIX}/scenarios?limit=100', headers=operator_headers)).json()['items']
    assert [(one['id'], one['published_at'] is not None) for one in listed] == [(made.id, True)]
    scenario = (await client.get(f'{API_PREFIX}/scenarios/{made.id}', headers=operator_headers)).json()
    assert scenario['narration_model'] == TEST_MODEL
    # 몬스터는 붙인 로어북의 항목이다. 시트와 조우가 그 항목을 가리킨다
    lorebook_id = scenario['lorebook_ids'][0]
    entries = (await client.get(f'{API_PREFIX}/lorebooks/{lorebook_id}/entries', headers=operator_headers)).json()
    monster = next(entry for entry in entries if entry['name'] == vm_seed.content.MONSTER_NAME)
    assert (monster['kind'], monster['monster_kind']) == ('monster', 'beast')
    assert scenario['monster_sheets'][0]['monster_id'] == monster['id']
    assert scenario['encounters'][0]['monster_id'] == monster['id']
    assert len(entries) == len(vm_seed.content.ENTRIES)


async def test_the_tool_keeps_what_it_already_published(client: AsyncClient, operator_headers: dict[str, str]):
    first = await seed_scenario(client, operator_headers)

    again = await seed_scenario(client, operator_headers)

    assert (again.id, again.state) == (first.id, 'kept')
