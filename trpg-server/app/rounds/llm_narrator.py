# trpg-server/app/rounds/llm_narrator.py

"""
언어 모델로 GM 의 서술을 쓰는 서술자. app/rounds/narrator.py 의 Narrator 모양을 따른다.

하는 일은 넷이다. 넷을 한 함수에 섞지 않는다.
  1. 입력 예산에 맞게 요청을 줄이고(app/rounds/budget.py) 메시지를 조립한다(app/rounds/prompt.py, 순수 함수).
     기록에는 줄인 요청이 넣은 로어북 항목과 기억을 적는다. 실제로 보낸 것이다.
  2. provider 를 부른다(ai_core/provider.py). 어느 모델인지는 모른다.
  3. 받은 글을 검사한다. 장면으로 쓸 수 있는 글만 돌려준다.
  4. 부른 것을 기록한다(ai_core/calls.py). 잘 끝났든, 글을 쓰지 않았든, 부르지 못했든 한 번에 하나.
     어디에 쓰는지는 모른다. 앱이 DB 에 쓰는 기록장을 꽂는다.
모델이 쓰는 대로 받은 조각은 미리 보기에 그대로 넘긴다. 검사하기 전의 글이다. 받지 않으면 버려지는 글이 된다.

모델의 글은 장면이 될 뿐이다. 상태를 바꾸지 않는다. 결과(판정, HP, 죽음)는 엔진이 이미 정해 DB 에 적었다.
그래서 검사는 "장면으로 쓸 수 있는가"만 본다. 비어 있지 않고, 너무 길지 않고, 숨긴 진짜 이름을 쓰지 않았는가.
진짜 이름을 썼으면 받지 않는다(secret_leaked). 미리 보기에는 그 이름을 호칭으로 가려서 넘긴다
(app/rounds/secret_names.py).
출력 상한에 걸려 끊긴 글은 마지막 문장까지 잘라 받는다. 그렇게 남은 글이 너무 짧을 때만 받지 않는다.

한 번만 부른다. 실패하면 예외를 그대로 올린다.
다시 시도하기와 다른 모델로 넘어가기는 이 서술자를 감싸는 쪽이 한다(app/rounds/retrying_narrator.py).
"""

import logging
import re
import time
from dataclasses import dataclass, replace

from ai_core.calls import CallLog, CallRecord, CallScope, Outcome, chars_of, input_digest
from ai_core.costs import PriceTag, usage_of
from ai_core.provider import ChatMessage, Completion, GenerationParams, LLMProvider, ProviderError

from app.catalog.steps import ROUND_OUTPUT_TOKENS, NarrationSteps, output_tokens
from app.rounds.budget import estimate_messages, fit_request, input_budget
from app.rounds.improvised import TaglessPreview
from app.rounds.narrator import NO_PREVIEW, NarrationRequest, Preview
from app.rounds.prompt import PROMPT_VERSION, build_messages
from app.rounds.secret_names import SecretNames, guarded, leaked, redact
from app.rounds.trade_claims import unbacked_trade

logger = logging.getLogger(__name__)

# 서술을 만들 때의 설정. 몇 문단의 장면이면 충분하다. 너무 딱딱하지 않게 조금 다양하게 쓴다.
# 출력 상한은 판매가가 가정한 출력과 같다. 이 값은 기본 단계(1,200 토큰)의 것이고, 부를 때 요청의 출력 단계로
# 바꾼다(params_for, #387). 생각을 끌 수 없는 모델은 창구가 생각의 몫을 더한다
NARRATION_PARAMS = GenerationParams(max_tokens=ROUND_OUTPUT_TOKENS, temperature=0.8)

# 호출 기록에 적는 쓰임새
PURPOSE = 'narration'

# 장면으로 받는 글의 상한(글자 수). 다음 라운드의 요청에 다시 들어가므로, 길면 그만큼 다음 호출이 비싸진다.
# 기본 단계의 값이다. 출력 단계마다 SCENE_STEP_LENGTH 를 더한다(scene_max_length, #387)
SCENE_MAX_LENGTH = 4000
SCENE_STEP_LENGTH = 3000

# 출력 상한에 걸려 잘린 글을 마지막 문장까지 잘라 받을 때, 이보다 짧으면 받지 않고 다시 부른다(cut_off).
# 생각을 끌 수 없는 모델이 생각에 출력을 다 써서 본문이 거의 없는 경우가 여기에 걸린다
TRUNCATED_MIN_LENGTH = 300
# 문장의 끝. 마침표·느낌표·물음표·말줄임표 뒤에 닫는 따옴표나 괄호가 붙을 수 있다
SENTENCE_END = re.compile(r'[.!?…。]["\'”’」』)\]]*')


class NarrationError(Exception):
    """서술자가 장면으로 쓸 글을 만들지 못했다. 글이 끊겼거나, 비었거나, 너무 길거나, 요청에 이야기의 바탕이 없다."""


# 서술이 아직 드러나지 않은 진짜 이름을 썼다
SECRET_LEAKED = 'secret_leaked'


class SecretLeaked(NarrationError):
    """
    서술이 아직 맞히지 않은 인물의 진짜 이름을 썼다(app/rounds/secret_names.py). 그 글은 장면으로 받지 않는다.

    redacted 는 그 이름을 장면의 호칭으로 바꾼 장면이다. 다시 불러도 끝내 새면 이것을 쓴다
    (app/rounds/retrying_narrator.py).
    """

    def __init__(self, redacted: str) -> None:
        super().__init__(SECRET_LEAKED)
        self.redacted = redacted


def scene_max_length(steps: NarrationSteps) -> int:
    """그 출력 단계에서 장면으로 받는 글의 상한(글자 수). 4,000, 7,000, 10,000 이다."""
    return SCENE_MAX_LENGTH + SCENE_STEP_LENGTH * steps.output


def params_for(params: GenerationParams, steps: NarrationSteps) -> GenerationParams:
    """부를 때의 설정. 출력 상한만 그 출력 단계의 것으로 바꾼다. 온도와 생각의 깊이는 그대로다."""
    return replace(params, max_tokens=output_tokens(steps))


def accept_scene(text: str, max_length: int = SCENE_MAX_LENGTH) -> str:
    """
    모델의 글을 장면으로 받아도 되는지 보고, 앞뒤 공백을 뗀 글을 돌려준다. 안 되면 NarrationError.

    길이를 넘는 글을 잘라서 받지 않는다. 문장 중간에서 끊긴 장면이 기록으로 굳는다.
    max_length 는 그 출력 단계의 상한이다(scene_max_length).
    """
    scene = text.strip()
    if not scene:
        raise NarrationError('empty')
    if len(scene) > max_length:
        raise NarrationError('too_long')
    return scene


def trim_to_sentence(text: str) -> str:
    """마지막으로 끝난 문장까지만 남긴다. 끝난 문장이 없으면 빈 글이다."""
    ends = [match.end() for match in SENTENCE_END.finditer(text)]
    return text[: ends[-1]].strip() if ends else ''


def accept_truncated(text: str, max_length: int = SCENE_MAX_LENGTH) -> str:
    """
    출력 상한에 걸려 잘린 글을 마지막 문장까지 잘라 장면으로 받는다. 너무 짧으면 NarrationError(cut_off).

    버리고 다시 부르면 같은 값을 한 번 더 내고, 같은 요청이라 또 잘리기 쉽다. 이어 쓰게 하면 출력이
    판매가가 가정한 양(1,200 토큰)을 넘는다. 그래서 끝난 문장까지만 받는다. 문장 중간에서 끊긴 글은 굳지 않는다.
    """
    scene = trim_to_sentence(text.strip())
    if len(scene) < TRUNCATED_MIN_LENGTH:
        raise NarrationError('cut_off')
    logger.warning('잘린 서술을 마지막 문장까지 받았다', extra={'result': 'truncated', 'kept_chars': len(scene)})
    return accept_scene(scene, max_length)


def keep_secrets(scene: str, secrets: SecretNames, max_length: int = SCENE_MAX_LENGTH) -> str:
    """
    장면에 숨길 이름이 없으면 그대로 돌려준다. 있으면 SecretLeaked(가린 장면을 든다).

    가린 장면도 장면의 검사(길이)를 거친다. 호칭이 이름보다 길어 상한을 넘으면 too_long 이다.
    """
    if not leaked(scene, secrets):
        return scene
    logger.warning('서술이 숨긴 이름을 썼다', extra={'result': SECRET_LEAKED, 'error_code': 'narration.secret_leaked'})
    raise SecretLeaked(accept_scene(redact(scene, secrets), max_length))


def accept_completion(completion: Completion, max_length: int = SCENE_MAX_LENGTH) -> str:
    """
    provider 의 답을 장면으로 받는다. 안 되면 NarrationError.

    길이 상한에 걸려 끊긴 답은 마지막 문장까지 잘라 받는다(accept_truncated). 너무 짧으면 다시 부른다.
    max_length 는 그 출력 단계의 장면의 상한이다(scene_max_length).
    """
    if completion.truncated:
        return accept_truncated(completion.text, max_length)
    return accept_scene(completion.text, max_length)


def warn_if_unbacked_trade(request: NarrationRequest, scene: str) -> None:
    """엔진이 바꾼 소지품이나 돈이 없는데 서술이 거래를 마쳤다고 썼으면 경고로만 남긴다(F38, trade_claims)."""
    if not unbacked_trade(request.moves, scene):
        return
    logger.warning(
        '서술이 엔진에 없는 거래를 썼을 수 있다',
        extra={
            'operation': 'narration.trade_claim',
            'result': 'unbacked',
            'table_id': str(request.table_id),
            'round': request.round_number,
            'text_only': any(move.text_only for move in request.moves),
        },
    )


def elapsed_ms(started: float) -> int:
    """started(time.perf_counter 의 값)부터 지금까지 걸린 시간(밀리초)."""
    return round((time.perf_counter() - started) * 1000)


def narration_scope(request: NarrationRequest) -> CallScope:
    """서술 요청에서 호출의 쓰임새와 테이블을 꺼낸다."""
    return CallScope(
        purpose=PURPOSE, table_id=request.table_id, round_number=request.round_number, host_id=request.host_id
    )


def warn_if_over_budget(request: NarrationRequest, messages: list[ChatMessage]) -> None:
    """
    줄이고도 입력이 예산을 넘으면 경고를 남긴다. 빼지 않는 것(작가의 글, 이번 라운드)만으로 큰 때다.

    부르는 것은 막지 않는다. 라운드를 실패시키면 앉은 사람 모두가 멈춘다. 경고로 그런 판이 얼마나 되는지 본다.
    """
    tokens = estimate_messages(messages)
    budget = input_budget(request.steps)
    if tokens <= budget:
        return
    logger.warning(
        '서술의 입력이 예산을 넘는다. 뺄 것을 다 빼고 그대로 부른다',
        extra={
            'table_id': str(request.table_id),
            'round_number': request.round_number,
            'estimated_tokens': tokens,
            'budget': budget,
        },
    )


def outcome_of(completion: Completion | None, error: str | None) -> Outcome:
    """호출이 어떻게 끝났나. 답이 없으면 받지 못한 것, 답이 있는데 이유가 있으면 쓰지 않은 것이다."""
    if completion is None:
        return Outcome.FAILED
    if error is not None:
        return Outcome.REJECTED
    return Outcome.OK


@dataclass(frozen=True)
class LLMNarrator:
    """
    언어 모델로 서술하는 서술자. provider 를 바꿔 끼우면 다른 모델이 쓴다.

    log 는 호출을 기록하는 곳이다. 비워 둘 수 없다. 기록 없이 모델을 부르는 길을 만들지 않는다.
    digest_key 는 보낸 메시지의 지문(HMAC)을 만드는 키다. 없으면 지문을 남기지 않는다(ai_core/calls.py).
    price 는 모델 목록의 이름표와 그날의 단가다. 있으면 기록에 원가를 센다(ai_core/costs.py). 목록에 없는 모델이면 None.
    params 의 출력 상한은 부를 때 요청의 출력 단계의 것으로 바뀐다(params_for). 온도와 생각의 깊이는 그대로 쓴다.
    """

    provider: LLMProvider
    log: CallLog
    params: GenerationParams = NARRATION_PARAMS
    digest_key: bytes | None = None
    price: PriceTag | None = None

    def describe(
        self,
        request: NarrationRequest,
        params: GenerationParams,
        latency_ms: int,
        completion: Completion | None = None,
        error: str | None = None,
        digest: str | None = None,
        input_chars: int | None = None,
    ) -> CallRecord:
        """
        호출 한 번을 기록의 모양으로 만든다. request 는 예산에 맞게 줄인 요청이고, params 는 부를 때의 설정이다.

        답이 있으면 답에 적힌 모델의 이름을 쓴다. 없으면(받지 못했으면) provider 가 들고 있는 이름이다.
        생성 설정, 넣은 로어북 항목, 보낸 메시지의 지문(digest)과 글자 수(input_chars)를 함께 적는다.
        """
        return CallRecord(
            scope=narration_scope(request),
            provider=self.provider.kind,
            model=completion.model if completion else self.provider.model,
            prompt_version=PROMPT_VERSION,
            reasoning=params.reasoning,
            outcome=outcome_of(completion, error),
            latency_ms=latency_ms,
            narration_style=request.style,
            error=error,
            input_tokens=completion.input_tokens if completion else None,
            output_tokens=completion.output_tokens if completion else None,
            finish_reason=completion.finish_reason if completion else None,
            text=completion.text if completion else None,
            temperature=params.temperature,
            max_tokens=params.max_tokens,
            lore_entry_ids=tuple(note.entry_id for note in request.lore),
            memory_rounds=tuple(note.round_number for note in request.memories),
            reference_ids=tuple(note.reference_id for note in request.references),
            input_digest=digest,
            input_chars=input_chars,
            usage=usage_of(completion, self.price),
        )

    async def narrate(self, request: NarrationRequest, preview: Preview = NO_PREVIEW) -> str:
        """
        닫힌 라운드의 결과를 서술한다. 돌려준 글이 다음 라운드의 장면이 된다.

        부르는 것이 시도 하나다. 부르기 전에 미리 보기를 새로 시작하고, 받는 조각을 넘긴다.
        부르고 나면 어떻게 끝났든 기록을 하나 남기고, 실패면 그 예외를 그대로 올린다.
        이야기의 바탕이 없는 요청은 부르지 않는다. 부르지 않았으니 기록도, 미리 보기도 없다.
        입력이 예산을 넘으면 덜 중요한 것부터 빼고 부른다(app/rounds/budget.py).
        출력 상한과 받는 장면의 상한은 요청의 출력 단계의 것이다(#387).
        """
        if request.story is None:
            raise NarrationError('no_story')
        sent = fit_request(request)
        params = params_for(self.params, sent.steps)
        max_length = scene_max_length(sent.steps)
        messages = build_messages(sent)
        warn_if_over_budget(sent, messages)
        digest = input_digest(messages, self.digest_key)
        chars = chars_of(messages)
        # 미리 보기도 숨길 이름을 가려서 넘긴다. 장면을 받기 전의 글이라 검사보다 먼저 사람에게 간다
        # 즉흥 조우(#254)의 표식도 가린다. 고를 거리가 있을 때만 쓴다
        shown = guarded(TaglessPreview(preview) if sent.encounters else preview, sent.secrets)
        shown.begin()
        started = time.perf_counter()
        try:
            completion = await self.provider.complete(messages, params, shown.text)
        except ProviderError as error:
            await self.log.write(
                self.describe(sent, params, elapsed_ms(started), error=str(error), digest=digest, input_chars=chars)
            )
            raise
        latency_ms = elapsed_ms(started)
        try:
            scene = keep_secrets(accept_completion(completion, max_length), sent.secrets, max_length)
        except NarrationError as error:
            await self.log.write(
                self.describe(sent, params, latency_ms, completion, error=str(error), digest=digest, input_chars=chars)
            )
            raise
        await self.log.write(self.describe(sent, params, latency_ms, completion, digest=digest, input_chars=chars))
        warn_if_unbacked_trade(sent, scene)
        return scene
