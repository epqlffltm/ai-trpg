# chat 서버

캐릭터 하나와의 1:1 대화를 맡는 서버다(#590). 설계는 [docs/architecture/chat-server.md](../docs/architecture/chat-server.md)에 있다.
여러 인물이 나오는 story 는 story-server 가 맡는다(#591).

공용 코드 `shared/server-core` 위에 설정, 로그, 추적, 메트릭, 상태 확인, 토큰 검증이 있고(#590),
[대화](#대화)를 시작하고 읽는 길이 있다(만드는 순서 1). 한 번의 말(만드는 순서 2)의 첫 조각으로 [모델 목록](#모델-목록)과 대화의 모델이 있다.
결제 서버의 가격과 홀드, 스트리밍이 다음으로 붙는다([만드는 순서](../docs/architecture/chat-server.md#만드는-순서)).

정해 둔 값: 포트 `8005`, 토큰의 대상 `ai-trpg-chat`, DB 계정과 스키마 `chat`(테스트는 `chat_test`), 주소 `/api/v1/chat/`.

**대화의 핵심은 공용 코드 `shared/conversation-core` 에 있다.** 이 서버의 `app/conversation/` 에 모아 두었다가 story 서버와 함께 쓰려고 옮겼다(#591).
그 패키지는 이 서버의 코드(`app.*`)를 가져오지 않는다(그 패키지의 `tests/test_boundary.py`). chat 만의 것(카드의 모양, 호감도의 규칙, 그림)은 이 서버에 둔다.

## 실행

### 준비

루트의 [공용 인프라](../README.md)가 떠 있어야 한다. `chat` 계정과 스키마는 초기화 스크립트
(`docker/postgres/init/09-chat-role.sql`)가 만든다. 이 스크립트는 데이터 볼륨이 비어 있는 첫 기동 때만 실행된다.
스크립트가 생기기 전에 만든 볼륨이라면 한 번 직접 실행한다. 루트의 `.env`에 `CHAT_DB_PASSWORD`를 적고
컨테이너를 다시 만든 뒤(`docker compose up -d`), 저장소 루트에서 실행한다.
`trpg`는 루트 `.env`의 `POSTGRES_USER`와 `POSTGRES_DB` 값이다.

```
docker compose exec db psql -v ON_ERROR_STOP=1 -U trpg -d trpg -f /docker-entrypoint-initdb.d/09-chat-role.sql
```

초기화 스크립트, compose(`chat-migrate`, `chat-server`), 프록시의 `/api/v1/chat/`(스트리밍 경로의 버퍼링 끄기), 관문 CI, `.env` 도구는 인프라 쪽이 이 PR 에 얹는다.

### 설치와 실행

파이썬 3.13 과 [uv](https://docs.astral.sh/uv/) 가 있어야 한다.

```powershell
cd chat-server
copy .env.example .env
uv sync
uv run alembic upgrade heads
uv run uvicorn app.main:app --port 8005 --reload
```

`.env`의 `DATABASE_URL`에 `chat` 계정의 비밀번호(루트 `.env`의 `CHAT_DB_PASSWORD`)와 포트(`POSTGRES_PORT`)를 적는다.

인증 서버 8000, 게임 서버 8001, 게시판 서버 8002, 결제 서버 8003, 알림 서버 8004, chat 서버 8005, asset 서버 8006, story 서버 8007 이다.
`http://127.0.0.1:8005/health` 가 `{"status":"ok"}` 를 돌려주면 서버가 뜬 것이고,
`http://127.0.0.1:8005/health/ready` 가 `{"status":"ok"}` 를 돌려주면 DB 까지 연결된 것이다.

compose 로 함께 띄울 때도 같은 `chat-server/.env` 를 쓴다. 주소(DB, 인증 서버의 공개키)만 compose 가 덮어쓴다.
바깥 주소는 프록시 하나(`http://127.0.0.1:8080/api/v1/chat/...`)이고 chat 서버의 포트는 열지 않는다.
이미지(`Dockerfile`)는 asset, 알림 서버의 것과 같은 모양이다(공용 코드를 `/shared` 에서 깐다). root 가 아닌 사용자(번호 10001)로 돌고, `.env` 와 테스트는 넣지 않는다.

## 설정

환경 변수나 `chat-server/.env` 에서 읽는다.

| 이름 | 기본값 | 뜻 |
| --- | --- | --- |
| `DATABASE_URL` | 없음(필수) | DB 접속 주소(`postgresql+asyncpg://chat:…@127.0.0.1:5432/trpg`). 적지 않으면 서버가 뜨지 않는다 |
| `DB_SCHEMA` | `chat` | 테이블이 놓이는 스키마. 테스트는 `chat_test`로 고정한다 |
| `DEBUG` | `false` | API 문서 화면(`/api/v1/chat/docs`)을 켠다 |
| `APP_ENVIRONMENT` | `development` | 로그의 `environment` 칸. 동작은 바꾸지 않는다 |
| `APP_VERSION` | `dev` | 로그의 `version` 칸. 배포할 때 git SHA 나 이미지의 버전을 넣는다 |
| `LOG_LEVEL` | `info` | 이 수준부터 로그를 남긴다(`debug`, `info`, `warning`, `error`) |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | 비어 있음(보내지 않음) | span 과 메트릭을 OTLP(HTTP)로 미는 수집기(Alloy)의 주소. `http://alloy:4318` 처럼 경로 없이 적는다([추적](#추적), [메트릭](#메트릭)) |
| `OTEL_METRIC_EXPORT_INTERVAL` | `15000` | 메트릭을 보내는 간격(밀리초, 1000 이상) |
| `AUTH_JWKS_URL` | 없음(필수) | 인증 서버가 공개키를 내주는 주소. 여기서 받은 키로 서명된 토큰을 믿는다 |
| `AUTH_SESSION_REVOCATIONS_URL` | `AUTH_JWKS_URL` 옆(`…/session-revocations`) | 인증 서버가 끊긴 세션의 목록을 내주는 주소(#274). `AUTH_JWKS_URL` 이 `/jwks` 로 끝나지 않으면 적어야 한다 |
| `JWT_ISSUER` | `ai-trpg-auth` | 토큰의 발급자(`iss`). 인증 서버의 `JWT_ISSUER`와 같아야 한다 |
| `JWT_AUDIENCE` | `ai-trpg-chat` | 이 서버의 이름. 토큰의 대상(`aud`)에 이 이름이 있어야 받는다 |
| `ASSET_URL` | 비어 있음(부르지 않음) | asset 서버의 주소(`http://127.0.0.1:8006`). 대화를 시작할 때 캐릭터의 판과 페르소나의 사본을 가져온다([asset 서버의 다른 서버에 내주기](../asset-server/README.md#다른-서버에-내주기)). 비우면 대화를 시작하지 못한다(503) |
| `ASSET_SECRET` | 비어 있음 | asset 서버에 보내는 요청에 서명하는 비밀. `asset-server/.env` 의 `CHAT_SERVER_SECRET` 과 같은 값. `ASSET_URL` 을 적었으면 32자 이상이어야 뜬다. 비밀값이다 |
| `ASSET_TIMEOUT_SECONDS` | `5` | asset 서버를 한 번 부르는 시간의 상한(초, 30 까지). 대화를 시작하는 사람이 기다린다 |
| `BILLING_URL` | 비어 있음(받지 않음) | 결제 서버의 주소(`http://127.0.0.1:8003`). 모델의 값을 가격 목록에서 읽고, 말 한 번에 홀드를 건다([모델 목록](#모델-목록)). 비우면 모델은 값 없이 보이고 말은 공짜다 |
| `BILLING_SECRET` | 비어 있음 | 결제 서버에 보내는 요청에 서명하는 비밀. `billing-server/.env` 의 `CHAT_SERVER_SECRET` 과 같은 값. `BILLING_URL` 을 적었으면 32자 이상이어야 뜬다. 비밀값이다 |
| `AUTH_SERVER_SECRET` | 비어 있음(받지 않음) | 인증 서버가 [탈퇴](#탈퇴)를 알릴 때 서명하는 비밀. `auth-server/.env` 의 `CHAT_SECRET` 과 같은 값. 적으면 32자 이상이어야 뜬다. 비밀값이다 |
| `NOTIFICATION_URL` | 비어 있음(보내지 않음) | [신고](#신고)의 처리를 넣는 알림 서버의 주소. compose 가 `http://notification-server:8004` 를 넘긴다. 비우면 발송함에 적기만 한다 |
| `NOTIFICATION_SECRET` | 비어 있음 | 알림 서버에 넣을 때 서명하는 비밀. `notification-server/.env` 의 `CHAT_SERVER_SECRET` 과 같은 값. 주소를 적었으면 32자 이상이어야 뜬다. 비밀값이다 |
| `NOTIFICATION_TIMEOUT_SECONDS` | `5` | 알림 서버를 부를 때 기다리는 시간. 넘기면 다시 보낸다 |
| `BILLING_TIMEOUT_SECONDS` | `5` | 결제 서버를 한 번 부르는 시간의 상한(초, 10 까지). 게임 서버와 같다 |
| `OPENAI_API_KEY`, `ANTHROPIC_API_KEY`, `GEMINI_API_KEY`, `ZAI_API_KEY`, `DEEPINFRA_API_KEY`, `XAI_API_KEY` | 비어 있음 | 모델 목록의 창구마다의 키. 비밀값이다. 키가 없는 창구의 모델로 말을 보내면 503 `provider_unavailable` 이다. 공급자가 내주는 값이라 `tools/fill_env.py` 가 만들지 않는다. 게임 서버와 다른 키(사용 한도를 따로 거는 키)를 권한다 |
| `OPENAI_BASE_URL` 등 `*_BASE_URL` | 게임 서버와 같다 | 창구의 주소. `LLM_BASE_URL` 은 모델 목록의 `local` 창구 모델에만 쓴다. 컨테이너로 띄우면 compose 가 루트 `.env` 의 `GAME_LLM_BASE_URL`(없으면 이 PC 의 Ollama)로 덮는다 |
| `LLM_TIMEOUT_SECONDS` | `120` | 모델을 한 번 부르는 시간의 상한(초, 600 까지). 흘려 받는 답이 다 올 때까지다 |
| `CHAT_OUTPUT_LIMIT` | `1024` | 말 한 번의 답의 길이의 상한(토큰). 가격표의 출력 단계(`o0`)가 약속하는 길이다 |
| `CHAT_CONTEXT_CHARS` | `12000` | 모델에 보내는 지난 말의 양의 상한(글자). 최근 말부터 채운다. 가격표의 입력 단계(`i0`)가 약속하는 양이다 |
| `CHAT_TEMPERATURE` | `0.9` | 글의 다양함(0~2). 받지 않는 모델에는 보내지 않는다 |
| `SUMMARY_MODEL` | 비어 있음(요약하지 않음) | [굴리는 요약](#굴리는-요약)의 모델(모델 목록의 이름표). 싼 모델을 쓴다. 사용자에게 팔지 않는(꺼 둔) 모델도 된다. 원가는 서비스가 낸다 |
| `SUMMARY_AFTER_MESSAGES` | `8` | 창 밖으로 밀려난 말이 마지막 요약 뒤로 이만큼(2~200) 쌓이면 요약한다 |
| `SNAPSHOT_PROVIDER`, `SNAPSHOT_MODEL` | `off`, `gemini-nano-banana-2.1` | [장면 그림](#장면-그림). `gemini` 는 Nano Banana(`GEMINI_API_KEY`), `comfyui` 는 곁의 ComfyUI(`COMFYUI_URL`, `COMFYUI_CHECKPOINT`, 개발·시험용), `fake` 는 테스트용. 가격표 이름은 `chat.image.` 뒤에 모델 이름의 점을 붙임표로 바꾼 것(`chat.image.gemini-nano-banana-2-1`) |
| `EMBEDDER` | `off` | [로어북](#로어북)의 뜻으로 찾기. `off` 면 상시와 키워드만, `llm` 이면 임베딩 모델을 부른다(`fake` 는 테스트용). 이름은 trpg-server 와 같다 |
| `EMBEDDING_MODEL`, `EMBEDDING_BASE_URL` | `bge-m3`, 비어 있음 | 임베딩 모델의 이름과 주소(OpenAI 와 같은 모양, `/embeddings` 앞까지). `llm` 이면 둘 다 있어야 뜬다 |
| `EMBEDDING_TIMEOUT_SECONDS`, `EMBEDDING_DIMENSIONS` | `30`, 비어 있음 | 임베딩을 한 번 부르는 시간의 상한(벡터를 만들 때), 벡터의 길이(적으면 맞는지 본다) |
| `REDIS_URL` | 비어 있음(메모리로 셈) | [요청 수 제한](#요청-수-제한)을 세는 Redis(`redis://redis:6379/2`, DB 2 가 chat 의 몫). 비우면 서버 안의 메모리로 센다(서버가 하나일 때만 맞다) |
| `REDIS_TIMEOUT_SECONDS` | `0.5` | Redis 를 한 번 부르는 시간의 상한. 넘으면 막지 않고 통과시킨다 |
| `LIMITS_ENABLED` | `true` | 요청 수 제한을 켠다(테스트가 끈다) |
| `LIMIT_KEY_PREFIX` | `chat:limit` | Redis 의 키의 앞부분 |
| `GENERATION_LIMIT`, `GENERATION_WINDOW_SECONDS` | `20`, `60` | 모델을 부르는 요청을 한 사람이 이 시간(초) 안에 이만큼까지 |
| `WRITE_LIMIT`, `WRITE_WINDOW_SECONDS` | `120`, `60` | 모델을 부르지 않는 쓰기를 한 사람이 이 시간(초) 안에 이만큼까지 |
| `TRANSCRIPT_LIMIT`, `TRANSCRIPT_WINDOW_SECONDS` | `10`, `600` | [대화 기록 내려받기](#기록-내려받기)를 한 사람이 이 시간(초) 안에 이만큼까지 |
| `CHAT_SUGGESTIONS` | `true` | [다음 답 추천](#다음-답-추천). 답 끝에 선택지 셋을 같은 호출에서 받는다. 출력이 조금 는다. 끄면 카드에 지시를 넣지 않는다 |

`tools/fill_env.py` 가 `ASSET_SECRET` 과 `BILLING_SECRET` 을 짝(asset 서버, 결제 서버의 `CHAT_SERVER_SECRET`)과 같은 값으로 채운다.
compose 는 서버에 두 주소를 주고, 마이그레이션(`chat-migrate`)에서는 두 주소와 비밀을 비운다(설정의 검사가 "주소는 있고 비밀이 없다"로 막지 않게).
서버만 쓰는 설정을 더해 그 검사가 마이그레이션에도 걸리면 `chat-migrate` 에서 같이 비운다.
환경 변수는 다른 서버와 같은 이름을 쓰고 머리(`CHAT_`)를 붙이지 않는다. 머리는 다른 서버의 설정에 들어가는 값(`CHAT_SERVER_SECRET`)에만 붙인다.

## 상태 확인

| 주소 | 무엇을 보나 | 답 |
| --- | --- | --- |
| `GET /health` | 프로세스가 살아 있는가. DB 는 보지 않는다 | 200 `{"status":"ok"}` |
| `GET /health/ready` | DB 에 3초 안에 닿는가 | 200 `{"status":"ok"}`, 닿지 않으면 503 `{"status":"unavailable"}` |

둘 다 HEAD 도 받는다. 503 에는 원인을 싣지 않는다(오류 문구에 DB 의 주소와 계정이 들어 있다). 원인은 로그에 오류의 종류만 남긴다.
`/health` 는 `/api/v1/` 밖이라 프록시가 바깥에 열지 않는다.

## API

| 방법 | 주소 | 하는 일 | 인증 |
| --- | --- | --- | --- |
| GET | `/api/v1/chat/me` | 토큰의 주인(`{"user_id"}`, 인증 서버의 `public_id`). 토큰 검증이 이어졌는지 보는 가장 작은 주소다(게임 서버의 `GET /me` 와 같다) | access 토큰 |
| GET | `/api/v1/chat/models` | 대화에 고를 수 있는 [모델](#모델-목록)들과 말 한 번의 값(`{free, items}`). 켜져 있고 은퇴하지 않았고 결제 서버가 팔고 있는 것만. 회사, 이름표 순서. 가격 목록을 받지 못하면 503 `prices_unavailable` | access 토큰 |
| POST | `/api/v1/chat/conversations` | [대화](#대화) 시작. 201. `{character_id, start?, persona_id?, model?}`. 대화 하나(읽기와 같은 모양)를 돌려준다 | access 토큰 |
| GET | `/api/v1/chat/conversations` | 내 대화의 목록(`{items, total}`). 최근에 말한 것부터. `limit`, `offset`, `character_id`(asset 서버의 캐릭터 id) | access 토큰 |
| GET | `/api/v1/chat/conversations/{id}` | 대화 하나. 가져온 판과 페르소나, 시작 상황, 모델, 지금 가지의 말들(첫 말부터, 말마다 `alternatives` 와 `suggestions`), 가지 끝의 [상태](#장소와-소지품)(`state`), [참고 자료](#참고-자료)를 켰는지(`references_enabled`), 답을 쓰는 중인지(`generating`) | access 토큰 |
| POST | `/api/v1/chat/conversations/{id}/messages` | [말 보내기](#한-번의-말). `{content, edit_of?}`. 바로 SSE 로 답한다(`turn`, `delta`, `done` 또는 `failed`). `edit_of` 는 [내 말 고치기](#고치기) | access 토큰 |
| POST | `/api/v1/chat/conversations/{id}/actions` | [행동](#장소와-소지품). 이동 `{kind: "move", place}`, 쓰기 `{kind: "use", item}`, 건네기 `{kind: "give", item, words?}`, 시간 보내기 `{kind: "wait"}`. 바로 SSE 로 반응을 받는다. 할 수 없으면 422(`no_map`, `place_not_found`, `already_there`, `not_connected`, `item_not_found`, `not_held`) | access 토큰 |
| GET, POST | `/api/v1/chat/conversations/{id}/notes` | [기억 메모](#기억-메모)들(먼저 쓴 것부터), 더하기 `{text}`(201). 가득 차면 409 `notes_full` | access 토큰 |
| GET | `/api/v1/chat/conversations/{id}/summary` | 지금 가지의 [굴리는 요약](#굴리는-요약)(읽기만, `{text, covered_up_to, created_at}`). 아직 없으면 `null` | access 토큰 |
| PATCH, DELETE | `/api/v1/chat/conversations/{id}/notes/{note_id}` | 메모 고치기 `{text}`, 지우기(204). 없으면 404 `note_not_found` | access 토큰 |
| POST | `/api/v1/chat/conversations/{id}/notes/{note_id}/accept` | [요약이 제안한 메모](#요약이-제안하는-메모) 받아들이기(200). 가득 차면 409 `notes_full` | access 토큰 |
| GET | `/api/v1/chat/conversations/{id}/bookmarks` | [책갈피](#책갈피)들(나중에 단 것부터, `{message_id, note, role, excerpt, created_at}`) | access 토큰 |
| PUT, DELETE | `/api/v1/chat/conversations/{id}/bookmarks/{message_id}` | 책갈피 달기 `{note?}`(이미 있으면 메모만 바꾼다), 떼기(204, 달지 않았어도). 다른 대화의 말은 404 `message_not_found`, 가득 차면 409 `bookmarks_full` | access 토큰 |
| GET | `/api/v1/chat/conversations/{id}/shortcuts` | 그 대화에서 고를 수 있는 [단축어](#단축어)(`{name, description, source}`, 캐릭터의 것(`work`) 다음 내 것(`mine`)). 본문은 싣지 않는다 | access 토큰 |
| POST | `/api/v1/chat/messages/{id}/snapshot` | 그 답의 [장면 그림](#장면-그림)을 그린다. 홀드를 건 뒤 202(`drawing`). 사람의 말은 422 `not_drawable`, 그리는 중이면 409 `snapshot_in_progress`, 크레딧이 모자라면 402, 만들지 않는 서버·팔지 않는 가격표면 503 `snapshot_unavailable` | access 토큰 |
| GET | `/api/v1/chat/snapshots` | 내 다 그린 [장면 그림](#장면-그림)들(갤러리, `?limit=&offset=`, 최근에 만든 것부터). 한 장마다 `{id, image_id, conversation_id, conversation_title, work_name, message_id, created_at}`(`work_name` 은 캐릭터의 이름). 지운 대화와 볼 수 없는 등급의 것은 뺀다 | access 토큰 |
| DELETE | `/api/v1/chat/snapshots/{id}` | 내 [장면 그림](#장면-그림) 한 장을 지운다. asset 의 그림을 먼저 지우고 기록을 지운다(204). 돈은 돌려주지 않는다. 그리는 중이면 409 `snapshot_in_progress`, 청구를 정리하는 중이면 409 `snapshot_settling`, 남의 것·지운 대화의 것은 404 `snapshot_not_found`, asset 이 안 되면 503 `asset_unavailable`(기록은 남아 다시 지울 수 있다) | access 토큰 |
| GET | `/api/v1/chat/snapshots/price` | [장면 그림](#장면-그림) 한 장의 값(`{available, credits, tier, promo}`). 그림 provider 가 없거나 가격표가 팔지 않으면 `available` 이 거짓이다(단추를 숨긴다). 결제 서버 없이 돌면 값이 null 이다. 가격 목록을 받지 못하면 503 `prices_unavailable` | access 토큰 |
| GET | `/api/v1/chat/conversations/{id}/snapshots` | 그 대화의 장면 그림들(`{id, message_id, status, image_id, code, created_at}`, 만든 차례). `drawing` 이면 다시 읽는다 | access 토큰 |
| PATCH | `/api/v1/chat/messages/{id}` | [상대의 말 고치기](#고치기). `{content}`. 고친 말을 돌려준다. 사람의 말이면 422 `not_editable` | access 토큰 |
| POST | `/api/v1/chat/messages/{id}/reports` | [캐릭터의 답 신고](#신고). `{reason, description?}`. 201. 사람의 말은 422 `not_reportable`, 두 번째는 409 `already_reported` | access 토큰 |
| GET | `/api/v1/chat/admin/message-reports` | 운영자: 열린 신고의 목록(`minor` 먼저, 오래된 것부터, 대화의 글은 없다). 운영자가 아니면 404 | access 토큰(운영자) |
| GET | `/api/v1/chat/admin/message-reports/{id}?reason=` | 운영자: 신고 하나와 굳힌 글. 사유 필수, 볼 때마다 감사 기록 | access 토큰(운영자) |
| PUT | `/api/v1/chat/admin/message-reports/{id}/outcome` | 운영자: 처리 `{outcome: actioned \| dismissed, reason}`. 204. 이미 처리했으면 409 `already_handled` | access 토큰(운영자) |
| POST | `/api/v1/chat/messages/{id}/regenerate` | [다시 생성](#다시-생성-멈추기-대안). 그 말에 다시 답한다. SSE 의 모양은 말 보내기와 같다. 인사말은 422 `not_regenerable`, 없는 말은 404 `message_not_found` | access 토큰 |
| POST | `/api/v1/chat/messages/{id}/continue` | [이어서 출력](#이어서-출력). 끊긴 답(`partial`)에 이어 쓴다. SSE. 끊긴 답이 아니거나 지금 가지의 끝이 아니면 422 `not_continuable` | access 토큰 |
| POST | `/api/v1/chat/generations/{id}/stop` | [멈추기](#다시-생성-멈추기-대안). 204. 받은 만큼 저장한다. 멈출 것이 없으면 404 `generation_not_running` | access 토큰 |
| PUT | `/api/v1/chat/conversations/{id}/branch` | [다른 대안 보기](#다시-생성-멈추기-대안). `{message_id}`. 바뀐 대화를 돌려준다. 답을 쓰는 중이면 409 `generation_in_progress` | access 토큰 |
| PUT | `/api/v1/chat/conversations/{id}/model` | 대화의 모델 바꾸기. `{model}`. 바꾼 모델을 돌려준다. 고를 수 없으면 422 `model_unavailable` | access 토큰 |
| PUT | `/api/v1/chat/conversations/{id}/references` | [참고 자료](#참고-자료) 켜기와 끄기. `{enabled}`. `{enabled}` 를 돌려준다. 판이 허용하지 않는데 켜면 422 `references_not_allowed` | access 토큰 |
| GET | `/api/v1/chat/conversations/{id}/transcript` | [기록 내려받기](#기록-내려받기). `?format=md`(기본), `html`, `txt`. 지금 가지의 말들을 파일 하나로. 없거나 볼 수 없는 대화면 404 | access 토큰 |
| DELETE | `/api/v1/chat/conversations/{id}` | 지우기. 204. 지운 시각만 적는다 | access 토큰 |
| GET | `/api/v1/chat/gallery` | 내가 연 [이벤트 씬](#이벤트-씬)(`{items: [{character_id, scene_id, unlocked_at}], total}`). 최근에 연 것부터. `character_id`(asset 서버의 캐릭터 id), `limit`, `offset` | access 토큰 |
| GET | `/api/v1/chat/achievements` | 그 캐릭터에서 내가 받은 [업적](#업적)들(`?character_id=`, 받은 차례. `{achievement_id, name, description, image_id, earned_at, conversation_id}`) | access 토큰 |
| GET | `/api/v1/chat/achievements/mine` | 내가 받은 [업적](#업적) 전부(`?limit=`(1~100, 기본 20)`&offset=`). 모든 캐릭터의 것을 받은 때가 늦은 것부터, `{items: [{character_id, character_name, achievement_id, name, description, image_id, earned_at, conversation_id}], total}`. 캐릭터의 이름은 내가 가져온 마지막 판의 것이고 없으면 null | access 토큰 |
| GET | `/api/v1/chat/achievements/rates` | 그 캐릭터의 [업적](#업적)마다 받은 사람의 수와 대화한 사람의 수(`?character_id=`, `{players, items: [{achievement_id, earned_count}]}`) | 없음 |
| GET | `/api/v1/chat/service/stats/character-starts` | 캐릭터(asset 의 id)마다 대화를 시작한 수 `{recent_days: 7, items: [{work_id, total, recent}]}`(#985). asset 서버가 한 시간마다 받아 가 랭킹을 만든다. 지운 대화도 센다. 프록시는 밖에서 받지 않는다(404) | asset 서버의 서명(`ASSET_SECRET`) |
| POST | `/api/v1/chat/service/users/{public_id}/withdrawal` | [탈퇴](#탈퇴) 알림 받기. `{withdrawn_at}`. 200 `{"status": "processed"}`. 프록시는 밖에서 받지 않는다(404) | 인증 서버의 서명 |

**스트리밍(정한 것).** 말을 보내는 `POST /api/v1/chat/conversations/{id}/messages`, `POST /api/v1/chat/messages/{id}/regenerate`, `/continue`(모두 만들었다)가
바로 SSE(`text/event-stream`)로 답한다. 응답에 `X-Accel-Buffering: no` 를 싣고 15초 조용하면 하트비트(`: heartbeat`)를 끼운다. 끊겨도 서버는 생성을 끝까지 저장하고,
앱은 다시 들어와 저장된 말을 읽는다. 공용 코드의 `StreamRoutes` 로 span 과 요청의 시간 메트릭에서 빼고 `sse_*` 로 센다(`app/main.py` 의 `STREAMS`).

### 대화

캐릭터 하나와의 대화다(docs/architecture/chat-server.md 의 만드는 순서 1). `app/conversations/`, asset 서버를 부르는 것은 `app/assets/`.
한 번의 말(스트리밍, 과금)은 다음 조각이다.

**시작하기.** 캐릭터와 시작 상황만 고르고 들어간다(2026-10-20).

1. asset 서버에서 그 캐릭터의 **마지막 판**과 페르소나의 사본을 가져온다. 이 서버의 비밀(`ASSET_SECRET`)로 서명하고 사용자의 토큰을 그대로 넘긴다.
   쓸 수 있는 캐릭터인지는 asset 서버가 판단한다. 가져온 판의 등급은 이 서버도 한 번 더 본다(`allowed_ratings`).
2. 판의 시작 상황 가운데 `start`(0 부터, 기본 0) 번째를 고른다. 없으면 422 `start_not_found`(`starts` 에 판의 시작 상황의 수).
   제목, 상황, 시작 시각(`hour`, 1일째 몇 시. 판에 없으면 정오)을 대화에 복사해 둔다.
3. 판의 사본, 대화, 페르소나의 사본, 첫 말(캐릭터의 인사말)을 한 트랜잭션에서 저장한다. 인사말이 비어 있으면 첫 말이 없다.

| `persona_id` | 쓰는 페르소나 |
| --- | --- |
| 보내지 않음 | 지난번(가장 최근에 시작한) 대화의 것을 다시 가져온다. 그사이에 고쳤으면 새 revision 이다. 지난번에 없었거나 지워졌으면 없이 시작한다 |
| `null` | 없이 시작한다 |
| id | 그 페르소나. 없거나 남의 것이면 404 `persona_not_found` |

| asset 서버의 답 | 이 서버의 답 |
| --- | --- |
| 404(없다, 남의 비공개, 게시한 적 없음, 볼 수 없는 등급) | 404 `character_not_found` |
| 403 `adult_content_required`(자기 캐릭터인데 등급을 쓸 수 없다) | 403 `adult_content_required` |
| 닿지 못함, 시간 초과, 401, 5xx, 모양이 틀린 답, `ASSET_URL` 이 없음 | 503 `asset_unavailable`, `Retry-After: 5`. 다시 시도하지 않는다(사람이 다시 누른다) |

| `model` | 쓰는 모델 |
| --- | --- |
| 보내지 않음 | 지난번(가장 최근에 시작한, 지운 것도) 대화의 것. 지난번에 없었거나 이 대화에 고를 수 없으면 없이 시작한다 |
| `null` | 없이 시작한다. 말을 보내기 전에 고른다 |
| 이름표 | 그 모델. 이 대화에 고를 수 없으면 422 `model_unavailable`, 결제 서버의 가격 목록을 받지 못했으면 503 `prices_unavailable` |

어느 경우든 실패하면 아무것도 저장하지 않는다.

**모델.** 대화마다 하나다(`conversations.model_slug`, 모델 목록의 이름표). 고를 수 있는 모델은 켜져 있고 은퇴하지 않았고
결제 서버가 팔고 있는 것이고, 성인 등급의 대화(가져온 판의 등급)에는 그중 `allows_adult` 가 참인 것만이다. 고르거나 바꿀 때 한 번 본다.
그 뒤 모델이 꺼지거나 은퇴하거나 판매가 멈춰도 대화는 그 모델을 가리킨 채로 두고, 읽기와 목록의 `model.usable` 이 거짓이 된다.
화면이 다시 고르게 한다. 서버는 몰래 다른 모델로 바꾸지 않는다(TRPG 와 같은 원칙). 바꿔도 목록의 차례(최근에 말한 것부터)는 그대로다.
은퇴일과 원가의 날은 UTC 의 오늘로 본다.
결제 서버의 가격 목록을 받지 못했고 받아 둔 것도 없을 때: 사람이 고르거나 바꾸는 모델은 503 이다(값을 모르는 모델을 고르게 하지 않는다).
지난번 모델로 시작하는 것과 읽기는 그대로 된다. 값을 모르면 팔고 있다고 보고, 말을 보낼 때 결제 서버가 다시 본다.

- **사본.** 판의 사본(`characters`)은 사람마다, 판마다 하나다. 같은 판으로 여러 번 시작해도 하나를 함께 쓴다. 동시에 시작해도 하나만 남는다(`ON CONFLICT DO NOTHING`).
  가져온 뒤 바뀌지 않는다. 원본이 바뀌어도 그대로이고, 새 판과 새 설정을 알리는 것은 다음 조각이다.
- **장르**(판의 형식 9, `app/genres.py`). 대화의 시작과 읽기의 `character.document.genre` 에 캐릭터의 장르를 늘 싣는다. 화면이 대화(C3)의 테마를 고른다.
  값의 목록은 asset 서버(`asset-server/app/genres.py`)가 지킨다. 이 서버는 글자인지만 본다. 사본에는 받은 그대로 둔다.
  형식 9 전에 가져온 사본에는 장르가 없다. 그 판으로 대화를 다시 시작하면 asset 이 준 판의 장르를 사본에 채운다(그 판의 앞 대화도 함께 채워진다).
  그때까지는 기본 장르(`fantasy`, story 와 같다)를 싣는다. 읽을 때 asset 서버를 부르지 않는다.
- **DB 연결.** 지난번 페르소나를 읽은 뒤 트랜잭션을 닫고 asset 서버를 부른다. 바깥을 기다리는 동안 연결을 쥐지 않는다(연결의 몫이 5 + 5 다).
- **목록과 읽기.** 내 것만, 지우지 않은 것만, 볼 수 있는 등급(가져온 판의 등급)만 나온다. 나머지는 404 다.
- **가지.** 말은 트리다(`parent_id`). 대화는 지금 보고 있는 가지의 끝(`active_leaf_id`)을 가리키고, 읽을 때 재귀 쿼리로 끝에서 첫 말까지만 읽는다.
  가지 안의 차례는 시각이 아니라 깊이로 정한다(한 트랜잭션의 말들은 시각이 같다).
- **지우기.** 지운 시각만 적는다. 말과 사본은 남는다. 탈퇴할 때의 처리는 인증 서버의 알릴 곳에 chat 을 더하는 PR 이 정한다.
- 표의 모양은 설계 문서(docs/architecture/chat-server.md 의 "데이터의 모양")와 같다. 대화가 캐릭터의 사본을 바로 가리킨다(잇는 표가 없다).
  chat 은 캐릭터가 하나이고 story 는 자기 스키마에 자기 표를 둔다. 생성 중 표시(`generating_since`)는 말을 보내는 길을 만들 때 더한다.

### 모델 목록

대화에 쓸 수 있는 언어 모델들이다. `app/catalog/`. 게임 서버의 모델 목록(`trpg-server/app/catalog/`)을 줄여 옮겼다.
표를 읽는 쿼리, 찾기, 파일을 들여오기는 세 서버가 함께 쓰는 공용 코드 [catalog-core](../shared/catalog-core/README.md)에 있다(#1266). 표(ORM 과 마이그레이션)와 이 서버만의 스위치는 여기 있다.

**원본은 파일 하나다**(`shared/ai-core/src/ai_core/model_catalog.toml`, #499). 게임 서버와 같은 파일을 이 서버의 표에 들여온다.
모델을 넣고, 칸을 고치고, 원가를 더하고, 날짜판과 은퇴일을 바꾸는 것은 파일을 고쳐 PR 로 올리고 `scripts.models sync` 로 들여온다.
들여오는 규칙은 게임 서버와 같다([게임 서버의 모델 목록](../trpg-server/README.md#모델-목록)). 새 모델은 꺼진 채 들어가고,
날짜판이 바뀌면 기록을 남기고 끈다. 파일에 없는 표의 모델은 지우지 않는다(대화와 청구 기록이 가리킨다).

이 서버만의 스위치는 둘이다. 파일에 없고 이 표에서 바꾼다.

| 칸 | 뜻 |
| --- | --- |
| `enabled` | 켜져 있나. 오늘의 원가가 있고 은퇴하지 않은 모델만 켠다. 게임 서버와 따로 켠다 |
| `allows_adult` | 성인 등급의 대화에 쓸 수 있나. 공급자의 약관을 확인하고 성인 평가 장면을 통과한 뒤에 켠다([설계의 성인 콘텐츠](../docs/architecture/chat-server.md#성인-콘텐츠)). 약관이 성적인 콘텐츠를 막는다고 확인된 창구(`anthropic`, `gemini`)의 모델은 켜지 못한다(`adult_refused`). 전체 이용가의 대화에는 그대로 쓴다 |

게임 서버와 다른 것: 회사의 대체 모델(`vendor_fallback`)이 없다. chat 은 모델이 끝나도 몰래 바꾸지 않고 사람이 고른다.
**값.** 판매가(말 한 번에 몇 크레딧)는 결제 서버의 가격표(`chat.<이름표>.i0.o0`)가 정한다. 이 서버는 받은 값을 붙여 보여 줄 뿐이고,
실제로 빠지는 값은 홀드를 걸 때 결제 서버가 정한다. `app/billing/` 은 게임 서버의 것에서 결제 서버를 부르는 부분만 옮겼다(나중에 server-core 로 올린다).

- 가격 목록(`GET /api/v1/billing/service/prices`, 서명)을 받아 두고 1분쯤마다 버전(ETag)으로 다시 묻는다. 결제 서버는 이 서버의 머리(`chat`)의 줄만 낸다.
  받지 못하면 마지막 목록을 쓰고 경고를 남긴다. 한 번도 받지 못했으면 503 `prices_unavailable`(`Retry-After: 30`)이다.
- 모델 목록 API 의 값 칸은 게임 서버의 서술 모델 목록과 같다: `credits`(글자, 결제 서버 없이 돌면 null), `tier`(`premium` 이면 골드로만 낸다),
  `promo`(행사가), `next`(예약된 바뀜. `credits` 가 null 이면 그때부터 팔지 않는다). 예약의 시각이 지나면 다시 받기 전에도 스스로 갈아 끼운다.
- 홀드, 확정, 반환, 연장(공용 코드의 `server_core/billing/http_billing.py`)은 말을 보내는 PR 이 쓴다. 부를 때마다 `billing_calls_total` 을 센다.
- `BILLING_URL` 이 비면 받지 않는다(`free`). 모델은 값 없이 모두 보이고, 홀드는 언제나 잡힌 것으로 본다.

창구와 생각의 방식, 출력 상한의 칸은 표의 CHECK 로도 막는다. ai-core 의 목록(`catalog_contract`)에 값이 늘면 이 서버에도 마이그레이션이 필요하다.
`alembic check` 는 CHECK 의 차이를 보지 못해서, 테스트(`tests/test_catalog_sync.py`)가 표의 CHECK 와 계약의 목록을 맞대어 본다.

#### 관리 명령

관리 화면이 생기기 전까지 이것으로 들여오고, 켜고 끈다. `chat-server` 폴더에서 돌린다. 설정(`.env`)의 DB 를 쓰고 서버를 띄우지 않아도 된다.

```powershell
uv run python -m scripts.models sync --dry-run
uv run python -m scripts.models sync
uv run python -m scripts.models sync --file ..\shared\ai-core\src\ai_core\model_catalog.toml
uv run python -m scripts.models list
uv run python -m scripts.models list --on 2026-12-01
uv run python -m scripts.models show glm-5-3
uv run python -m scripts.models enable glm-5-3
uv run python -m scripts.models disable glm-5-3
uv run python -m scripts.models adult glm-5-3 --allow
uv run python -m scripts.models adult glm-5-3 --forbid
```

| 명령 | 하는 일 |
| --- | --- |
| `sync` | 파일을 들여온다. `--file` 이 없으면 설치된 ai-core 에 든 파일이다. `--dry-run` 은 바뀔 것만 보인다 |
| `list` | 모든 모델과 그날의 원가(입력/출력, USD, 백만 토큰당). 성인 등급의 대화에 쓰는 모델에는 `성인` 이 붙는다 |
| `show` | 모델 하나. 받는 것, 원가들, 날짜판을 바꾼 일 |
| `enable`, `disable` | 켜고 끈다. 지우지 않는다 |
| `adult --allow`, `adult --forbid` | 성인 등급의 대화에 쓰게 하거나 쓰지 않게 한다. 끄면 그 모델을 고른 성인 대화는 `usable` 이 거짓이 된다 |

거절되면(없는 모델, 원가가 없음, 은퇴함, 약관이 막는 창구, 파일이 틀림) 까닭을 찍고 1 로 끝난다. 일은 `app/catalog` 의 함수가 하고, 명령은 찍기만 한다.

### 한 번의 말

사람의 말을 받아 모델의 답을 흘려보낸다(설계의 "한 번의 말이 지나가는 길"). `app/turns/`, chat 과 story 가 함께 쓰는 부분은 공용 코드 `shared/conversation-core`(창, SSE, 흘려보내기).

| 차례 | 하는 일 | 실패하면 |
| --- | --- | --- |
| 1 | 대화와 모델을 본다. 차례를 잡는다(`conversations.generating_since` 의 조건부 UPDATE, 한 대화 한 생성). 사람의 말과 기록(`generations`, `pending`)을 한 트랜잭션에 저장한다 | 404, 409 `model_required`, 422 `model_unavailable`, 409 `generation_in_progress`. 아무것도 저장하지 않는다 |
| 2 | 모델을 부를 provider 를 고른다(ai-core 의 `ModelRouter`, 모델 목록대로) | 503 `provider_unavailable`(키가 없다), 422 `model_unavailable` |
| 3 | 홀드를 건다(`chat.<이름표>.i0.o0`, 이름표 `chat:gen:<기록의 id>`) | 402 `credit_short`, 402 `gold_required`, 422 `model_unavailable`(팔지 않는다), 503 `billing_unavailable` |
| 4 | SSE 를 시작하고, 따로 도는 작업이 모델을 부른다. 받는 대로 `delta` 로 흘린다 | 이 뒤의 실패는 SSE 의 `failed` 다 |
| 5 | 받은 만큼 답을 저장하고 차례를 놓는다. 가지의 끝이 답이 된다 | 글자 없이 실패하면 답을 저장하지 않는다(`failed`) |
| 6 | 답이 있으면 확정, 없으면 반환한다 | 결제 서버가 받지 못하면 청구 정리가 마저 한다 |

2, 3 에서 거절하면 사람의 말은 남는다(응답의 `message_id`). 설계의 "모자라면 말은 저장하되 생성하지 않는다"다. 차례는 놓고 기록은 `declined` 다.

| 끝 | 답 | 청구 |
| --- | --- | --- |
| 다 받았다 | `complete` | 확정 |
| 길이 상한에서 잘렸다, 도중에 끊겼다(공급자의 오류) | 받은 만큼 `partial`. [이어서 출력](#이어서-출력)으로 이어 쓴다 | 확정(설계의 과금 표) |
| 글자 없이 실패했다, 빈 답이다 | 없다(SSE `failed`, `code` 는 `timeout`, `status_429`, `empty` …) | 반환 |
| 사람이 멈췄다 | 받은 만큼 `partial`(없으면 없다, SSE `failed` 의 `stopped`) | 바로 확정이나 반환 |
| 서버가 꺼지며 멈췄다 | 받은 만큼 `partial`(없으면 없다) | 다음에 뜬 서버의 청구 정리가 확정이나 반환 |

- **끊겨도 끝까지.** 모델을 부르는 것은 응답과 따로 도는 작업이다(`app.state.turns`). 사람이 앱을 닫아도 끝까지 돌아 저장하고 확정한다.
  서버가 꺼질 때(lifespan)는 도는 작업을 멈추고, 각 작업은 받은 만큼 저장한 뒤 멈춘다.
- **같은 실패를 되풀이하지 않는다.** 저절로 다시 부르지 않고 다른 모델로 넘어가지 않는다. 사람이 다시 생성한다.
- **차례.** 15분(`GENERATION_STALE`, 모델의 시간 상한보다 길다)이 지난 차례는 서버가 도중에 꺼진 것으로 보고 다음 말이 다시 잡는다.
- **모델에 보내는 것.** 카드(지킬 것, 캐릭터, 사용자 페르소나, 시작 상황. 빈 칸은 뺀다)와 지금 가지의 최근 말(`CHAT_CONTEXT_CHARS` 안, 마지막 말은 늘)이다.
  요약([굴리는 요약](#굴리는-요약)), [기억 메모](#기억-메모), [로어북](#로어북), 장소와 소지품([장소와 소지품](#장소와-소지품))이 카드에 들어간다.
- **청구 정리**(`app/turns/settler.py`, 5초마다). 확정할 것과 돌려줄 것을 맡긴다. 맡기지 못하면 5초, 10초 … 5분 뒤로 미룬다.
  `pending`, `held` 인 채로 15분이 지난 것(서버가 꺼졌다)은 돌려준다. 결제 서버가 받아들이지 않으면 `failed` 로 두고 로그에 남긴다(사람이 본다).
- **원가.** 기록에 토큰 수와 그날의 단가로 센 원가(`cost_usd`)를 남긴다. 판매가가 원가를 넘는지 볼 때 쓴다.
- 요청 수의 제한은 [요청 수 제한](#요청-수-제한)에 있다. 한 대화 한 생성과 크레딧과 함께 상한이 된다.

### 다시 생성, 멈추기, 대안

대화는 트리다(`messages.parent_id`). 같은 부모 아래의 말들이 서로의 대안이고, 대화가 지금 보는 가지의 끝(`active_leaf_id`)이 하나 있다.

- **다시 생성**(`POST /messages/{id}/regenerate`). 캐릭터의 답이면 그 부모(사람의 말) 아래에, 사람의 말이면(답을 못 받았다) 그 말 아래에 새 답을 쓴다.
  사람의 말은 새로 저장하지 않는다. 모델에는 그 사람의 말까지의 가지가 간다(앞의 답은 보내지 않는다). 새 호출이라 새로 청구한다.
  나머지(차례, 홀드, SSE, 실패)는 말 보내기와 같다. `turn` 의 `user_message` 는 답할 사람의 말이다.
  가지의 끝은 새 답을 저장할 때 옮긴다. 거절되거나 글자 없이 실패하면 앞의 답이 그대로 보인다.
  인사말(부모가 없는 캐릭터의 말)은 카드가 쓴 글이라 다시 쓰지 않는다(422 `not_regenerable`).
- **멈추기**(`POST /generations/{id}/stop`). `turn` 의 `generation_id` 로 부른다. 공급자 호출을 끊는다(끊지 않으면 청구하지 않는 글에 원가가 든다).
  받은 만큼 `partial` 로 저장하고 바로 확정한다. 받은 글이 없으면 반환하고 SSE 는 `failed`(`stopped`)로 끝난다.
  사람이 멈추는 것은 모델을 부르는 일만 끊는다. 저장과 확정은 끊지 않는다. 서버가 꺼지며 멈추는 것(작업 전체의 취소)과 가른다.
  멈추는 스위치는 그 생성을 돌리는 서버의 메모리(`app.state.stops`)에 있다. 이 서버에 없으면 DB 로 내 생성이 도는 중인지(`pending`, `held` 이고 15분 안에 시작했다) 보고,
  그렇다면 PostgreSQL 의 NOTIFY 로 모든 서버에 알리고 204 다. 그 생성을 돌리는 서버가 듣다가 멈춘다(`server_core/stop_signals.py`, #674).
  알린 뒤에는 기다리지 않는다. 그 사이에 다 받았으면 아무것도 멈추지 않는다. 듣는 연결은 서버마다 풀 밖의 하나다.
- **대안 오가기.** 대화를 읽으면 지금 가지의 말마다 `alternatives`(같은 부모 아래의 말들의 id, 먼저 생긴 것부터, 이 말도 든다)가 실린다.
  화면이 "< 2/3 >" 를 그린다. 다른 대안을 고르면(`PUT /conversations/{id}/branch`) 그 말 아래에서 가장 나중에 생긴 말이 가지의 끝이 된다.
  보는 곳만 바꾸는 것이라 수정 시각(목록의 차례)은 그대로다. 답을 쓰는 중이면 바꾸지 않는다(409). 확인과 바꾸기를 한 문장으로 한다.
- **`generating`.** 대화가 차례를 쥐고 있으면 참이다(15분이 지난 차례는 아니다). 화면이 보내기와 다시 생성을 막고, 끝난 뒤 다시 읽는다.

### 그림 코드

캐릭터의 그림 목록(판의 형식 13, 이미지 코드 F28, `conversation_core/images.py`)을 대화에 쓴다.

- **지시.** `auto` 인 그림만 카드의 "[그림]" 에 `{img:코드} 설명` 으로 간다(40개까지). `manual` 인 그림은 제작자가 인사말이나 시작 상황에 직접 넣는다.
- **거르기.** 답을 저장할 때 `{img:…}` 가운데 이 캐릭터의 코드나 이름(대소문자 무시)인 것만 코드로 남기고, 모르는 것과 주소를 쓴 것은 지운다. 흘리는 글에는 남아 있을 수 있어 화면도 모르는 것은 그리지 않는다.
- 그림은 화면이 판의 사본(`character.document.images`)에서 찾아 그린다. 서버는 주소를 만들지 않는다.

### 표정 고르기

캐릭터 그림에 표정이 있으면 모델이 답마다 표정을 고른다(2026-10-23 유저 결정, `conversation_core/expressions.py`). 호출을 따로 하지 않는다.

- **지시.** 카드 끝(다음 답 추천의 지시 앞)에 "[표정]" 으로 "답의 맨 앞에 `<expression>표정</expression>` 를 쓰고 그 뒤에 본문을 쓴다"와 고를 수 있는 표정(기본과 지금 차림의 그림에 있는 표정)을 넣는다.
  고를 수 있는 표정이 없는 캐릭터면 지시를 넣지 않고 표식도 찾지 않는다.
- **맨 앞이다.** 글이 흘러나오기 시작할 때 그림을 바꾸려는 것이다(미연시처럼). 서버는 맨 앞의 몇 글자를 붙잡아 표식을 떼고,
  고를 수 있는 표정이면 SSE 의 `expression`(`{expression, sprite}`)을 첫 `delta` 보다 먼저 보낸다. 표식으로 시작하지 않으면 바로 흘린다.
- **검사.** 표정은 고를 수 있는 이름 가운데 하나여야 한다(대소문자는 가리지 않는다). 아니거나 "기본"이면 기본 표정이고 `expression` 메시지는 오지 않는다. 표식은 그래도 뗀다.
  표식이 60여 글자 안에 닫히지 않으면 표식이 아닌 것으로 보고 받은 그대로 둔다. 틀려도 오류로 만들지 않는다.
- **저장.** 답의 `expression` 에 고른 표정을 적는다(기본이면 `null`). 대화 읽기의 `state.sprite` 가 그 표정의 그림이 된다. 다시 생성하면 새 답이 새로 고른다.
- **이어서 출력**은 표정을 고르지 않는다. 끊긴 답의 표정을 그대로 둔다.

### 다음 답 추천

캐릭터의 답 끝에 사람이 이어서 할 만한 말 셋을 함께 받는다(`conversation_core/suggestions.py`). 누르면 입력칸을 채우고, 보내는 것은 사람이다.

- **같은 호출에서 받는다.** 카드의 맨 끝에 "본문을 다 쓴 뒤 새 줄에 `<suggestions>` 를 쓰고 그 아래에 한 줄에 하나씩 써라"를 넣는다.
  호출이 늘지 않아 원가가 거의 그대로다(출력이 조금 는다). 끄려면 `CHAT_SUGGESTIONS=false`.
- **본문만 흘린다.** 표식이 조각의 경계에 걸릴 수 있어서, 끝의 몇 글자(표식의 앞부분일 수 있는 것)는 다음 조각이 올 때까지 붙잡는다. 표식 뒤는 흘리지 않는다.
- **따로 저장한다.** 본문은 `content`, 선택지는 `suggestions`(`done` 의 말과 대화 읽기에 실린다). 다음 호출에는 본문만 간다. 섞으면 모델이 선택지를 흉내 낸다.
- **거른다.** 줄마다 하나. 번호, 글머리표, 감싼 따옴표를 떼고, 빈 것, 200자보다 긴 것, 같은 것을 뺀 뒤 셋까지. 형식이 깨지면 선택지만 줄거나 없어지고 오류로 만들지 않는다. 표는 넷 이상을 받지 않는다(CHECK).
- **잘린 답**(길이 상한)은 선택지를 버린다(줄이 잘렸을 수 있다). 끊기거나 멈춘 답도 본문만 저장한다. 표식만 쓴 답은 빈 답(`failed` 의 `empty`)이다.

### 장소와 소지품

캐릭터의 판에 지도(장소, 길, 처음 있는 장소)와 물건(물건, 시작 소지품)이 있으면 대화가 그 안에서 돈다(`app/world/`, 설계의 "장소와 소지품").
상태는 서버가 갖고 바꾼다. 모델은 바뀐 상태를 읽고 반응만 쓴다.

- **상태.** 지금 있는 장소(`place`), 대화를 시작한 뒤 흐른 시간(`minutes`), 사용자의 소지품(`inventory`), 가 본 장소(`visited`, 화면이 안개를 그린다),
  상대의 차림(`outfit`, 사용자가 건넨 옷), 호감도(`affection`, 아래), 지금 시각(`clock`)과 배경(`background`, [시각과 배경](#시각과-배경)), 캐릭터 그림(`sprite`, [캐릭터 그림](#캐릭터-그림)).
  처음에는 판의 시작 상태다. 지도가 없는 캐릭터면 장소가 없다(`null`).
- **말마다.** 상태는 바뀐 말(행동 말)에만 적는다(`message_states`, 매번 전체를). 나머지 말은 부모의 상태를 따르고, 지금의 상태는 가지의 끝에서 거슬러 올라가 읽는다.
  그래서 다시 생성하거나 앞 가지로 가면 그 가지의 상태가 된다. 되돌리기가 가지를 바꾸는 것으로 끝난다.
- **이동**(`POST /conversations/{id}/actions`, `{kind: "move", place}`). 지금 있는 곳과 길로 바로 이어진 곳만 간다(길은 양쪽으로).
  행동 말(`role` 이 `action`, "카페에 갔다. 15분이 걸렸다.")과 바뀐 상태를 저장하고, 모델의 반응을 흘려보낸다. 반응을 받으니 한 번 청구한다.
  갈 수 없으면 422 이고 아무것도 저장하지 않는다. 홀드가 거절되면 행동 말과 상태는 남는다(사람의 말과 같다). 반응은 다시 생성으로 받는다.
- **쓰기**(`{kind: "use", item}`). 가진 물건만 쓴다. 쓰면 없어지는 물건(판의 `consumable`, 음식 등)은 하나 줄고, 아니면(우산 등) 남는다(물건마다 정한다).
- **건네기**(`{kind: "give", item, words?}`). 가진 물건을 하나 상대에게 건넨다. 옷(`kind` 가 `clothing`)이면 상대가 입는다(차림에 한 번만 든다).
  `words` 는 덧붙이는 한마디다. 행동 말 아래에 사람의 말로 붙고, 반응은 그 한마디에 답한다(행동과 말이 한 턴, 한 번 청구).
  SSE 의 `turn` 에서 `user_message` 가 한마디, `action` 이 그 위의 행동 말이다. 한마디가 없으면 `user_message` 가 행동 말이고 `action` 은 `null` 이다.
- 수가 0 이 되면 소지품에서 빠진다. 가지고 있지 않으면 422 `not_held`, 판에 없는 물건이면 422 `item_not_found` 다.
- **모델에 보내는 것.** 카드에 "[지금]" 블록(시각, 장소와 설명, 갈 수 있는 곳과 시간, 소지품, 상대의 차림, 호감의 단계)이 들어간다. 시각이 늘 있으므로 블록도 늘 있다. 행동 말은 "[행동] …"으로 사람의 차례에 간다. 모델이 이 표시를 흉내 내 답의 맨 앞에 쓰면, 흘린 글과 저장하는 글 모두에서 표시만 뗀다(`turns/echo.py`, F29. 그 줄의 나머지는 남긴다. 이어서 출력에는 하지 않는다).
- **호감도**(`app/world/affection.py`). 판에 호감도가 있으면 시작 값에서 출발해, 사용자의 행동(건넸다, 갔다, 썼다)에 제작자가 적은 규칙대로 엔진이 바꾼다(0~100 으로 자른다).
  "처음 한 번만" 규칙은 그 가지에서 한 번만 걸린다(걸린 규칙을 상태에 적는다). 대화의 내용으로는 [모델의 제안](#모델의-제안)을 거쳐서만 움직인다.
  모델에는 단계 이름만 간다("사용자에 대한 호감: 친구"). 응답의 `affection` 은 `{display, value, stage, stage_index, stages}` 이고,
  단계로 보이는 캐릭터(`display` 가 `stage`)는 `value` 가 `null` 이다(숫자를 내려보내지 않는다). 호감도를 더하기 전에 적힌 상태는 시작 값으로 읽는다.
- 규칙은 `app/world/` 에 두고, TRPG 와 함께 쓸 때 `shared/` 로 뽑는다.

#### 모델의 제안

모델이 답 끝에 호감도의 변화, 선물, 이동을 제안하고 서버가 검증해 반영한다(#676, 2026-10-23 유저 결정, `conversation_core/changes.py`, `app/world/proposals.py`).
다음 답 추천처럼 같은 응답에서 받는다. 따로 부르지 않는다(정액 과금이 깨진다).

- **지시.** 지금 할 수 있는 것이 있으면 카드의 "[상태 바꾸기]" 에 그것만 적는다. 없으면(호감도도, 줄 물건도, 이어진 길도 없다) 지시가 없다.
  모델은 본문 뒤에 `<changes>` 를 쓰고 한 줄에 하나씩 쓴다. 선택지의 블록과 차례는 상관없다. 본문은 어느 표식이든 처음 나온 것 앞까지이고, 블록은 흘리지 않는다.

| 줄 | 받아들이는 때 | 바뀌는 것 |
| --- | --- | --- |
| `affection +2` | 판에 호감도가 있고 `model_step`(asset 의 판, 기본 3)이 0 보다 크다 | ±`model_step` 으로 자르고 0~100 안으로 자른다. 사용자가 "호감도를 올려라"라고 시켜도 이 상한을 넘지 않는다 |
| `give rose` | 판의 물건 가운데 `giftable` 이고 이 가지에서 아직 받지 않은 것 | 소지품에 하나 더한다. 받은 것으로 적는다(상태의 `received`, 같은 물건은 한 가지에서 한 번) |
| `move park` | 지금 있는 곳과 길로 바로 이어진 곳 | 사용자의 이동과 같다(시간이 흐르고, 가 본 곳, 호감도의 규칙) |

- **검증.** 할 수 있는 것은 답을 쓰기 전의 상태로 정하고, 지시와 같은 것으로 받아들인다. 모양이 틀린 줄, 할 수 없는 것은 버리고 로그만 남긴다(사람에게는 보이지 않는다).
  같은 종류가 여럿이면 처음 것이다. 한 답에 셋이 다 오면 선물, 이동, 호감도의 차례다.
- **칩.** 받아들인 것만 답의 `changes` 에 실린다(`done` 의 말과 대화 읽기): `{kind: "affection", rising, delta}`, `{kind: "gift", item}`, `{kind: "move", place, minutes}`.
  단계로 보이는 캐릭터면 `delta` 가 `null` 이다(숫자를 내려보내지 않는다). 흘린 글과 확정된 결과가 어긋나면(상한에 잘림, 없는 장소) 화면은 칩과 상태를 믿는다.
- **상태.** 바뀐 상태는 그 답에 적는다(`message_states`). 다시 생성한 답은 제 상태이고, 앞 가지로 돌아가면 그 가지의 상태다. 차례를 쥔 동안에는 상태가 바뀌지 않는다.
- **버리는 때.** 길이 상한에서 잘린 답, 끊기거나 멈춘 답은 제안을 버린다. [이어서 출력](#이어서-출력)이 다 끝나면 그때 받아들인다.
- 모델의 이동으로는 [이벤트 씬](#이벤트-씬)이 나오지 않는다(답을 이미 썼다). 호감도의 단계가 조건인 이벤트 씬은 다음 행동에서 맞춘다.
- 모델의 제안을 끄는 설정은 없다. 제작자가 `model_step` 을 0 으로 두거나 줄 수 있는 물건을 두지 않으면 그 종류는 꺼진다.

#### 이벤트 씬

캐릭터의 판에 이벤트 씬(asset 의 판 형식 5, 6. CG)이 있으면, 사용자가 행동해 조건이 맞을 때 그 답에 이벤트 씬이 붙는다(#669, `app/world/scenes.py`, 화면 명세 C3).

- **조건.** 그 장소에 갔다(`reach_place`, 이번 행동이 그 장소로의 이동), 그 물건을 처음 건넸다(`give_item`, 이번 행동이 그 물건을 건넨 것),
  호감도가 그 단계 이상이다(`affection_stage`, 행동 뒤의 값). 말만 주고받아서는 상태가 바뀌지 않으므로 새로 맞는 것이 없다.
- **한 가지에서 한 번.** 나온 이벤트 씬은 상태의 `shown` 에 적는다(가지를 바꾸면 그 가지의 것이다). 다른 가지에서는 다시 나온다.
- **어디에 붙나.** 답하는 말(행동 말, 건넬 때 한마디를 덧붙였으면 그 한마디)의 `event_scene` 에 이벤트 씬의 id 를 적는다.
  그 말에 대한 답(다시 생성한 대안까지)이 그림 창에 그 이벤트 씬을 띄운다. SSE 의 `turn` 의 `user_message` 와 대화 읽기의 말에 실린다.
- **모델에 보내는 것.** 그 답을 쓰는 차례에 "[지금]" 에 "장면: …"(이벤트 씬의 장면 설명, 없으면 제목)이 간다. 다시 생성하거나 이어 써도 간다.
- **한 행동에 여럿.** 판의 차례로 첫 것이 답에 붙고, 나머지도 나온 것으로 적고 연 것으로 센다(사건이 지나가면 다시 오지 않는다).
- **연 기록**(`scene_unlocks`, `app/gallery/`). 해금 대상(`collectible`)인 이벤트 씬이 처음 나오면 계정에 적는다. 사람, 캐릭터(asset 의 id), 이벤트 씬마다 한 줄이고 처음 연 시각이 남는다.
  대화를 가리키지 않아 가지를 바꾸거나 대화를 지워도 남는다. 탈퇴하면 지운다. 해금 대상이 아닌 것은 나오기만 한다.
- 조건이 없는 이벤트 씬을 모델이 고르는 길은 다음 단계다.

#### 캐릭터 그림

그림은 셋이다(2026-10-23 유저 결정). 캐릭터 그림(배경이 투명한 서 있는 그림), 배경, 이벤트 씬(CG)이다. 보통의 장면은 배경 위에 캐릭터 그림을 겹친다(화면의 일).
이벤트 씬이 붙은 답에서는 이벤트 씬이 둘을 대신한다. 서버는 상태의 `sprite` 로 지금 띄울 캐릭터 그림을 고른다(`app/world/sprites.py`).

- **차림.** 상대가 입은 옷(상태의 `outfit`) 가운데 가장 나중에 입은 것부터, 그 차림의 그림이 있는 것이다. 없으면 처음 차림(차림이 빈 그림)이다.
- **표정.** 가지에서 가장 뒤의 캐릭터의 답이 고른 표정([표정 고르기](#표정-고르기))의 그림이다. 그 차림에 그 표정의 그림이 없으면 기본 표정(빈 글), 그것도 없으면 그 차림의 첫 그림이다.
- 맞는 그림이 없으면 `null` 이다(화면은 대표 그림으로 대신하거나 캐릭터 없이 그린다).

#### 시각과 배경

대화는 고른 시작 상황의 시각(1일째 `hour` 시)에서 시작한다. 이동(길의 시간)과 시간 보내기로 흐른다(#668, `app/world/clock.py`).

- **시각.** 시작 시각(대화의 `start_hour`)에 상태의 흐른 시간(`minutes`)을 더한 것이다. 응답의 `clock` 은 `{day, hour, minute, time_of_day}` 이다.
  따로 적지 않고 계산하므로 서로 어긋날 일이 없다. 모델에는 "시각: 2일째 저녁 18:30" 으로 간다.
- **시간대**는 다섯이고 경계는 TRPG 와 같다(2026-10-22 유저 결정): 새벽(`dawn`) 4시, 아침(`morning`) 7시, 낮(`day`) 11시, 저녁(`evening`) 17시, 밤(`night`) 21시. 4시 전은 밤이다.
- **시간 보내기**(`{kind: "wait"}`, 2026-10-22 유저 결정). 다음 시간대가 시작하는 시각까지 흐른다. 밤이면 다음 날 새벽 4시다.
  행동 말("시간을 보냈다. 저녁이 되었다.")을 붙이고 반응을 받는다(한 번 청구). 지도가 없어도 되고 막는 까닭이 없다. "하루 마치기"는 두지 않는다.
- **배경**(`background`). 지금 장소의 그 시간대의 배경, 없으면 장소의 기본 배경, 그것도 없거나 장소가 없으면 `null` 이다. 화면이 같은 규칙을 다시 짜지 않게 서버가 고른다.
  기본 배경의 색감만 바꿔 시간대를 보이는 연출은 화면의 일이다(나중).
- 시작 시각을 더하기 전에 만든 대화는 정오에 시작한 것으로 본다.

### 기억 메모

상대가 기억할 것을 사용자가 적고 고치는 짧은 글이다(`app/memory/`, 설계의 "기억"의 셋째 층, 화면 명세 C5). 대화마다 따로 있다.

- 모델의 카드에 "[기억]" 으로 늘 간다(시작 상황 뒤, 장소와 소지품 앞). 틀린 기억을 사람이 바로잡는 길이다.
- 하나에 300자, 대화 하나에 스물까지다. 늘 모델에 가는 글이라 입력의 양을 지킨다. 더할 때 대화의 행을 잠그고 세어 동시에 더해도 넘지 않는다.
- 답을 쓰는 중에도 고칠 수 있다. 고친 것은 다음 말부터 간다. 호출이 아니라 청구하지 않는다.
- 출처(`source`)는 사용자가 쓴 것(`user`)과 [요약이 제안한 것](#요약이-제안하는-메모)(`summary`)이다.
  제안은 받아들이기(`accepted_at`) 전에는 `pending: true` 이고 모델에 가지 않으며 스물에 들지 않는다.
- 가지와 상관없다(대화 하나에 하나의 목록). 대화를 지우면(행) 함께 지워진다.

### 굴리는 요약

최근 대화의 창(`CHAT_CONTEXT_CHARS`)에 들지 못하고 밀려난 앞부분을 싼 모델로 요약한다(`app/memory/summaries.py`, `summarizer.py`, 설계의 "기억"의 둘째 층).

- **언제.** 말 한 번이 끝나면(멈추지 않았으면) 그 대화를 한 번 본다. 밀려난 말이 마지막 요약 뒤로 `SUMMARY_AFTER_MESSAGES` 개 쌓였으면 요약한다.
  앞의 요약과 그 뒤의 말을 합쳐 새 요약을 쓴다(굴린다). 응답과 따로 돌아 사람은 기다리지 않는다.
- **어디에 붙나.** 요약은 밀려난 마지막 말에 붙는다(`summaries.message_id`, 첫 말부터 그 말까지의 요약). 대화는 트리라서 첫 말부터 어느 말까지의 길은 하나뿐이다.
  그래서 앞 가지로 돌아가도 그 가지에 있는 말의 요약을 쓰면 맞다. 버리고 다시 만들 일이 없다. 원본 말은 늘 남는다.
- **모델에 보내는 것.** 밀려난 말 가운데 가장 뒤의 요약이 카드에 "[앞의 줄거리]" 로 간다(시작 상황 뒤, 기억 메모 앞). 창 안의 말에 붙은 요약은 보내지 않는다(겹친다).
  그 요약 뒤에서 창 앞까지의 말은 다음 요약이 생길 때까지 빠진다.
- **원가.** 서비스가 낸다. 청구하지 않고 요약의 행에 모델, 토큰, 원가를 적는다. `SUMMARY_MODEL` 을 비우면 요약하지 않는다(창만 쓴다).
- **실패.** 로그(`chat.summary`)만 남기고 대화는 이어진다. 다음 말 한 번이 끝나면 다시 본다. 모델이 빈 글을 주면 적지 않는다.
- 한 대화에 한 번에 하나만 돈다. 서버 사이로는 대화의 `summarizing_since` 를 조건을 붙인 UPDATE 로 잡는다(말 한 번의 차례와 같은 방식, #674).
  다른 서버가 쓰는 중이면 쓰지 않고, 15분이 지난 차례는 넘겨받는다. 끝나면 놓되 넘겨받힌 차례는 두고, 목록의 차례(`updated_at`)는 바꾸지 않는다.
  모델을 부르는 동안 DB 연결은 쥐지 않는다. 그래도 같은 말의 요약이 둘 오면 먼저 쓴 것만 남는다. 서버가 꺼질 때 도는 요약을 멈춘다.
- 사람에게는 `GET /conversations/{id}/summary` 로 읽기만 보인다(화면 명세 C5).

### 요약이 제안하는 메모

요약을 쓰는 같은 호출에서 기억해 둘 만한 사실을 셋까지 받아 [기억 메모](#기억-메모)의 제안으로 적는다(#677).
따로 부르지 않아 원가가 늘지 않는다(요약의 출력 상한을 800 토큰으로 늘렸다).

- **받는 법.** 요약 끝에 `<notes>` 표식을 쓰고 한 줄에 하나씩 쓰게 한다. 서버가 표식 뒤를 떼어 낸다(줄거리에는 남지 않는다).
  번호와 글머리표, 따옴표를 떼고 빈 것, 300자를 넘는 것, 이미 있는 메모와 같은 것(빈칸과 대소문자를 가리지 않는다)을 뺀다.
  모델에는 이미 적힌 메모를 "[이미 적힌 기억]" 으로 함께 보내 같은 것을 다시 쓰지 않게 한다.
- **언제 버리나.** 길이 상한에서 잘린 요약이면 제안은 버린다(마지막 줄이 잘렸을 수 있다). 줄거리는 적는다.
- **얼마나.** 받아들이기를 기다리는 제안은 대화마다 열까지다. 넘으면 새 제안을 버린다. 대화의 행을 잠그고 세어 요약의 행과 한 트랜잭션에 적는다.
- **받아들이기와 버리기.** `POST /conversations/{id}/notes/{note_id}/accept` 로 받아들이면 다음 말부터 모델에 간다.
  그때 메모가 스물이면 409 `notes_full`. 이미 모델에 가는 메모면 그대로 돌려준다. 버리기는 지우기(`DELETE`)다. 고치면 제안인 채로 글만 바뀐다.
- 한 번에 적힌 제안끼리는 같은 시각이라 목록에서 그 안의 순서는 정해지지 않는다.
- 모델은 제안만 한다. 모델에 가는 것은 사람이 받아들인 것뿐이라 지어낸 기억이 저절로 굳지 않는다.

### 책갈피

대화의 말 하나에 책갈피를 단다(#982, `app/bookmarks/`). 긴 대화에서 좋았던 자리로 돌아가려고 다는 표시다. 모델에는 가지 않는다.

- 말 하나에 하나다. 다시 달면 메모만 바뀐다. 메모는 100자까지이고 비워도 된다. 대화마다 100개까지(넘으면 409 `bookmarks_full`, 이미 단 말의 메모는 바꾼다).
- 어느 가지의 말이든 단다. 그 자리로 가는 것은 [가지 고르기](#다시-생성-멈추기-대안)(`PUT /conversations/{id}/branch`, `message_id`)다. 다른 가지의 말이면 그 가지가 보인다.
- 목록에는 말의 역할과 앞부분(80자, 줄바꿈은 띄어쓰기)을 함께 싣는다. 모델을 부르지 않아 청구하지 않고, 답을 쓰는 중에도 된다. 쓰기는 요청 수 제한의 쓰기로 센다.
- 대화를 지우면(지운 시각) 같은 트랜잭션에서 뗀다. 말이나 대화의 행이 지워지면(탈퇴) 외래 키로 함께 지워진다.
- 스크린샷(고른 말들을 그림으로)은 화면이 만든다. 서버에 올리지 않는다.

### 단축어

사람의 말이 "/이름"으로 시작하면 정해 둔 연출의 글(본문)을 그 턴에만 붙인다(#981, `app/shortcuts/`). 단축어 자체는 asset 서버의 것이다.

- **찾는 차례.** 캐릭터의 판의 제작자 단축어(판 형식 10)가 먼저, 없으면 내 단축어(asset 의 `GET /service/chat/shortcuts`)다. 없는 이름이면 그냥 글이다.
  말의 맨 앞만 본다. 이름 뒤는 빈칸이나 말의 끝이다.
- **내 단축어를 부르는 때.** "/이름"으로 시작하는 말에만 asset 서버를 부른다. 차례를 잡기 전에 부른다(DB 의 연결을 쥐지 않는다). 죽어 있으면 캐릭터의 것만 쓴다.
- **붙는 자리.** 그 턴의 사람의 말 끝에 `[단축어] 본문` 으로 붙는다(400자까지). 카드(시스템 지시)에 넣지 않는다. 사람의 입력과 똑같이 다루고 상태(호감도, 소지품)를 바꾸지 못한다.
- **기록.** 말의 본문에는 적은 그대로(`/일기 …`) 남는다. 찾은 본문은 말에 따로 적어 두되(`shortcut_body`) 응답에 싣지 않는다.
  그 말에 다시 쓰기, 이어 쓰기를 하면 다시 붙는다. 다음 턴부터는 부른 이름을 뗀 글만 간다.
- 청구는 보통 턴과 같다(붙은 본문도 입력이다).

### 업적

제작자가 캐릭터에 다는 업적이다(판의 형식 11, [시나리오 업적 설계](../docs/architecture/achievements.md)의 "chat"). 스팀의 업적과 같다.
인증 서버의 활동 배지(출석, 본인인증, 초대)와는 다른 것이다. 업적을 적고 게시할 때 검사하는 것은 asset 서버의 일이다.

- **모양.** `{"id", "name", "description", "hidden", "image_id", "when": {"match", "items"}}` 의 목록이다. 조건 하나는 `{"kind", "target", "value", "count"}` 다.

  | 종류 | 칸 | 맞는 때 |
  | --- | --- | --- |
  | `visited_place` | `target`(장소) | 이 가지에서 그 장소에 가 본 적이 있다 |
  | `hold_item` | `target`(물건), `count` | 그 물건을 count 개 이상 가졌다 |
  | `received_item` | `target`(물건) | 이 가지에서 상대에게 그 물건을 받은 적이 있다 |
  | `affection_stage` | `value`(단계의 이름) | 호감도가 그 단계 이상이다 |
  | `scene_seen` | `target`(이벤트 씬) | 이 가지에서 그 이벤트 씬이 나왔다 |
  | `messages_at_least` | `count` | 이 가지에서 보낸 말(사람의 말)이 count 개 이상이다. 행동 말은 세지 않는다 |

  모르는 종류는 맞지 않는다. 형식 10 까지의 판은 업적이 없다.
- **받기.** 답을 저장한 뒤 엔진이 그 답이 끝인 가지로 본다(`app/world/achievements.py`, `app/achievements/service.py`). 행동, 모델이 제안해 받아들인 상태의 변화, 보낸 말의 수가 모두 들어 있다.
  조건이 빈 업적은 주지 않는다. 다시 생성과 이어서 출력도 본다. 답의 저장과 따로인 트랜잭션이라 여기서 실패해도 답은 그대로 끝난다(다음 답에서 다시 본다).
- **한 번.** 사람마다, 캐릭터마다, 업적마다 처음 받은 것 하나다. 다른 대화에서 다시 채워도, 가지를 바꿔도 그대로다.
  받은 때의 이름, 받는 법, 그림을 함께 적는다(숨긴 업적도 받은 사람에게는 보인다). 두 대화가 함께 줘도 하나만 적히고 하나만 알린다.
- **알리기.** 처음 받은 업적은 그 답의 `done` 메시지의 `achievements`(`[{id, name, description, image_id}]`, 판의 차례)에 실린다.
- **달성률.** 대화한 사람은 그 캐릭터와의 대화에서 답을 한 번이라도 받은 사람이다(`character_players`). 이 표가 생긴 뒤부터 센다.
  `GET /achievements/rates` 는 수만 준다(로그인하지 않아도 본다). 업적의 이름과 차례, 숨긴 업적을 가리는 것은 캐릭터의 소개(asset 서버)가 한다.
  `GET /achievements/mine` 은 마이페이지의 "내 업적"이 읽는다. 모든 캐릭터의 내 기록을 받은 때가 늦은 것부터 주고, 캐릭터의 이름은 내가 가져온 그 캐릭터의 마지막 판에서 꺼낸다.
- 탈퇴하면 그 사람의 받은 업적과 대화한 기록을 지운다(달성률에서 빠진다). 대화를 지우면 받은 대화만 비운다.

### 장면 그림

캐릭터의 답 하나를 골라 그 장면을 그림 한 장으로 만든다(#983, `app/snapshots/`). 한 장마다 청구한다.

- **지시.** 서버의 상태로 만든다(`app/snapshots/prompt.py`). 판의 인물(이름, 나이, 성별, 소개의 글자), 그 답까지의 가지의 시각과 장소와 차림, 그 답과 그 답이 답한 사람의 말(앞의 몇 글자)이다. 모델이 글로 지어낸 상태를 쓰지 않는다. 맨 앞에 지킬 것(전체이용가, 글자 없음)을 둔다. 모든 등급에서 전체이용가로만 그린다.
- **차례.** 기록(pending)을 저장하고 홀드를 건 뒤 202 로 답한다. 그리는 일은 따로 돈다(공급자 → asset 서버에 맡기기 `POST /service/chat/images`). 됐으면 확정, 실패하거나 거절되면 돌려준다. 같은 실패를 저절로 되풀이하지 않는다.
- **한 대화에 하나.** 그리는 중인 것은 대화마다 하나다(부분 유일 색인). 서버가 그리는 도중에 꺼지면 정리 작업(`app/snapshots/settler.py`)이 10분 뒤 실패(`abandoned`)로 적고 돌려준다.
- **그림.** asset 서버의 그림이다. 다시 인코딩하고 주인만 본다(`GET /api/v1/asset/images/{image_id}`). 대화를 지우면 asset 에 지우라고 한다(못 지우면 로그만 남긴다).
- **참고 그림.** 캐릭터의 그림 하나(지금 차림의 기본 표정, 없으면 대표 그림)를 함께 넘겨 얼굴과 차림을 맞춘다(`app/snapshots/references.py`). 바이트는 asset 서버에서 사용자의 토큰으로 받는다(`GET /service/chat/images/{id}/content`, 그 사람이 볼 수 있는 그림만). 받지 못한 그림은 빼고 그리고, 참고 그림을 받지 않는 provider 에는 넘기지 않는다. 페르소나의 그림은 넘기지 않는다(실제 사람의 사진일 수 있다).
- **신고.** 그림만 따로 신고하지 않는다. 그 그림을 단 답을 [신고](#신고)한다.

### 로어북

캐릭터의 판에 복사된 로어북(asset 의 판 형식 8)에서 항목을 골라 카드의 "[로어북]" 에 넣는다(#672, `conversation_core/lorebook.py`).
원본은 asset 의 로어북이다. 대화를 시작할 때 판과 함께 사본에 남는다. 턴마다 asset 을 부르지 않는다.

- **고르는 법.** 상시(`constant`) 항목은 늘 넣는다. 나머지는 최근 말 넷(이번에 보낸 말과 건넬 때의 한마디를 포함한다)에 키워드가 나오면 넣는다.
  대소문자는 가리지 않고, 글자가 이어져 있으면 맞는다(조사가 붙어도 맞는다). 업계의 로어북(World Info)과 같은 방식이다(2026-10-23 유저 결정).
  [뜻으로 찾기](#뜻으로-찾기)를 켜면 키워드가 없어도 뜻이 가까운 항목을 더한다(하이브리드).
- **차례와 상한.** 상시가 먼저(판의 차례), 그다음 키워드가 가장 최근에 나온 것부터, 그 뒤에 뜻으로 찾은 것. 항목 여덟, 글자(이름과 내용) 2,000 까지. 들어가지 않는 항목은 건너뛰고 다음 것을 본다.
- **자리.** 카드에서 기억 메모 뒤, "[지금]" 앞이다. 항목마다 `- 이름: 내용` 한 줄이다. 고를 것이 없으면 블록이 없다.
- 상시와 키워드는 원가가 없다(모델을 따로 부르지 않는다).
- 로어북을 고쳐도 asset 에서 캐릭터를 다시 게시해야 새 판에 들어간다. 이미 시작한 대화는 그 판의 사본으로 돈다.

#### 뜻으로 찾기

키워드가 맞지 않아도 뜻이 가까운 항목을 찾는다(#672, `app/lore/`). `EMBEDDER` 가 `off` 면 하지 않는다(상시와 키워드만).

- **벡터 만들기**(`app/lore/indexing.py`). 대화를 시작하면 판의 사본에 든 항목을 이름, 키워드, 내용을 합친 글로 바꿔 벡터로 만든다(32개씩, 따로 돈다).
  사본(사람마다, 판마다 하나)마다 `lore_embeddings` 에 적고, 모델의 이름을 함께 적는다. 같은 사본은 한 번에 하나만 돈다. 사본을 지우면(탈퇴) 함께 지워진다.
  임베딩 모델을 부르는 동안 DB 의 연결을 쥐지 않는다. 실패하면 로그(`chat.lore_index`)만 남긴다.
- **찾기**(`app/lore/recall.py`). 말 한 번에 한 번, 모델을 부르기 직전(SSE 를 시작한 뒤)에 최근 말 둘(앞의 답과 이번 말)을 벡터로 바꿔
  그 사본의 항목들과 코사인 거리를 잰다. 0.45 안에서 가까운 것부터 셋, 이미 고른 것은 뺀다. 카드의 "[로어북]" 을 다시 만든다.
- **실패와 시간.** 3초 안에 끝나지 않거나 실패하면 상시와 키워드로 답한다(로그 `chat.lore_recall`). 사본의 벡터가 없거나 모자라면 그때 만들기를 맡긴다.
- **pgvector.** 벡터는 `extensions` 스키마의 pgvector 다. chat 계정이 그 스키마를 쓸 수 있어야 한다(`docker/postgres/init/09-chat-role.sql`).
  데이터가 이미 있는 볼륨이면 한 번 직접 준다: `docker compose exec postgres psql -U trpg -d trpg -c "GRANT USAGE ON SCHEMA extensions TO chat;"`
- **원가.** 같은 Ollama(로컬)를 쓰면 거의 없다. 외부 임베딩 API 를 쓰면 서비스가 낸다(청구하지 않는다).

### 참고 자료

미리 넣어 둔 바깥 자료(SRD 5.1, 위키백과)에서 지금의 대화에 맞는 줄을 골라 카드의 "[참고 자료]" 에 넣는다(#1338, `app/references/`).
제작자가 "갤리온"이라고만 적어도 모델이 생김새와 쓰임을 채우게 하려는 것이다. 대화 중에 웹을 찾지 않는다.
고르는 규칙, 표의 모양, 데이터 파일, 관리 명령의 몸통은 trpg, story 와 함께 쓰는 공용 코드다([reference-core](../shared/reference-core/README.md)).

- **켜기.** 둘 다 켜야 섞는다. 제작자가 캐릭터에 허용하고(asset 의 `references_allowed`, 판에 굳는다), 사람이 대화마다 켠다(`PUT .../references`, 처음에는 꺼져 있다).
  허용은 대화를 시작할 때 가져온 판의 사본을 본다. 제작자가 나중에 허용을 꺼도 그 판으로 시작한 대화는 그대로다. SRD 와 위키백과를 함께 켠다(2026-11-22 유저 결정).
- **고르는 법.** 찾는 글은 로어북을 뜻으로 찾는 글과 같다(최근 말 둘). 다른 이름(한국어 이름)이 글에 나온 줄을 먼저, 그다음 뜻이 가까운 줄(거리 0.45 안)을, 셋까지.
- **자리와 값.** 제작자의 로어북이 먼저다. 로어북의 글자 상한(2,000)에서 고른 항목이 쓰고 남은 만큼만, 그리고 1,500 자까지 넣는다. 그래서 입력이 늘지 않고 값을 더 받지 않는다(2026-11-22 유저 결정).
  카드에서 "[로어북]" 뒤, "[지금]" 앞이다. 줄마다 `- [몬스터|물건|상식] 이름: 글` 이다. 위키백과의 줄(`[상식]`)이 있으면 실제 세계의 나라, 인물, 연도를 쓰지 말라는 말이 붙는다.
- **실패와 시간.** 로어북을 뜻으로 찾은 다음, 모델을 부르기 직전에 찾는다. 3초 안에 끝나지 않거나 실패하면 참고 자료 없이 답한다(로그 `chat.reference_find`). `EMBEDDER` 가 `off` 면 찾지 않는다.
- **넣기와 벡터.** 운영자가 관리 명령으로 넣는다. 서버를 띄우지 않는다. 차례는 `load` 다음 `index` 다. 둘 다 여러 번 돌려도 된다.

  ```
  uv run python -m scripts.references load     # 공용 패키지에 실린 데이터 파일을 모두
  uv run python -m scripts.references index    # 벡터가 없는 줄의 벡터. 모델은 EMBEDDING_MODEL(서버가 찾는 것과 같아야 한다)
  ```

  표(`reference_entries`, `reference_embeddings`)는 주인이 없다. 탈퇴와 상관없고, 복사하지 않는다(로어북으로 옮기는 것은 trpg 에만 있다).

### 신고

자기 대화의 캐릭터의 답을 신고한다(#678, 2026-10-23 유저 결정). `app/reports/`, `app/operators/`. 캐릭터를 숨기는 것은 asset 의 운영자 API 다.

- **굳히기.** 사적 대화는 운영자가 읽지 않는다. 그래서 신고하는 순간 그 답과 앞의 말 여섯(지금 가지의 것), 캐릭터(asset 의 id, 판, 이름)와 모델을 신고에 굳힌다.
  운영자는 대화 전체를 열지 않고 이것만 본다. 뒤에 그 답을 고치거나 가지를 바꿔도 굳힌 글은 그대로다.
- **규칙.** 사유는 asset 의 캐릭터 신고와 같다(`spam`, `abuse`, `sexual`, `minor`, `illegal`, `other`, `other` 는 설명 필수). 캐릭터의 답만(사람의 말은 422 `not_reportable`),
  같은 답은 한 번만(409 `already_reported`, 유일 제약). 쓰기의 요청 수 제한을 받는다.
- **운영자 API**(`/admin/...`, 운영자가 아니면 404). 열린 신고의 목록은 `minor` 가 먼저, 그다음 오래된 것부터이고 대화의 글과 신고한 사람을 싣지 않는다.
  신고 하나를 보려면 사유(`reason`, 쿼리, 1~200자)가 필수이고, 보기 전에 감사 기록(`operator_reads`)을 저장한다. 없는 신고를 본 시도도 남는다.
  처리(`actioned`, `dismissed`)는 감사 기록(`operator_actions`)과 한 트랜잭션이다. 이미 처리했으면 409 `already_handled` 다. 두 기록은 덧붙이기만 한다(트리거).
- **알림.** 처리하면(받아들이든 아니든) 신고한 사람의 알림함에 `message_report.handled` 를 하나 넣는다. `payload` 는 신고한 때의 캐릭터 이름(`name`)뿐이다.
  결과, 사유, 대화의 글은 싣지 않는다(asset 의 캐릭터 신고와 같다). 열쇠는 `message_report.handled:<신고>` 다.
  처리와 한 트랜잭션에 발송함(`outgoing_notifications`, `app/notifications/`)에 적고, 알림 서버에는 뒤에서 5초마다 보낸다.
  발송함과 보내는 작업은 공용 코드에 있다([server-core 의 알림 보내기](../shared/server-core/README.md#알림-보내기)). 탈퇴하면 보내지 않은 알림을 지운다.
- **지우기.** 대화를 지운 것으로 적어도 신고는 남는다. 대화의 행이 지워지면(탈퇴) 함께 지워진다. 신고에 든 것은 신고한 사람의 대화라서다. 감사 기록은 남는다.

### 요청 수 제한

한 사람이 짧은 시간에 너무 많이 보내지 못하게 막는다(`app/limits/`, #671). "한 대화에 한 생성"과 크레딧만으로는, 대화를 여럿 열어 몰아 보내거나 청구하지 않는 요청을 많이 보내는 것을 막지 못한다.

| 제한 | 세는 요청 | 기본 |
| --- | --- | --- |
| 생성 | 말 보내기, 행동, 다시 생성, 이어서(모델을 부른다) | 60초에 20번 |
| 쓰기 | 대화 시작과 지우기, 모델과 가지 바꾸기, 상대의 말 고치기, 기억 메모 더하기·고치기·지우기·받아들이기 | 60초에 120번 |
| 기록 | [대화 기록 내려받기](#기록-내려받기). 없는 대화의 요청도 센다 | 10분에 10번 |

- 사람마다 센다(대상은 해시해서 키에 넣는다). 읽기와 멈추기는 세지 않는다. 넘으면 429 `too_many_attempts` 와 `Retry-After`(기다릴 초, 본문의 `retry_after`).
- 고정 구간이다(첫 요청에서 시작해 구간이 끝나면 처음부터). 올리기와 만료를 Lua 한 덩어리로 보낸다. 인증 서버, 게임 서버와 같은 방식이다.
- Redis 에 닿지 못하면 막지 않고 통과시키며 경고(`limits.unavailable`)를 남긴다. 대화를 막아서 잃는 것이 더 크다. 그래서 상태 확인(`/health/ready`)도 Redis 를 보지 않는다.
- 세는 곳과 규칙, 응답은 게임, story 와 함께 쓰는 공용 코드(`server_core/limits/`, #1266)에 있다. 무엇을 몇 번으로 셀지는 이 서버의 `app/limits/setup.py` 다.

### 고치기

고친 글이 다음 호출부터 모델에 간다. 둘 다 답을 쓰는 중이면 409 `generation_in_progress` 다.

| | 내 말 고치기 | 상대의 말 고치기 |
| --- | --- | --- |
| 주소 | 말 보내기에 `edit_of`(고칠 사람의 말의 id) | `PATCH /messages/{id}` |
| 하는 일 | 고칠 말의 부모 아래에 새 말을 붙이고 답을 받는다. 새 가지다. 원본과 그 답은 남아 대안으로 오간다 | 그 말을 그 자리에서 고친다. `edited` 가 참이 되고 선택지는 지운다(앞의 글에 맞춘 것이다) |
| 청구 | 답을 받으니 한 번 | 호출이 아니라 없다 |
| 안 되는 것 | 캐릭터의 말을 고르면 422 `not_editable` | 사람의 말이면 422 `not_editable`(원본을 남기려고 새 가지로만 고친다) |

- 상대의 말 고치기는 "답을 쓰는 중인가" 확인과 고치기를 UPDATE 한 문장으로 한다. 따로 하면 그사이 시작한 이어 쓰기가 끝나며 고친 글을 덮는다.
- 대화의 수정 시각(목록의 차례)은 바꾸지 않는다. 말한 것이 아니다. 내 말 고치기는 말을 보낸 것이라 바뀐다.
- 인사말도 고칠 수 있다(대화마다의 사본이다).
- 말 보내기는 가지의 끝을 차례를 잡은 뒤에 다시 읽는다. 그사이 다른 가지를 골랐으면 고른 가지에 붙는다.

### 이어서 출력

끊긴 답(`partial`. 길이 상한에서 잘렸거나, 도중에 끊겼거나, 멈췄다)에 이어 쓴다(`conversation_core/continuation.py`). 사람이 "이어서"를 누를 때만 한다. 저절로 하지 않는다.

- **지시로 시킨다.** 끊긴 답까지의 대화를 보내고, 맨 끝에 사람의 차례로 "끊긴 곳 바로 다음 글자부터 이어 써라(사용자의 말이 아니다)"를 붙인다.
  답을 미리 채워 이어 쓰게 하는 길이 공급자마다 있거나 없어서, 모든 공급자에서 똑같이 도는 쪽으로 했다. 대화가 사람의 말로 끝나야 받는 공급자도 있다.
- **되풀이한 앞부분은 뗀다.** 새 글의 앞이 끊긴 답의 끝(300자 안)과 8자 이상 겹치면 겹친 만큼 뗀다. 흘릴 때는 새 글이 끊긴 답의 어느 끝부분과 같게 이어지는 동안만 붙잡고, 어긋나면 바로 흘린다.
  끊긴 답이 문장 끝(마침표 등)에서 끊겼고 새 글이 빈칸 없이 시작하면 빈칸 하나를 끼운다(저장한 끊긴 답은 끝의 빈칸을 뺐다).
- **같은 말에 붙인다.** 새 말을 만들지 않는다. SSE 의 `turn` 에 `continues`(그 말의 id)가 실리고, `delta` 는 그 말 끝에 붙일 글, `done` 은 이어 붙인 그 말 전체다.
  다 쓰면 `complete` 가 되고 선택지가 붙는다. 또 끊기면 `partial` 로 남아 다시 이어 쓸 수 있다. 글 없이 실패하거나 거절되면 끊긴 답은 그대로다.
- **새로 청구한다.** 입력을 다시 보내고 원가가 또 든다(설계의 과금 표). 홀드와 확정, 멈추기, 차례는 말 보내기와 같다.
- **지금 가지의 끝만.** 끊긴 답 뒤에 말이 붙었거나 다른 가지를 보고 있으면 422 `not_continuable` 이다. 그 뒤의 말이 끊긴 답을 보고 쓴 것이라서다.
  가지의 끝은 차례를 잡은 뒤에 다시 읽는다(차례를 쥔 동안에는 가지를 바꾸지 못한다).

**미리 채우기를 재기(#675).** 공급자의 "답 미리 채우기"(대화를 끊긴 답으로 끝내 보내면 그 뒤를 이어 쓴다)를 쓸 수 있는지 실제 모델로 잰다. 모델마다 미리 채우기와 지금의 지시를 한 번씩 불러 실패의 까닭, 걸린 시간, 되풀이한 앞부분의 길이, 받은 글을 표로 찍는다. 키와 창구의 주소는 `.env` 에서 읽고, 모델은 ai-core 의 모델 목록 파일에서 찾는다(DB 를 쓰지 않는다. 꺼진 모델도 부른다). 모델마다 두 번 부르므로 값이 든다.

```
uv run python -m scripts.try_prefill claude-opus-5-5 gpt-6-luna gemma4:26b --out prefill.md
```

**잰 결과와 결정(2026-11-08, #675).** 미리 채우기는 붙이지 않고 지시를 그대로 쓴다. 지시로는 잰 모델 모두가 끊긴 곳에서 이어 썼고, 미리 채우기는 대부분의 모델에서 거절되거나 새 답을 처음부터 썼다.

| 모델 | 미리 채우기 | 지시 |
| --- | --- | --- |
| claude-opus-5-5 | 400 으로 거절(생각이 늘 켜진 모델) | 이어 씀, 되풀이 0 |
| claude-haiku-4-5 | 이어 씀, 되풀이 0 | 이어 씀, 되풀이 0 |
| gpt-6-luna | 끊긴 답을 고쳐 쓰며 처음부터 새로 씀 | 끊긴 답 전체(54자)를 되풀이한 뒤 이어 씀. 되풀이는 서버가 뗀다 |
| gemini-3-6-flash | 400 으로 거절(대화가 모델의 말로 끝난다) | 이어 씀, 되풀이 0 |
| gemma4(로컬, Ollama) | 새 답을 처음부터 씀 | 이어 씀, 되풀이 0 |
| qwen3.6 27b(로컬, Ollama) | 이어 썼으나 한 줄로 끝냄 | 이어 씀, 되풀이 0 |

- 미리 채우기가 제대로 된 것은 Haiku 4.5 하나다. 모델마다 길을 나누면 모델 목록의 칸과 고르는 코드만 늘어서 지시 하나로 둔다.
- GPT 는 지시를 받고도 끊긴 답을 그대로 되풀이한다. 되풀이를 떼는 규칙(끊긴 답의 끝 300자 안, 8자 이상 겹침)이 그것을 뗀다. 되풀이하면서 글을 조금 고치면(미리 채우기의 결과처럼) 떼지 못한다. 그런 일이 보이면 지시를 손본다.
- claude-sonnet-4-5 는 두 길 모두 404 였다(모델 목록의 은퇴일은 2026-11-30). 공급자가 일찍 내렸는지 계정에 그 모델이 열리지 않았는지는 확인하지 못했다.

### 기록 내려받기

내 대화를 파일 하나로 받는다(#617 의 chat 몫, `app/transcripts/`). TRPG 의 기록 내려받기와 같은 세 형식이다. 조각을 형식마다 쓰는 것은 공용 코드 `conversation_core/transcripts/` 다(#1266).

| 형식 | `format` | 모양 |
| --- | --- | --- |
| 마크다운 | `md`(기본) | 구분은 `##`, 시작 상황은 문단, 말은 인용(`> **이름**`), 한 줄의 일은 목록. 글 맨 앞의 `#` 은 글자로 남긴다 |
| HTML | `html` | 파일 하나로 열린다. 밖의 자원과 스크립트가 없고, 글은 모두 바꿔 쓴다(escape). 머리의 CSP 가 한 번 더 막는다 |
| 텍스트 | `txt` | 표시 문법이 없다. 말은 `이름:` 아래에 들여 쓴다 |

- **넣는 것.** 시작 상황(제목과 글), 지금 보고 있는 가지의 말(첫 말부터), 행동(서버가 쓴 글 그대로), 받아들인 상태의 변화(호감도, 받은 물건, 함께 간 곳), 이벤트 씬의 제목, 끊긴 답과 고친 답의 표시. 모두 대화 화면에서 본 것이다.
- **넣지 않는 것.** 다른 가지(대안), 다음 답 추천, 표정, 기억 메모와 요약, 모델에게만 가는 글(캐릭터의 설정, 로어북, 이벤트 씬의 설명). 다른 가지를 받으려면 그 가지를 보고(`PUT .../branch`) 다시 받는다.
- 사람의 말은 페르소나의 이름(없으면 "나"), 캐릭터의 말은 대화에 가져온 판의 이름으로 적는다. 호감도의 숫자는 숫자로 보이는 캐릭터에서만 적는다(화면과 같다).
- 대화 읽기와 같은 규칙으로 찾는다. 남의 대화, 지운 대화, 볼 수 없는 등급이면 404 다.
- 파일의 이름은 대화의 제목이다(`Content-Disposition` 의 `filename*`). `Cache-Control: no-store`, `X-Content-Type-Options: nosniff` 를 붙인다.
- 한 사람이 10분에 10번까지다([요청 수 제한](#요청-수-제한)의 "기록").

### 탈퇴

인증 서버가 유예(7일)가 지난 탈퇴를 알리면 그 사람의 것을 지운다(#670, [탈퇴 설계](../docs/architecture/withdrawal.md), `app/withdrawal/`).

- **지우는 것.** 대화(지운 것으로 적어 둔 것까지)와 딸린 것(말, 말마다의 상태, 요약, 기억 메모, 책갈피, 페르소나의 사본, 그 대화의 [신고](#신고)), 가져온 캐릭터의 판의 사본(과 로어북의 벡터), 연 이벤트 씬의 기록, 보내지 않은 알림이다. 한 트랜잭션이다.
- **남기는 것.** 청구 기록(`generations`)이다. 대화와 말을 가리키는 칸만 비운다(외래 키가 `SET NULL`, 2026-10-23 유저 결정).
  남는 것은 공개 ID, 모델, 토큰 수, 원가, 청구 상태, 홀드의 이름표이고 글은 없다. 결제 서버도 원장과 홀드를 공개 ID 로 남기므로 서로 맞추고 원가를 셀 때 쓴다.
- **받는 길.** `POST /api/v1/chat/service/users/{public_id}/withdrawal`, 본문 `{"withdrawn_at": "..."}`. 인증 서버의 비밀(`AUTH_SERVER_SECRET`)로 서명한다(`app/core/service_auth.py`).
  서명이 틀리거나 비밀이 비어 있으면 401, 본문의 모양이 틀리면 422 다(아무것도 지우지 않는다). 모르는 칸은 버린다.
- **멱등.** 지우고 200 `{"status": "processed"}` 다. 이미 지웠거나 이 서버에 그 사람의 것이 없어도 200 이다. 그 밖의 답이면 인증 서버가 다시 보낸다.
- 유예 동안은 토큰이 이 서버에 통하지 않으므로 지우는 사이에 새 말이 생기지 않는다. 요청 수 제한은 걸지 않는다(사람이 부르는 주소가 아니다).
- 보내는 쪽은 인증 서버의 워커(`auth-welcome-credits`)다. 인증 서버의 `CHAT_SECRET` 이 비어 있으면 보내지 않고 쌓아 둔다. 비밀을 적으면 그 전에 쌓인 것부터 나간다.
- 탈퇴하기 전에 대화를 남기려면 [기록 내려받기](#기록-내려받기)를 쓴다.

### 토큰 검증

공용 코드 `shared/server-core` 의 것(`server_core/auth/`)을 쓴다(#588). 알림 서버와 같다. 규칙의 설명은
[게임 서버의 토큰 검증](../trpg-server/README.md#토큰-검증)에 있다. 토큰의 주인(`CurrentUser`)에는 성인 등급(`adult_content`)과
운영자(`is_operator`)도 실린다. 성인 등급의 캐릭터와 대화를 거를 때 쓴다(`allowed_ratings`, 대화를 만들 때 한 번).

- 공개키: 처음 필요할 때 가져와 5분 기억한다. 모르는 `kid` 면 다시 가져오되 60초에 한 번만. 30분 넘게 못 가져오면 버리고 503.
- 끊긴 세션: 서버가 뜨자마자, 그 뒤 30초마다 인증 서버의 목록을 받는다. `ver` 가 그 사람의 `min_ver` 보다 낮은 토큰은 401.
- 토큰의 대상(`aud`)에 `ai-trpg-chat` 이 있어야 한다. 인증 서버의 `JWT_AUDIENCE` 기본값에 이 이름을 더하는 것은 인증 세션이 한다.
  그 전에 발급된 토큰에는 이 이름이 없어서 401 이다(access 토큰은 15분 뒤 저절로 맞는다).
  인증 서버의 `.env` 에 `JWT_AUDIENCE` 를 적어 둔 PC 는 그 줄에도 이 이름을 더한다.

## 로그

[관측 규격](../docs/observability.md)을 따른다. 공용 코드 `shared/server-core` 의 `server_core/observability/` 를 쓴다(#588).
이 서버의 이름(`chat-server`)은 설정(`app/core/config.py` 의 `service_name`)이 넘긴다. 공용 코드가 남긴 줄의 `logger` 는 `server_core.*` 다.

- 로그는 한 줄에 하나의 JSON 이다(`service`: `chat-server`). 표준 오류로 나간다.
- 요청마다 `X-Request-ID` 를 걸고 응답에 돌려준다. 요청이 끝나면 한 줄(`http.request`)을 남긴다. 주소는 경로의 틀로 적고 실제 값과 쿼리는 적지 않는다.
- 인증 서버를 부를 때 `traceparent` 로 추적을 이어 준다. span 을 내보내면 그 호출의 span 이 부모가 된다.
- 처리하지 못한 예외는 내부를 드러내지 않는 500 이다. 원인은 로그에 남는다. DB 주소, 토큰 같은 것은 로그에서도 가린다.

| `operation` | 언제 |
| --- | --- |
| `http.request` | 요청이 끝났다 |
| `auth.revocations_fetch` | 끊긴 세션의 목록을 받지 못했다(`warning`, `auth.revocations_unavailable`) |
| `charge.settle` | 청구 정리가 한 바퀴를 돌았다(맡긴 것이 있으면 `info`, 없으면 `debug`). 바퀴마다 `job_id`. 게임 서버와 같은 이름이다 |
| `chat.summary` | [굴리는 요약](#굴리는-요약)을 쓰지 못했다(`error`, `conversation_id`). 대화는 이어진다 |

## 추적

요청, 인증 서버를 부르는 것, 쿼리를 span 으로 남겨 `OTEL_EXPORTER_OTLP_ENDPOINT` 로 민다. 수집기가 Tempo 에 넘긴다.
규칙과 까닭은 [관측 규격](../docs/observability.md)의 "3. 추적"에 있다. 주소가 비어 있으면 span 이 생기지 않고 로그는 지금과 같다.

| span | 이름 | 코드 |
| --- | --- | --- |
| 요청 | `GET /api/v1/chat/me`(메서드와 경로의 틀). 상태 확인은 걸지 않는다 | `server_core/observability/request_spans.py` |
| 인증 서버를 부르는 것 | `HTTP GET` | `server_core/observability/http_spans.py` |
| 쿼리 | `db SELECT conversations`(종류와 테이블). 손으로 쓴 것은 `db SELECT` | `server_core/observability/db_spans.py` |
| 뒤의 작업 | 작업의 이름. 한 바퀴가 새 추적 하나다 | `server_core/observability/spans.py` 의 `job_span` |

- 로그의 `trace_id` 가 span 의 trace id 와 같다. 요청의 span 에는 `request_id`, 작업의 span 에는 `job_id` 를 싣는다
- 싣지 않는 것: 주소의 경로와 뒤의 값, 머리말, 본문, SQL 의 문장과 값, 예외의 글. 쿼리가 실패하면 SQLSTATE 만 적는다
- 요청이나 작업 밖의 쿼리와 호출(끊긴 세션의 목록을 30초마다 받는 것)은 span 을 걸지 않는다
- 뒤의 작업을 감싸는 틀(`job_span`, `job_scope`, `measured_job`)은 아직 쓰는 곳이 없다. 요약과 임베딩을 서버 안의 바퀴(loops)로 돌릴 때 쓴다. 테스트는 `tests/jobs.py` 의 바퀴로 본다
- span 은 따로 도는 스레드가 묶어서 보낸다. 서버가 꺼질 때 남은 것을 보낸다(5초 안). 수집기가 죽어 있어도 요청은 영향을 받지 않는다

## 메트릭

요청, DB, 뒤의 작업을 세어 `OTEL_EXPORTER_OTLP_ENDPOINT` 로 15초마다 민다. 수집기가 Prometheus 에 넘긴다.
이름과 label 은 [관측 규격](../docs/observability.md)의 "메트릭"에 있다. 주소가 비어 있으면 세기만 하고 보내지 않는다.

| 메트릭 | label | 세는 곳 |
| --- | --- | --- |
| `http_server_requests_total`, `http_server_request_duration_seconds`, `http_server_active_requests` | `method`, `route`(경로의 틀), `status_code` | `server_core/observability/request_metrics.py`. 미들웨어의 맨 바깥이다 |
| `db_up` | 없음 | `server_core/readiness.py`. 준비 상태 확인이 본 DB |
| `db_pool_connections`, `db_pool_connections_max`, `db_pool_wait_seconds` | `state`(`idle`, `in_use`) | `server_core/observability/pool_metrics.py`. 풀은 5 + 넘칠 때 10 이다 |
| `background_jobs_started_total`, `background_jobs_finished_total`, `background_jobs_running`, `background_job_duration_seconds` | `operation`, `result` | `server_core/observability/metrics.py` 의 `measured_job`. 청구 정리(`charge.settle`)의 바퀴마다 |
| `sse_connections`, `sse_connections_opened_total`, `sse_connection_duration_seconds` | 없음 | `server_core/observability/metrics.py` 의 `measured_stream`. 말을 보내는 SSE 하나마다(`app/turns/router.py`) |
| `billing_calls_total` | `operation`(`hold`, `capture`, `release`, `extend`), `outcome` | `server_core/billing/metered.py`, `metrics.py`(공용 코드, #1266). 결제 서버를 부른 수. 게임 서버와 같은 이름과 label 이다 |

- 계측기는 공용 코드(`server_core/observability/metrics.py`)에 한 묶음으로 있다. 이 서버만의 계측기는 `InstrumentSet` 으로 더한다(결제의 것은 공용 코드의 `server_core/billing/metrics.py`).
  테스트는 `server_core/testing/metrics.py` 로 메모리에 모아 이름, 단위, label 을 본다(`metrics` fixture)
- 보내는 길은 공용 코드의 테스트가 가짜 수집기로 본다. 이 서버가 꺼질 때 이 서버의 이름으로 보내는지는 `tests/test_tracing_setup.py` 가 본다
- 대시보드와 경보, Prometheus 에 들어오는지 보는 CI(`stack`)는 인프라 세션의 PR 과 함께 붙는다

## DB

DB 인스턴스는 다른 서버와 같고, 계정과 스키마는 따로다. chat 서버는 `chat` 계정으로 `chat`
스키마(테스트는 `chat_test`)만 쓴다. 다른 서버의 스키마에 닿지 못하는 것을 테스트(`tests/test_schema_isolation.py`)가 확인한다.

테이블은 `app/conversations/models.py`(`characters`, `conversations`, `conversation_personas`, `messages`),
`app/catalog/models.py`(`ai_models`, `ai_model_costs`, `ai_model_snapshots`), `app/turns/models.py`(`generations`),
`app/memory/models.py`(`memory_notes`, `summaries`), `app/world/models.py`(`message_states`), `app/gallery/models.py`(`scene_unlocks`),
`app/achievements/models.py`(`achievement_records`, `character_players`),
`app/lore/models.py`(`lore_embeddings`, pgvector)에 있다. 연결의 search_path 는 `chat`(또는 `chat_test`), `extensions` 다.
모델 파일을 새로 만들면 `migrations/env.py` 와 `tests/cleaning.py` 에서 그 모듈을 불러온다.

### 마이그레이션

```powershell
cd chat-server
uv run alembic upgrade heads                          # 개발용 스키마에 적용
$env:DB_SCHEMA = 'chat_test'; uv run alembic upgrade heads; Remove-Item Env:DB_SCHEMA   # 테스트용 스키마에 적용
uv run alembic check                                  # 모델을 바꾸고 마이그레이션을 안 만들었는지 검사
uv run alembic revision --autogenerate -m "설명"       # 모델과 DB 를 비교해 새 마이그레이션 만들기
```

DB 주소와 스키마는 앱과 같은 설정(`.env`)에서 읽는다. `alembic.ini` 에는 적지 않는다.
어디까지 적용했는지 적는 표(`alembic_version`)도 스키마마다 따로 있다.

첫 배포 전에 쌓인 마이그레이션 27개를 기준선 하나(`baseline`, `dcdffec349ec`)로 합쳤다(#1273). 옛 사슬로 만든 스키마와 같은지는 `tools/compare_schemas.py` 로 견주었다(칸의 차례만 다르다).
사슬은 뿌리 하나에서 시작해야 한다(`tests/test_migration_graph.py`). 새 마이그레이션은 지금의 끝을 부모로 적는다. 끝은 여럿이어도 된다.
기준선 전에 만든 DB 는 옛 리비전을 가리켜 멈춘다(`Can't locate revision`). 옛 main 에서 끝까지 올려 둔 DB 라면 데이터를 두고 표시(`alembic_version`)만 바꾼다.
compose 로 띄웠으면 마이그레이션 컨테이너로 한다. 컨테이너는 compose 의 망에서 `db:5432` 로 붙으므로 PC 의 포트나 `chat-server/.env` 의 주소와 상관없다.

```powershell
docker compose --profile app build chat-migrate chat-server
docker compose --profile app run --rm chat-migrate alembic stamp --purge dcdffec349ec
docker compose --profile app run --rm chat-migrate alembic check     # "No new upgrade operations detected." 면 된다
docker compose --profile app up -d chat-migrate chat-server
```

표시를 바꾸지 않으면 새 이미지의 `chat-migrate` 가 멈추고, 그것이 끝나야 뜨는 `chat-server` 도 뜨지 않는다.
PC 에서 직접 붙는 스키마(테스트용 `chat_test` 등)는 `uv run alembic stamp --purge dcdffec349ec` 로 같게 한다(`$env:DB_SCHEMA` 로 스키마를 고른다).

## 테스트

테스트는 실제 PostgreSQL 의 `chat_test` 스키마에서 돈다. `.env`의 `DATABASE_URL`을 그대로 쓴다.
테스트용 스키마에 마이그레이션을 먼저 적용한다(위의 "마이그레이션"). 테스트는 시작할 때마다 테이블을 비운다.

```powershell
cd chat-server
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run pyright
```

타입은 pyright 의 standard 로 `app` 과 `tests` 를 본다(`pyproject.toml` 의 `[tool.pyright]`). 테스트에서만 None 의 검사 셋을 끈다.

CI 는 `.github/workflows/chat-server.yml` 이다. 린트, 모양, 타입, 의존성 취약점, 마이그레이션(적용, 누락, 되돌리기), 테스트와 커버리지(95% 이상)를 본다.
관문(`ci.yml`, `changed-servers.sh`)이 이 워크플로를 부르게 하는 것은 인프라 쪽이 이 PR 에 얹는다.
