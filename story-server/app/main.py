# story-server/app/main.py

"""
story 서버의 시작점. 앱을 만들고 라우터를 붙인다.

story 서버는 하나의 세계관 안에서 여러 인물과 나누는 이야기를 맡는다(docs/architecture/story.md).
1:1 캐릭터 대화는 chat-server 가 맡는다.
둘이 나눈 선은 docs/architecture/chat-server.md 의 "story-server 와 나눈 선"이다.
지금은 상태 확인, 토큰의 주인, 모델 목록과 값(결제 서버의 가격 목록),
세션(세계관의 판을 asset 서버에서 가져와 시작한다), 말 보내기와 행동(장면의 인물들과 서술의 SSE),
본 엔딩의 기록이 있다(#591). 다시 생성과 멈추기, 제작 도구가 차례로 붙는다(docs/architecture/story.md 의 "만드는 순서").

띄우는 법: uv run uvicorn app.main:app --port 8007 --reload
"""

import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI
from server_core import health, loops, readiness, stop_signals
from server_core.auth import revocations
from server_core.auth.jwks import JwksCache
from server_core.auth.responses import use_auth_errors
from server_core.billing.price_list import PriceListUnavailable
from server_core.billing.setup import build_billing, build_price_list
from server_core.database import create_engine, create_session_factory
from server_core.error_handlers import add_error_handler
from server_core.input_errors import use_input_errors
from server_core.limits.responses import use_limit_errors
from server_core.notifications import dispatcher
from server_core.notifications.setup import build_notifications
from server_core.notifications.store import SqlOutboxStore
from server_core.observability.db_spans import instrument_engine
from server_core.observability.http_spans import traced_client
from server_core.observability.metrics import configure_metrics, shutdown_metrics, watch_pool
from server_core.observability.middleware import RequestLoggingMiddleware
from server_core.observability.pool_metrics import pool_stats
from server_core.observability.request_metrics import RequestMetricsMiddleware
from server_core.observability.request_spans import RequestSpanMiddleware
from server_core.observability.responses import handle_unexpected_error
from server_core.observability.setup import configure_logging
from server_core.observability.streams import StreamRoutes
from server_core.observability.tracing import FASTAPI_TELEMETRY, build_resource, configure_tracing, shutdown_tracing
from sqlalchemy.ext.asyncio import AsyncEngine

from app.api import me
from app.assets.client import AssetClient, AssetUnavailableError
from app.billing import router as billing
from app.bookmarks import router as bookmarks
from app.bookmarks.service import BookmarksFullError
from app.catalog import router as catalog
from app.conversations import router as conversations
from app.conversations.service import (
    AdultContentRequiredError,
    ConversationBusyError,
    ConversationNotFoundError,
    ModelUnavailableError,
    NotEditableError,
    PersonaNotFoundError,
    ReferencesNotAllowedError,
    WorldNotFoundError,
)
from app.core.config import Settings, get_settings
from app.core.database import EXTRA_SCHEMAS
from app.limits.setup import build_limiting, build_redis
from app.lore.indexing import LoreIndexer
from app.lore.recall import LoreRecall
from app.lore.setup import build_embedder
from app.memory import router as memory
from app.memory.service import NoteNotFoundError, NotesFullError
from app.memory.summarizer import Summarizer
from app.notifications import outbox
from app.notifications.models import OutgoingNotification
from app.operators import router as operators
from app.operators.service import AlreadyHandledError, ReportNotFoundError
from app.records import router as records
from app.references.setup import build_reference_finder
from app.reports import router as reports
from app.reports.service import AlreadyReportedError, NotReportableError
from app.shortcuts import router as shortcuts
from app.snapshots import router as snapshots
from app.snapshots import settler as snapshot_settler
from app.snapshots.providers import build_image_provider
from app.snapshots.service import (
    NotDrawableError,
    SnapshotBusyError,
    SnapshotDeclinedError,
    SnapshotDiscardError,
    SnapshotNotFoundError,
    SnapshotSettlingError,
    SnapshotUnavailableError,
)
from app.stats import router as stats
from app.transcripts import router as transcripts
from app.turns import router as messages
from app.turns import settler
from app.turns.actions import ActionRefusedError
from app.turns.found_items import FoundItemError
from app.turns.providers import build_router
from app.turns.service import (
    MessageNotFoundError,
    ModelRequiredError,
    NotContinuableError,
    NotRegenerableError,
    SessionEndedError,
    TurnDeclinedError,
)
from app.turns.stops import stop_here
from app.withdrawal import router as withdrawal

# 이 서버의 API 가 놓이는 주소. 다른 서버처럼 /api/v1/<서버 이름> 이다(인증 /api/v1/auth, 게임 /api/v1/game)
API_PREFIX = '/api/v1/story'

# SSE 로 답하는 주소들. 요청의 span 과 시간 메트릭에서 빼고 sse_* 로 센다(server_core/observability/streams.py).
# 프록시도 이 주소에서 버퍼링을 끈다(docker/nginx/templates/api.inc.template)
STREAMS = StreamRoutes.of(
    r'/api/v1/story/conversations/[^/]+/(messages|actions)',
    r'/api/v1/story/messages/[^/]+/(regenerate|continue)',
)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """
    서버가 뜰 때와 꺼질 때 할 일. yield 앞이 뜰 때, 뒤가 꺼질 때다.

    뜰 때 끊긴 세션의 목록 받기(30초마다)와 청구 정리(5초마다), 알림 보내기(5초마다), 멈추기 알림 듣기를 시작한다.
    꺼질 때 그것들을 가장 먼저 멈춘다.
    도는 말 한 번은 멈춘다. 받은 만큼 저장하고 맡길 것을 적어 둔다(다음에 뜬 서버의 청구 정리가 맡긴다).
    그다음 DB 연결과 다른 서버로 가는 연결(Redis 도)을 닫는다. 닫지 않으면 상대 쪽에 끊긴 연결이 한동안 남는다.
    마지막으로 모아 둔 span 과 메트릭을 보낸다. 보내기를 기다리느라 막히므로 스레드에서 한다.
    """
    revoking = revocations.start(app.state.revocations)
    settling = settler.start(app.state.settler)
    snapshot_settling = snapshot_settler.start(app.state.snapshot_settler)
    dispatching = dispatcher.start(app.state.notification_dispatcher)
    listening = loops.start(app.state.stop_listener, 'stop-listener')
    yield
    await revoking.halt()
    await settling.halt()
    await snapshot_settling.halt()
    await dispatching.halt()
    await listening.halt()
    await stop_turns(app.state.turns)
    await stop_turns(app.state.snapshot_tasks)
    await app.state.summarizer.stop()
    if app.state.lore_indexer is not None:
        await app.state.lore_indexer.stop()
    await app.state.engine.dispose()
    await app.state.http_client.aclose()
    if app.state.redis is not None:
        await app.state.redis.aclose()
    await asyncio.to_thread(shutdown_tracing, app.state.tracing)
    await asyncio.to_thread(shutdown_metrics, app.state.metrics)


async def stop_turns(running: set[asyncio.Task]) -> None:
    """도는 말 한 번을 모두 멈추고 끝나기를 기다린다. 각 작업은 멈추기 전에 받은 만큼 저장한다."""
    for task in list(running):
        task.cancel()
    await asyncio.gather(*running, return_exceptions=True)


def create_app(
    settings: Settings | None = None, http_client: httpx.AsyncClient | None = None, engine: AsyncEngine | None = None
) -> FastAPI:
    """
    FastAPI 앱을 만들어 돌려준다.

    모듈을 불러올 때 바로 만들지 않고 함수로 둔다. 테스트가 설정을 바꿔 가며 앱을 여러 개 만들 수 있다.
    http_client 는 인증 서버에 요청을 보낼 때 쓰는 클라이언트다. 테스트가 가짜 인증 서버로 가는 것을 넣는다.
    engine 은 DB 연결의 풀이다. 주지 않으면 설정으로 새로 만든다.
    테스트는 풀 하나를 만들어 모든 앱이 함께 쓴다. 테스트마다 새 연결을 맺지 않는다.
    """
    settings = settings or get_settings()

    # 로그를 공통 규격의 JSON 으로 건다(docs/observability.md). 여러 번 불러도 처리기는 하나다
    configure_logging(settings)
    # 보낼 곳(OTEL_EXPORTER_OTLP_ENDPOINT)이 있으면 span 과 메트릭을 수집기에 민다. 없으면 None 이고 나가는 것이 없다.
    # 둘이 같은 출처(같은 service.instance.id)를 쓴다
    resource = build_resource(settings)
    tracing = configure_tracing(settings, resource)
    metrics = configure_metrics(settings, resource)

    app = FastAPI(
        title='AI TRPG story 서버',
        # API 문서 화면은 개발할 때만 연다. 운영 서버에서는 API 의 구조를 내보이지 않는다
        docs_url=f'{API_PREFIX}/docs' if settings.debug else None,
        redoc_url=None,
        openapi_url=f'{API_PREFIX}/openapi.json' if settings.debug else None,
        lifespan=lifespan,
        # FastAPI 가 스스로 span, 메트릭, 로그를 내보내지 않게 한다(server_core/observability/tracing.py)
        telemetry=FASTAPI_TELEMETRY,
    )

    # 요청마다 식별자(request_id, trace_id)를 걸고, 끝나면 한 줄을 남긴다. 응답에 X-Request-ID 를 돌려준다
    app.add_middleware(RequestLoggingMiddleware)
    # 요청마다 서버 span 을 건다. 나중에 붙인 것이 바깥이다. 로그(trace_id)와 쿼리의 span 이 이 span 을 따른다
    # 말을 보내는 SSE 는 걸지 않는다(STREAMS)
    app.add_middleware(RequestSpanMiddleware, streams=STREAMS)
    # 요청마다 HTTP 메트릭 셋을 센다. 맨 바깥이라 요청 전체(span 과 로그를 거는 시간까지)를 잰다
    # 말을 보내는 SSE 는 끝난 수에만 든다(STREAMS)
    app.add_middleware(RequestMetricsMiddleware, streams=STREAMS)

    # 요청을 처리하는 코드가 설정을 꺼내 쓸 수 있게 앱에 붙여 둔다. 전역 변수로 두지 않는다
    app.state.settings = settings
    app.state.tracing = tracing
    app.state.metrics = metrics

    # 엔진과 세션 틀을 앱에 붙여 둔다. 앱마다 자기 엔진을 가지므로 테스트끼리 섞이지 않는다.
    # 엔진을 만드는 것만으로는 DB 에 연결하지 않는다. DB 가 꺼져 있어도 서버는 뜬다(/health/ready 가 503 이다)
    app.state.engine = engine or create_engine(settings, EXTRA_SCHEMAS)
    # 쿼리마다 span 을 건다(요청이나 작업 안의 것만). 같은 엔진에 여러 번 불러도 한 번만 단다
    instrument_engine(app.state.engine)
    watch_pool(pool_stats(app.state.engine, settings.db_max_connections))
    app.state.session_factory = create_session_factory(app.state.engine)

    # 인증 서버의 공개키(server_core/auth/jwks.py)와 끊긴 세션의 목록(server_core/auth/revocations.py).
    # 공개키는 처음 필요할 때 가져온다. 인증 서버가 죽어 있어도 이 서버는 뜬다.
    # 요청 안에서 부르면 client span 을 걸고 traceparent 를 그 span 으로 잇는다(인증 서버는 우리 서버다)
    app.state.http_client = http_client or traced_client()
    app.state.jwks = JwksCache(app.state.http_client, settings.auth_jwks_url)
    app.state.revocations = revocations.RevocationList(app.state.http_client, settings.session_revocations_url)
    # asset 서버를 부르는 것(app/assets/client.py). 같은 연결의 풀을 쓴다. 요청 안에서 부르면 client span 이 걸린다
    app.state.asset = AssetClient(
        app.state.http_client,
        settings.asset_url,
        settings.asset_secret.get_secret_value(),
        settings.asset_timeout_seconds,
    )
    # 결제 서버를 부르는 것과 가격 목록을 받아 두는 것(app/billing/). BILLING_URL 이 비었으면 받지 않는 것이다.
    # 홀드는 말을 보내는 길이 쓴다. 가격 목록은 모델 목록과 모델 고르기가 쓴다
    app.state.billing = build_billing(settings, app.state.http_client)
    app.state.price_list = build_price_list(settings, app.state.http_client)
    # 모델을 부를 것(app/turns/providers.py). 모델 목록은 부를 때마다 DB 에서 읽는다. 같은 연결의 풀을 쓴다
    app.state.model_router = build_router(settings, app.state.http_client, app.state.session_factory)
    # 도는 말 한 번들(app/turns/router.py 의 keep_running). 서버가 꺼질 때 멈춘다
    app.state.turns = set()
    # 도는 말 한 번의 멈추는 스위치(기록의 id → (주인, 스위치)). 멈추기가 찾는다. 이 서버에서 도는 것만 있다.
    # 다른 서버에 닿은 멈추기는 DB 의 NOTIFY 로 알려 오고, 여기서 듣는다(server_core/stop_signals.py, #674).
    # 듣는 연결은 풀 밖의 하나다. lifespan 이 듣기를 시작하고 멈춘다
    app.state.stops = {}
    app.state.stop_channel = stop_signals.channel_name(settings.db_schema)
    app.state.stop_listener = stop_signals.StopListener(
        stop_signals.listen_dsn(settings.database_url),
        app.state.stop_channel,
        on_stop=lambda generation_id: stop_here(app.state.stops, generation_id),
    )
    # 끝나지 않은 청구를 마저 끝내는 작업(app/turns/settler.py). lifespan 이 돌리고 멈춘다.
    # 결제 서버를 부르는 것은 부를 때마다 앱에서 꺼낸다. 테스트가 가짜를 꽂는다
    app.state.settler = settler.ChargeSettler(app.state.session_factory, billing=lambda: app.state.billing)
    # 장면 그림(app/snapshots/, #983). SNAPSHOT_PROVIDER 가 off 거나 키가 없으면 provider 가 None 이다(503).
    # 그리는 일들은 서버가 꺼질 때 멈춘다. 청구 정리는 따로 돈다
    app.state.image_provider = build_image_provider(settings, app.state.http_client)
    app.state.snapshot_tasks = set()
    app.state.snapshot_settler = snapshot_settler.SnapshotSettler(
        app.state.session_factory, billing=lambda: app.state.billing
    )
    # 신고를 처리했다는 것을 넣는 알림 서버. 설정(NOTIFICATION_URL)이 정한다. 비우면 None 이고
    # 알림은 발송함에 적히기만 한다. 같은 클라이언트로 부른다(client span 과 traceparent 가 걸린다)
    app.state.notifications = build_notifications(settings, app.state.http_client, outbox.SOURCE)
    # 발송함의 알림을 몇 초마다 알림 서버에 보내는 작업(server_core/notifications/dispatcher.py, chat 과 같다).
    # lifespan 이 돌리고 멈춘다. 알림 서버를 부르는 것은 부를 때마다 앱에서 꺼낸다. 테스트가 가짜를 꽂는다
    app.state.notification_dispatcher = dispatcher.NotificationDispatcher(
        store=SqlOutboxStore(app.state.session_factory, OutgoingNotification),
        notifications=lambda: app.state.notifications,
    )

    # 로어북을 뜻으로 찾기(app/lore/). EMBEDDER 가 off 면 둘 다 없다(상시와 키워드만 쓴다)
    embedder = build_embedder(settings, app.state.http_client)
    indexer, recall = None, None
    if embedder is not None:
        indexer = LoreIndexer(app.state.session_factory, embedder)
        recall = LoreRecall(app.state.session_factory, embedder, indexer)
    app.state.lore_indexer = indexer
    app.state.lore_recall = recall
    # 참고 자료(SRD 5.1, 위키백과, #1338). 로어북과 같은 임베더다. 색인(scripts/references.py index)도 같은 모델로 한다.
    # EMBEDDER 가 off 면 없다(켠 세션도 참고 자료 없이 돈다)
    app.state.reference_finder = build_reference_finder(app.state.session_factory, embedder)

    # 굴리는 요약(app/memory/summarizer.py). SUMMARY_MODEL 이 비어 있으면 요약하지 않는다.
    # 모델을 부르는 것과 설정은 부를 때마다 앱에서 꺼낸다. 테스트가 가짜를 꽂는다
    app.state.summarizer = Summarizer(
        app.state.session_factory, router=lambda: app.state.model_router, settings=lambda: app.state.settings
    )

    # 요청 수 제한. REDIS_URL 이 있으면 Redis 로, 없으면 메모리로 센다(app/limits/)
    app.state.redis = build_redis(settings)
    app.state.limiting = build_limiting(settings, app.state.redis)

    # 상태를 확인하는 주소는 API 주소 밖에 둔다. 프록시와 관리 도구가 부르는 것이라 버전이 없다
    app.include_router(health.router)
    app.include_router(readiness.router)

    # 토큰의 주인을 돌려주는 주소. 인증 서버의 access 토큰(대상 ai-trpg-story)으로 확인한다
    app.include_router(me.router, prefix=API_PREFIX)
    # 모델 목록. 세션에 고를 수 있는 모델들
    app.include_router(catalog.router, prefix=API_PREFIX)
    # 세션. 세계관의 판을 asset 서버에서 가져와 시작한다. 답 고치기
    app.include_router(conversations.router, prefix=API_PREFIX)
    app.include_router(conversations.message_router, prefix=API_PREFIX)
    # 말 보내기와 행동, 다시 생성. 바로 SSE 로 답한다. 멈추기
    app.include_router(messages.router, prefix=API_PREFIX)
    app.include_router(messages.message_router, prefix=API_PREFIX)
    app.include_router(messages.generation_router, prefix=API_PREFIX)
    # 장면 그림(#983). 그리기는 응답과 따로 돈다
    app.include_router(snapshots.router, prefix=API_PREFIX)
    app.include_router(snapshots.conversation_router, prefix=API_PREFIX)
    app.include_router(snapshots.own_router, prefix=API_PREFIX)
    # 계정의 기록. 본 엔딩
    app.include_router(records.router, prefix=API_PREFIX)
    # 기록 내려받기(지금 가지의 말을 파일 하나로)
    app.include_router(transcripts.router, prefix=API_PREFIX)
    # 기억 메모(세션마다의 짧은 글, 모델에 늘 간다)
    app.include_router(memory.router, prefix=API_PREFIX)
    # 말의 책갈피(#982, chat 과 같다). 모델을 부르지 않는다
    app.include_router(bookmarks.router, prefix=API_PREFIX)
    app.include_router(shortcuts.router, prefix=API_PREFIX)
    # 모델의 답의 신고(답과 앞의 말을 굳혀 둔다)
    app.include_router(reports.router, prefix=API_PREFIX)
    # 운영자 API(신고를 보고 처리한다. 운영자가 아니면 404)
    app.include_router(operators.router, prefix=API_PREFIX)
    # 인증 서버의 탈퇴 알림. 다른 서버만 부르는 주소(/service/)라 프록시가 밖에서 받지 않는다
    app.include_router(withdrawal.router, prefix=API_PREFIX)
    # asset 서버가 받아 가는 작품마다의 시작 수(#985). 서명한 요청만이다
    app.include_router(stats.router, prefix=API_PREFIX)

    # 세션의 예외를 응답으로 바꾼다(app/conversations/router.py)
    add_error_handler(app, ConversationNotFoundError, conversations.handle_conversation_not_found)
    add_error_handler(app, WorldNotFoundError, conversations.handle_world_not_found)
    add_error_handler(app, PersonaNotFoundError, conversations.handle_persona_not_found)
    add_error_handler(app, AdultContentRequiredError, conversations.handle_adult_content_required)
    add_error_handler(app, ModelUnavailableError, conversations.handle_model_unavailable)
    add_error_handler(app, ReferencesNotAllowedError, conversations.handle_references_not_allowed)
    add_error_handler(app, AssetUnavailableError, conversations.handle_asset_unavailable)
    add_error_handler(app, PriceListUnavailable, billing.handle_prices_unavailable)
    add_error_handler(app, ConversationBusyError, conversations.handle_conversation_busy)
    add_error_handler(app, FoundItemError, conversations.handle_found_item)
    add_error_handler(app, NotEditableError, conversations.handle_not_editable)
    add_error_handler(app, NoteNotFoundError, memory.handle_note_not_found)
    add_error_handler(app, NotesFullError, memory.handle_notes_full)
    add_error_handler(app, SnapshotUnavailableError, snapshots.handle_unavailable)
    add_error_handler(app, NotDrawableError, snapshots.handle_not_drawable)
    add_error_handler(app, SnapshotBusyError, snapshots.handle_busy)
    add_error_handler(app, SnapshotDeclinedError, snapshots.handle_declined)
    add_error_handler(app, SnapshotNotFoundError, snapshots.handle_not_found)
    add_error_handler(app, SnapshotSettlingError, snapshots.handle_settling)
    add_error_handler(app, SnapshotDiscardError, snapshots.handle_discard_failed)
    add_error_handler(app, BookmarksFullError, bookmarks.handle_bookmarks_full)
    add_error_handler(app, NotReportableError, reports.handle_not_reportable)
    add_error_handler(app, AlreadyReportedError, reports.handle_already_reported)
    add_error_handler(app, ReportNotFoundError, operators.handle_report_not_found)
    add_error_handler(app, AlreadyHandledError, operators.handle_already_handled)
    # 요청 수를 넘었다(429), 세는 곳에 닿지 못해 막았다(503). server_core/limits/responses.py
    use_limit_errors(app)
    # 말 보내기의 예외(app/turns/router.py)
    add_error_handler(app, ModelRequiredError, messages.handle_model_required)
    add_error_handler(app, SessionEndedError, messages.handle_session_ended)
    add_error_handler(app, ActionRefusedError, messages.handle_action_refused)
    add_error_handler(app, MessageNotFoundError, messages.handle_message_not_found)
    add_error_handler(app, NotRegenerableError, messages.handle_not_regenerable)
    add_error_handler(app, NotContinuableError, messages.handle_not_continuable)
    add_error_handler(app, TurnDeclinedError, messages.handle_turn_declined)

    # 칸이 틀린 요청은 서버들이 함께 쓰는 본문 {"detail", "errors"} 의 422 로 답한다(server_core/input_errors.py)
    use_input_errors(app)
    # 토큰을 확인하지 못한 503(인증 서버가 꺼짐)에 까닭의 이름을 싣는다(server_core/auth/responses.py)
    use_auth_errors(app)

    # 처리하지 못한 예외는 내부를 드러내지 않는 500 으로 바꾼다.
    # 원인은 로그에 남긴다(server_core/observability/responses.py)
    app.add_exception_handler(Exception, handle_unexpected_error)

    return app


# uvicorn 이 찾는 앱. 테스트는 이것을 쓰지 않고 create_app 으로 따로 만든다
app = create_app()
