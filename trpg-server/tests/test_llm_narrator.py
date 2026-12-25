# trpg-server/tests/test_llm_narrator.py

"""
언어 모델로 서술하는 서술자(app/rounds/llm_narrator.py)를 검증한다. 모델은 가짜 provider 다(ai_core/fake.py).

보는 것은 넷이다.
  - 서술자는 메시지를 조립해 provider 에 넘기고, 받은 글을 검사해 장면으로 돌려준다.
  - 장면으로 쓸 수 없는 글(끊긴 글, 빈 글, 너무 긴 글)은 받지 않는다. 그러면 라운드는 닫는 중에 머문다.
  - 부를 때마다 기록이 하나 남는다. 잘 끝났든, 글을 쓰지 않았든, 부르지 못했든.
  - 테이블에서 라운드를 닫으면, 서술자는 이야기의 바탕(진행 지침, 세계관, GM 메모)과 지난 라운드를 받는다.
"""

import uuid
from dataclasses import dataclass, replace

import pytest
from ai_core.calls import CallScope, Outcome, chars_of, input_digest
from ai_core.fake import FAKE_MODEL, FakeCallLog, FakeProvider
from ai_core.provider import (
    ChatMessage,
    Completion,
    GenerationParams,
    ProviderError,
    Reasoning,
    Role,
    TextSink,
    ignore_text,
)
from fastapi import FastAPI, status
from httpx import AsyncClient
from server_core.testing.tokens import SigningKey, make_access_claims, make_token
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai_log.call_log import DbCallLog
from app.ai_log.models import AiInvocation
from app.assets.models import NarrationStyle
from app.main import API_PREFIX
from app.rounds import llm_narrator, prompt
from app.rounds.budget import INPUT_BUDGET, estimate_messages, fit_request
from app.rounds.llm_narrator import NARRATION_PARAMS, LLMNarrator, NarrationError, accept_completion, accept_scene
from app.rounds.narrator import LoreNote, MemoryNote, Move, NarrationRequest, PastRound, StoryContext, TradeNote
from tests.narration_model import with_model
from tests.previews import RecordingPreview
from tests.sheets import SHEET

ME = uuid.UUID('11111111-2222-4333-8444-555555555555')

STORY = StoryContext(title='추격전', rating='all', guide='추격은 언제나 바이크로 한다.')
GUIDE = '추격은 언제나 바이크로 한다.'
SETTING = '열일곱 개의 행성이 고속도로로 이어져 있다.'
GM_NOTES = '악역영애는 사실 경찰의 끄나풀이다.'
OPENING = '사이렌이 울린다.'
REPLY = '엔진 소리가 골목을 메운다.'


def make_request(story: StoryContext | None = STORY) -> NarrationRequest:
    return NarrationRequest(round_number=1, scene=OPENING, moves=[Move('엘프', '달린다.')], story=story)


class BrokenProvider:
    """늘 실패하는 provider. 모델에 연결할 수 없는 경우다."""

    kind = 'broken'
    model = 'unreachable-model'

    async def complete(
        self, messages: list[ChatMessage], params: GenerationParams, on_text: TextSink = ignore_text
    ) -> Completion:
        raise ProviderError('unreachable')


# --- 서술자 하나 ---


async def test_the_narrator_hands_the_assembled_messages_to_the_provider():
    provider = FakeProvider(reply=REPLY)

    scene = await LLMNarrator(provider, FakeCallLog()).narrate(make_request())

    assert scene == REPLY
    (call,) = provider.calls
    assert call.messages == prompt.build_messages(make_request())
    assert call.params == NARRATION_PARAMS


async def test_the_scene_is_trimmed():
    scene = await LLMNarrator(FakeProvider(reply=f'\n  {REPLY}  \n'), FakeCallLog()).narrate(make_request())

    assert scene == REPLY


@pytest.mark.parametrize('text', ['', '   \n  '])
async def test_an_empty_reply_is_not_a_scene(text: str):
    with pytest.raises(NarrationError):
        await LLMNarrator(FakeProvider(reply=text), FakeCallLog()).narrate(make_request())


async def test_a_short_reply_cut_by_the_length_limit_is_not_a_scene():
    # 잘린 글은 마지막 문장까지 받지만(test_truncated_narration.py), 남은 글이 너무 짧으면 받지 않는다
    with pytest.raises(NarrationError) as caught:
        await LLMNarrator(FakeProvider(reply=REPLY, truncated=True), FakeCallLog()).narrate(make_request())

    assert str(caught.value) == 'cut_off'


def test_a_complete_reply_is_accepted():
    assert accept_completion(Completion(text=f' {REPLY} ', model=FAKE_MODEL)) == REPLY


def test_the_output_limit_is_the_priced_output():
    # 판매가는 출력 1,200 토큰으로 매겼다(app/catalog/rules.py). 상한도 같다
    assert NARRATION_PARAMS.max_tokens == 1_200


def test_reasoning_is_off_for_narration():
    # 서술은 추론이 필요 없다. 켜면 토큰과 시간만 먹는다. 켜는 것은 테이블 옵션이 생길 때 정한다
    assert NARRATION_PARAMS.reasoning == Reasoning.NONE


def test_a_reply_too_long_is_not_cut_but_refused():
    # 잘라서 받으면 문장 중간에서 끊긴 장면이 기록으로 굳는다
    with pytest.raises(NarrationError):
        accept_scene('가' * (llm_narrator.SCENE_MAX_LENGTH + 1))
    assert accept_scene('가' * llm_narrator.SCENE_MAX_LENGTH) == '가' * llm_narrator.SCENE_MAX_LENGTH


async def test_a_request_without_the_story_is_not_sent():
    provider = FakeProvider()

    with pytest.raises(NarrationError):
        await LLMNarrator(provider, FakeCallLog()).narrate(make_request(story=None))
    assert provider.calls == []


async def test_a_failing_provider_fails_the_narration():
    with pytest.raises(ProviderError):
        await LLMNarrator(BrokenProvider(), FakeCallLog()).narrate(make_request())


async def test_what_the_model_writes_is_shown_as_it_comes():
    preview = RecordingPreview()
    provider = FakeProvider(reply=f'\n  {REPLY}  \n', piece_size=3)

    scene = await LLMNarrator(provider, FakeCallLog()).narrate(make_request(), preview)

    # 미리 보기는 검사하기 전의 글이다. 다듬어진 장면은 돌려준 글이다
    assert len(preview.attempts) == 1
    assert len(preview.attempts[0]) > 1
    assert preview.shown() == [f'\n  {REPLY}  \n']
    assert scene == REPLY


async def test_a_refused_reply_was_still_shown_while_it_was_written():
    preview = RecordingPreview()

    with pytest.raises(NarrationError):
        await LLMNarrator(FakeProvider(reply=REPLY, truncated=True), FakeCallLog()).narrate(make_request(), preview)

    # 받지 않은 글은 버려진 글이 된다. 다음 시도가 새로 시작한다
    assert preview.shown() == [REPLY]


async def test_a_call_that_fails_still_starts_an_attempt():
    preview = RecordingPreview()

    with pytest.raises(ProviderError):
        await LLMNarrator(BrokenProvider(), FakeCallLog()).narrate(make_request(), preview)

    assert preview.shown() == ['']


async def test_a_request_without_the_story_shows_nothing():
    preview = RecordingPreview()

    with pytest.raises(NarrationError):
        await LLMNarrator(FakeProvider(), FakeCallLog()).narrate(make_request(story=None), preview)

    assert preview.attempts == []


async def test_the_fake_provider_says_it_is_fake():
    completion = await FakeProvider(reply=REPLY).complete([ChatMessage(Role.USER, '안녕')], NARRATION_PARAMS)

    # 기록에 남을 때 진짜 모델과 섞이지 않는다
    assert (completion.text, completion.model) == (REPLY, FAKE_MODEL)


# --- 호출의 기록 ---

TABLE = uuid.UUID('aaaaaaaa-2222-4333-8444-555555555555')


def scoped_request(story: StoryContext | None = STORY) -> NarrationRequest:
    """테이블과 방장과 문체가 실린 요청. 서버가 서술을 맡길 때의 모양이다."""
    return replace(make_request(story), table_id=TABLE, host_id=ME, style=NarrationStyle.HARDBOILED)


@dataclass
class CountingProvider:
    """토큰 수와 멈춘 이유를 알려 주는 provider. 실제 provider 처럼 답한다."""

    kind = 'counting'
    model = 'counting-model'

    async def complete(
        self, messages: list[ChatMessage], params: GenerationParams, on_text: TextSink = ignore_text
    ) -> Completion:
        return Completion(text=REPLY, model='reported-model', input_tokens=900, output_tokens=120, finish_reason='stop')


async def test_a_good_call_is_recorded_once():
    log = FakeCallLog()

    await LLMNarrator(FakeProvider(reply=REPLY), log).narrate(scoped_request())

    (record,) = log.records
    assert record.scope == CallScope(purpose='narration', table_id=TABLE, round_number=1, host_id=ME)
    assert (record.provider, record.model, record.prompt_version) == ('fake', FAKE_MODEL, prompt.PROMPT_VERSION)
    assert (record.reasoning, record.narration_style) == (NARRATION_PARAMS.reasoning, 'hardboiled')
    assert (record.outcome, record.error, record.text) == (Outcome.OK, None, REPLY)
    assert isinstance(record.latency_ms, int)
    assert record.latency_ms >= 0


async def test_the_record_carries_the_settings_and_the_lore_given():
    log = FakeCallLog()
    dwarf = LoreNote(entry_id=uuid.uuid4(), name='드워프', content='망치로 부순다.')

    await LLMNarrator(FakeProvider(reply=REPLY), log).narrate(replace(scoped_request(), lore=[dwarf]))

    (record,) = log.records
    # 생성 설정은 코드의 상수라 틀의 버전과 따로 바뀔 수 있다. 함께 남긴다
    assert (record.temperature, record.max_tokens) == (NARRATION_PARAMS.temperature, NARRATION_PARAMS.max_tokens)
    assert record.lore_entry_ids == (dwarf.entry_id,)
    assert record.memory_rounds == ()


async def test_the_record_carries_the_past_rounds_given():
    log = FakeCallLog()
    memories = [
        MemoryNote(round_number=7, text='결과: 차단기가 부서졌다.'),
        MemoryNote(round_number=2, text='결과: 비가 왔다.'),
    ]

    await LLMNarrator(FakeProvider(reply=REPLY), log).narrate(replace(scoped_request(), memories=memories))

    (record,) = log.records
    # 고른 차례 그대로 남긴다. 무엇을 넣었는지 볼 근거다
    assert record.memory_rounds == (7, 2)


async def test_without_a_key_no_digest_is_kept():
    log = FakeCallLog()

    await LLMNarrator(FakeProvider(reply=REPLY), log).narrate(scoped_request())

    assert log.records[0].input_digest is None


async def test_the_digest_is_that_of_the_messages_sent():
    log = FakeCallLog()
    provider = FakeProvider(reply=REPLY)

    await LLMNarrator(provider, log, digest_key=b'server-key').narrate(scoped_request())
    with pytest.raises(ProviderError):
        await LLMNarrator(BrokenProvider(), log, digest_key=b'server-key').narrate(scoped_request())

    # 실패한 호출에도 같은 입력의 지문이 남는다. 같은 입력으로 성공과 실패를 견줄 수 있다
    (call,) = provider.calls
    expected = input_digest(call.messages, b'server-key')
    assert [record.input_digest for record in log.records] == [expected, expected]


async def test_the_record_carries_the_characters_sent():
    log = FakeCallLog()
    provider = FakeProvider(reply=REPLY)

    await LLMNarrator(provider, log).narrate(scoped_request())
    with pytest.raises(ProviderError):
        await LLMNarrator(BrokenProvider(), log).narrate(scoped_request())

    # 입력 토큰 수와 견주어 글자당 토큰 수를 잰다. 받지 못한 호출도 보낸 글자는 안다
    (call,) = provider.calls
    assert [record.input_chars for record in log.records] == [chars_of(call.messages)] * 2


def long_request() -> NarrationRequest:
    """예산을 넘는 요청. 지난 기록 셋을 다 빼도 로어북 항목이 많아 넘친다."""
    history = [PastRound(number=number, scene='고속도로. ' * 190, lines=['엘프: 달린다.']) for number in (6, 7, 8)]
    lore = [LoreNote(entry_id=uuid.uuid4(), name=f'항목{index}', content='설정. ' * 600) for index in range(6)]
    return replace(scoped_request(), history=history, lore=lore)


async def test_a_long_request_is_cut_to_the_budget_before_it_is_sent():
    log = FakeCallLog()
    provider = FakeProvider(reply=REPLY)
    request = long_request()
    assert estimate_messages(prompt.build_messages(request)) > INPUT_BUDGET

    await LLMNarrator(provider, log).narrate(request)

    # 보낸 것은 줄인 요청이고, 기록의 로어북 항목도 실제로 보낸 것이다
    (call,) = provider.calls
    sent = fit_request(request)
    assert call.messages == prompt.build_messages(sent)
    assert estimate_messages(call.messages) <= INPUT_BUDGET
    assert sent.history == []
    assert 0 < len(sent.lore) < len(request.lore)
    assert log.records[0].lore_entry_ids == tuple(note.entry_id for note in sent.lore)


async def test_a_scene_with_a_trade_the_engine_did_not_make_is_logged(caplog):
    # F38: 글만 "붕대를 산다"인데 서술이 거래를 마쳤다고 쓰면 경고로만 남긴다. 장면은 그대로다
    request = NarrationRequest(
        round_number=2, scene=OPENING, moves=[Move('도윤', '붕대를 산다', text_only=True)], story=STORY
    )
    reply = '도윤은 붕대 한 묶음을 샀다.'

    with caplog.at_level('WARNING', logger='app.rounds.llm_narrator'):
        scene = await LLMNarrator(FakeProvider(reply=reply), FakeCallLog()).narrate(request)

    assert scene == reply
    (warning,) = [
        record for record in caplog.records if record.getMessage() == '서술이 엔진에 없는 거래를 썼을 수 있다'
    ]
    assert (warning.operation, warning.round, warning.text_only) == ('narration.trade_claim', 2, True)  # pyright: ignore[reportAttributeAccessIssue]


async def test_a_trade_written_for_one_who_only_wrote_it_is_logged_beside_a_real_trade(caplog):
    # 한 사람이 행동으로 실제로 사도, 글로만 산다고 한 다른 사람을 산 것처럼 쓰면 경고로 남긴다
    bought = TradeNote(side='buy', merchant='무진', name='붕대', count=1, price='은전 5닢', traded=True)
    moves = [Move('도윤', '붕대를 산다', trade=bought), Move('서하', '나도 붕대를 산다', text_only=True)]
    request = NarrationRequest(round_number=2, scene=OPENING, moves=moves, story=STORY)

    def logged() -> int:
        return len([one for one in caplog.records if getattr(one, 'operation', '') == 'narration.trade_claim'])

    with caplog.at_level('WARNING', logger='app.rounds.llm_narrator'):
        await LLMNarrator(FakeProvider(reply='도윤은 붕대를 샀다. 서하는 구경했다.'), FakeCallLog()).narrate(request)
        after_faithful = logged()
        await LLMNarrator(FakeProvider(reply='도윤은 붕대를 샀다. 서하도 붕대를 샀다.'), FakeCallLog()).narrate(request)

    assert (after_faithful, logged()) == (0, 1)


async def test_a_request_over_the_budget_by_what_cannot_be_cut_is_still_sent(caplog):
    provider = FakeProvider(reply=REPLY)
    request = scoped_request(story=replace(STORY, setting='행성. ' * 3000))

    with caplog.at_level('WARNING', logger='app.rounds.llm_narrator'):
        scene = await LLMNarrator(provider, FakeCallLog()).narrate(request)

    # 라운드를 실패시키지 않는다. 경고로 그런 판이 얼마나 되는지 본다
    assert scene == REPLY
    assert len(provider.calls) == 1
    (warning,) = caplog.records
    assert (warning.table_id, warning.budget) == (str(TABLE), INPUT_BUDGET)
    assert warning.estimated_tokens > INPUT_BUDGET


async def test_the_record_carries_what_the_provider_reported():
    log = FakeCallLog()

    await LLMNarrator(CountingProvider(), log).narrate(scoped_request())

    (record,) = log.records
    # 답에 적힌 모델의 이름을 쓴다. 별칭으로 불러도 실제로 답한 모델이 남는다
    assert record.model == 'reported-model'
    assert (record.input_tokens, record.output_tokens, record.finish_reason) == (900, 120, 'stop')


@pytest.mark.parametrize(('reply', 'truncated', 'reason'), [(REPLY, True, 'cut_off'), ('   ', False, 'empty')])
async def test_a_reply_not_used_is_recorded_with_its_text_and_reason(reply: str, truncated: bool, reason: str):
    log = FakeCallLog()

    with pytest.raises(NarrationError):
        await LLMNarrator(FakeProvider(reply=reply, truncated=truncated), log).narrate(scoped_request())

    # 장면으로 쓰지 않은 글도 남긴다. 왜 쓰지 않았는지 나중에 볼 수 있다
    (record,) = log.records
    assert (record.outcome, record.error, record.text) == (Outcome.REJECTED, reason, reply)


async def test_a_call_that_failed_is_recorded_with_the_model_asked_for():
    log = FakeCallLog()

    with pytest.raises(ProviderError):
        await LLMNarrator(BrokenProvider(), log).narrate(scoped_request())

    # 답이 없으니 provider 가 들고 있는 모델의 이름을 쓴다. 실패한 호출도 시간을 썼다
    (record,) = log.records
    assert (record.outcome, record.error) == (Outcome.FAILED, 'unreachable')
    assert (record.provider, record.model) == ('broken', 'unreachable-model')
    assert (record.text, record.input_tokens, record.output_tokens) == (None, None, None)


async def test_nothing_is_recorded_when_nothing_is_sent():
    log = FakeCallLog()

    with pytest.raises(NarrationError):
        await LLMNarrator(FakeProvider(), log).narrate(scoped_request(story=None))

    # 모델을 부르지 않았다. 쓴 것이 없으니 기록도 없다
    assert log.records == []


# --- 테이블에서 라운드를 닫으면 ---


@pytest.fixture
def me(signing_key: SigningKey) -> dict[str, str]:
    token = make_token(signing_key, make_access_claims(sub=str(ME)))
    return {'Authorization': f'Bearer {token}'}


async def start_solo(client: AsyncClient, me: dict[str, str], with_world: bool = True) -> str:
    """혼자 앉아 시작한 테이블의 주소. 룰북에 진행 지침이, 세계관에 설정과 GM 메모가 있다."""
    url = API_PREFIX
    rulebook = (await client.post(f'{url}/rulebooks', json={'title': '룰북', 'gm_guide': GUIDE}, headers=me)).json()
    body = {
        'title': '추격전',
        'rulebook_id': rulebook['id'],
        'openings': [OPENING],
        'default_sheet': SHEET,
    }
    if with_world:
        world_body = {'title': '세계', 'setting': SETTING, 'gm_notes': GM_NOTES}
        body['world_id'] = (await client.post(f'{url}/worlds', json=world_body, headers=me)).json()['id']
    scenario = (await client.post(f'{url}/scenarios', json=with_model(body), headers=me)).json()
    await client.post(f'{url}/scenarios/{scenario["id"]}/versions', json={}, headers=me)
    table = await client.post(
        f'{url}/tables', json={'scenario_id': scenario['id'], 'version': 1, 'capacity': 1}, headers=me
    )
    table_url = f'{url}/tables/{table.json()["id"]}'
    await client.put(f'{table_url}/character', json={'name': '엘프'}, headers=me)
    started = await client.post(f'{table_url}/start', headers=me)
    assert started.status_code == status.HTTP_200_OK, started.text
    return table_url


async def play_round(client: AsyncClient, me: dict[str, str], table_url: str, content: str, narrated) -> None:
    """선언을 하나 낸다. 혼자라서 라운드가 닫히고, 서술이 끝날 때까지 기다린다."""
    response = await client.put(f'{table_url}/rounds/current/declaration', json={'content': content}, headers=me)
    assert response.status_code == status.HTTP_200_OK, response.text
    await narrated()


@pytest.mark.usefixtures('clean_tables')
async def test_the_reply_of_the_model_becomes_the_next_scene(
    client: AsyncClient, app: FastAPI, me: dict[str, str], narrated
):
    app.state.narrator = LLMNarrator(FakeProvider(reply=REPLY), FakeCallLog())
    table_url = await start_solo(client, me)

    await play_round(client, me, table_url, '달린다.', narrated)

    current = (await client.get(f'{table_url}/rounds/current', headers=me)).json()
    assert (current['number'], current['scene']) == (2, REPLY)


@pytest.mark.usefixtures('clean_tables')
async def test_the_model_gets_the_story_and_the_rounds_before(
    client: AsyncClient, app: FastAPI, me: dict[str, str], narrated
):
    provider = FakeProvider(reply=REPLY)
    app.state.narrator = LLMNarrator(provider, FakeCallLog())
    table_url = await start_solo(client, me)

    await play_round(client, me, table_url, '달린다.', narrated)
    await play_round(client, me, table_url, '골목으로 꺾는다.', narrated)

    messages = provider.calls[-1].messages
    system = messages[0].content
    # AI 가 읽으라고 쓴 글이 들어간다. 플레이어에게는 내보내지 않는 글이다
    assert GUIDE in system
    assert SETTING in system
    assert GM_NOTES in system
    # 1 라운드가 지난 기록으로, 2 라운드가 이번 라운드로 들어간다
    contents = [message.content for message in messages]
    assert contents[2:4] == [OPENING, '[1 라운드에 한 일. 이미 서술했다]\n엘프: 달린다.']
    assert contents[4] == REPLY
    assert '엘프: 골목으로 꺾는다.' in contents[5]


@pytest.mark.usefixtures('clean_tables')
async def test_a_scenario_without_a_world_still_has_a_story(
    client: AsyncClient, app: FastAPI, me: dict[str, str], narrated
):
    provider = FakeProvider(reply=REPLY)
    app.state.narrator = LLMNarrator(provider, FakeCallLog())
    table_url = await start_solo(client, me, with_world=False)

    await play_round(client, me, table_url, '달린다.', narrated)

    system = provider.calls[0].messages[0].content
    assert GUIDE in system
    assert '## 세계관' not in system


@pytest.mark.usefixtures('clean_tables')
async def test_only_the_latest_rounds_go_to_the_model(client: AsyncClient, app: FastAPI, me: dict[str, str], narrated):
    provider = FakeProvider(reply=REPLY)
    app.state.narrator = LLMNarrator(provider, FakeCallLog())
    table_url = await start_solo(client, me)

    for number in range(1, 6):
        await play_round(client, me, table_url, f'{number} 번째로 달린다.', narrated)

    contents = [message.content for message in provider.calls[-1].messages]
    # 5 라운드를 닫을 때 지난 기록은 2, 3, 4 라운드다. 1 라운드의 말은 들어가지 않는다
    said = [content.split('\n', 1)[1] for content in contents if '이미 서술했다]' in content.split('\n', 1)[0]]
    assert '엘프: 1 번째로 달린다.' not in said
    assert said == ['엘프: 2 번째로 달린다.', '엘프: 3 번째로 달린다.', '엘프: 4 번째로 달린다.']


@pytest.mark.usefixtures('clean_tables')
async def test_a_refused_reply_leaves_the_round_closing(
    client: AsyncClient, app: FastAPI, me: dict[str, str], narrated
):
    app.state.narrator = LLMNarrator(FakeProvider(reply='   '), FakeCallLog())
    table_url = await start_solo(client, me)

    await play_round(client, me, table_url, '달린다.', narrated)

    # 빈 장면이 기록으로 굳지 않는다. 방장이 닫기를 다시 눌러 맡길 수 있다
    current = (await client.get(f'{table_url}/rounds/current', headers=me)).json()
    assert (current['number'], current['status']) == (1, 'closing')


@pytest.mark.usefixtures('clean_tables')
async def test_a_round_narrated_by_the_model_leaves_a_record(
    client: AsyncClient, app: FastAPI, me: dict[str, str], narrated, session: AsyncSession
):
    provider = FakeProvider(reply=REPLY)
    app.state.narrator = LLMNarrator(provider, DbCallLog(app.state.session_factory))
    table_url = await start_solo(client, me)

    await play_round(client, me, table_url, '달린다.', narrated)

    # 어느 테이블의 몇 번째 라운드를, 누가 방장일 때, 어떤 문체로 불렀는지가 DB 에 남는다
    (row,) = await session.scalars(select(AiInvocation))
    table_id = uuid.UUID(table_url.rsplit('/', 1)[1])
    assert (row.purpose, row.table_id, row.round_number, row.host_id) == ('narration', table_id, 1, ME)
    assert (row.outcome, row.narration_style, row.text) == ('ok', 'classic', REPLY)
    assert row.input_chars == chars_of(provider.calls[0].messages)


@pytest.mark.usefixtures('clean_tables')
async def test_a_failed_call_is_recorded_while_the_round_stays_closing(
    client: AsyncClient, app: FastAPI, me: dict[str, str], narrated, session: AsyncSession
):
    app.state.narrator = LLMNarrator(BrokenProvider(), DbCallLog(app.state.session_factory))
    table_url = await start_solo(client, me)

    await play_round(client, me, table_url, '달린다.', narrated)

    # 게임의 상태를 바꾸는 트랜잭션이 없는 길이다. 그래도 기록은 남는다
    (row,) = await session.scalars(select(AiInvocation))
    assert (row.outcome, row.error, row.text) == ('failed', 'unreachable', None)
    current = (await client.get(f'{table_url}/rounds/current', headers=me)).json()
    assert (current['number'], current['status']) == (1, 'closing')
