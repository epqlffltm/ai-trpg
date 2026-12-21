# asset 서버

캐릭터, 계정 페르소나, 그림의 원본을 맡는 서버다(#290). 설계는 [docs/architecture/asset-server.md](../docs/architecture/asset-server.md)에 있다.

다른 FastAPI 서버(게임, 알림)와 같은 구성(설정, 로그, 추적, 메트릭, 상태 확인, 토큰 검증, Alembic, 테스트) 위에 기능이 차례로 붙는다.

| 이슈 | 내용 |
| --- | --- |
| #564 | 뼈대 |
| #565 | 계정 페르소나. 사용자 API. 서버끼리 사본 내주기는 다음 조각 |
| #566 | 그림. 올리기, 디코딩 격리, 내주기(nginx 의 `X-Accel-Redirect`), 자기 그림만 붙이기, 공개 캐릭터의 그림을 남이 보기, 탈퇴 때 지우기 |
| #567 | 캐릭터와 게시. 소개 HTML 거르기, 초안과 판, 공개 목록(지금). 서버끼리 판 내주기는 다음 조각 |

정해 둔 값: 포트 `8006`, 토큰의 대상 `ai-trpg-asset`, DB 계정과 스키마 `asset`(테스트는 `asset_test`), 주소 `/api/v1/asset/`.

## 실행

### 준비

루트의 [공용 인프라](../README.md)가 떠 있어야 한다. `asset` 계정과 스키마는 초기화 스크립트
(`docker/postgres/init/08-asset-role.sql`)가 만든다. 이 스크립트는 데이터 볼륨이 비어 있는 첫 기동 때만 실행된다.
스크립트가 생기기 전에 만든 볼륨이라면 한 번 직접 실행한다. 루트의 `.env`에 `ASSET_DB_PASSWORD`를 적고
컨테이너를 다시 만든 뒤(`docker compose up -d`), 저장소 루트에서 실행한다.
`trpg`는 루트 `.env`의 `POSTGRES_USER`와 `POSTGRES_DB` 값이다.

```
docker compose exec db psql -v ON_ERROR_STOP=1 -U trpg -d trpg -f /docker-entrypoint-initdb.d/08-asset-role.sql
```

공개 목록의 이름 검색(#984)은 pg_trgm(글자 조각 색인)을 쓴다. 슈퍼유저만 켤 수 있어서 마이그레이션이 켜지 않는다.
`03-extensions.sql` 이 `extensions` 스키마에 켜고, `08-asset-role.sql` 이 `asset` 계정에게 그 스키마의 읽기를 준다.
pg_trgm 이 생기기 전에 만든 볼륨이면 아래 둘을 차례로 한 번 실행한다. 앞의 것은 몇 번 실행해도 된다.
`08-asset-role.sql` 은 계정을 다시 만들다 멈추므로 다시 실행하지 않고, 그 안의 읽기 권한 한 줄만 실행한다.
실행하지 않으면 마이그레이션이 이것을 실행하라는 말을 남기고 멈춘다.

```
docker compose exec db psql -v ON_ERROR_STOP=1 -U trpg -d trpg -f /docker-entrypoint-initdb.d/03-extensions.sql
docker compose exec db psql -v ON_ERROR_STOP=1 -U trpg -d trpg -c "GRANT USAGE ON SCHEMA extensions TO asset;"
```

초기화 스크립트, compose(`asset-migrate`, `asset-server`), 프록시의 `/api/v1/asset/`, 관문 CI, `.env` 도구는 인프라 세션이 따로 PR 로 맞춘다.
그 PR 이 들어가기 전에는 PC 에서 직접 띄운다(아래).

### 설치와 실행

파이썬 3.13 과 [uv](https://docs.astral.sh/uv/) 가 있어야 한다.

```powershell
cd asset-server
copy .env.example .env
uv sync
uv run alembic upgrade heads
uv run uvicorn app.main:app --port 8006 --reload
```

`.env`의 `DATABASE_URL`에 `asset` 계정의 비밀번호(루트 `.env`의 `ASSET_DB_PASSWORD`)와 포트(`POSTGRES_PORT`)를 적는다.

인증 서버 8000, 게임 서버 8001, 게시판 서버 8002, 결제 서버 8003, 알림 서버 8004 이고 8005 는 chat 서버의 자리라 8006 번으로 띄운다.
`http://127.0.0.1:8006/health` 가 `{"status":"ok"}` 를 돌려주면 서버가 뜬 것이고,
`http://127.0.0.1:8006/health/ready` 가 `{"status":"ok"}` 를 돌려주면 DB 까지 연결된 것이다.

compose 로 함께 띄울 때(인프라 세션의 PR 뒤)도 같은 `asset-server/.env` 를 쓴다. 주소(DB, 인증 서버의 공개키)만 compose 가 덮어쓴다.
바깥 주소는 프록시 하나(`http://127.0.0.1:8080/api/v1/asset/...`)이고 asset 서버의 포트는 열지 않는다.
이미지(`Dockerfile`)는 게임, 알림 서버의 것과 같은 모양이다. root 가 아닌 사용자(번호 10001)로 돌고, `.env` 와 테스트는 넣지 않는다.

## 설정

환경 변수나 `asset-server/.env` 에서 읽는다.

| 이름 | 기본값 | 뜻 |
| --- | --- | --- |
| `DATABASE_URL` | 없음(필수) | DB 접속 주소(`postgresql+asyncpg://asset:…@127.0.0.1:5432/trpg`). 적지 않으면 서버가 뜨지 않는다 |
| `DB_SCHEMA` | `asset` | 테이블이 놓이는 스키마. 테스트는 `asset_test`로 고정한다 |
| `DEBUG` | `false` | API 문서 화면(`/api/v1/asset/docs`)을 켠다 |
| `APP_ENVIRONMENT` | `development` | 로그의 `environment` 칸. 동작은 바꾸지 않는다 |
| `APP_VERSION` | `dev` | 로그의 `version` 칸. 배포할 때 git SHA 나 이미지의 버전을 넣는다 |
| `LOG_LEVEL` | `info` | 이 수준부터 로그를 남긴다(`debug`, `info`, `warning`, `error`) |
| `OTEL_EXPORTER_OTLP_ENDPOINT` | 비어 있음(보내지 않음) | span 과 메트릭을 OTLP(HTTP)로 미는 수집기(Alloy)의 주소. `http://alloy:4318` 처럼 경로 없이 적는다([추적](#추적), [메트릭](#메트릭)) |
| `OTEL_METRIC_EXPORT_INTERVAL` | `15000` | 메트릭을 보내는 간격(밀리초, 1000 이상) |
| `AUTH_JWKS_URL` | 없음(필수) | 인증 서버가 공개키를 내주는 주소. 여기서 받은 키로 서명된 토큰을 믿는다 |
| `AUTH_SESSION_REVOCATIONS_URL` | `AUTH_JWKS_URL` 옆(`…/session-revocations`) | 인증 서버가 끊긴 세션의 목록을 내주는 주소(#274). `AUTH_JWKS_URL` 이 `/jwks` 로 끝나지 않으면 적어야 한다 |
| `JWT_ISSUER` | `ai-trpg-auth` | 토큰의 발급자(`iss`). 인증 서버의 `JWT_ISSUER`와 같아야 한다 |
| `JWT_AUDIENCE` | `ai-trpg-asset` | 이 서버의 이름. 토큰의 대상(`aud`)에 이 이름이 있어야 받는다 |
| `PERSONA_MAX_PER_OWNER` | `50` | 한 사람이 가질 수 있는 계정 페르소나의 수(1~500). TRPG 의 보관함과 같다 |
| `CHARACTERS_FOR_EVERYONE` | `false` | 캐릭터를 누구나 만들 수 있는가. 1~2단계에는 운영자만 만든다(거짓). 참이어도 공개로 두는 것은 `PUBLIC_FOR_EVERYONE` 이 따로 연다 |
| `PUBLIC_FOR_EVERYONE` | `false` | 일반 사용자도 캐릭터를 공개로 두는가(#678). [신고](#신고와-숨김)가 생겨 열 수 있게 되었다. 운영 준비(관리자 화면 E4, 약관)가 되면 켠다 |
| `CHAT_SERVER_SECRET` | 비어 있음(받지 않음) | chat 서버가 페르소나와 판을 가져갈 때 서명하는 비밀([다른 서버에 내주기](#다른-서버에-내주기)). `chat-server/.env` 의 `ASSET_SECRET` 과 같은 값. 적으면 32자 이상. 비밀값이다 |
| `STORY_SERVER_SECRET` | 비어 있음(받지 않음) | story 서버가 [세계관](#세계관)의 판을 가져갈 때 서명하는 비밀. `story-server/.env` 의 `ASSET_SECRET` 과 같은 값. 적으면 32자 이상이고 다른 비밀과 달라야 한다. 비밀값이다 |
| `AUTH_SERVER_SECRET` | 비어 있음(받지 않음) | 인증 서버가 [탈퇴](#탈퇴)를 알릴 때 서명하는 비밀. `auth-server/.env` 의 `ASSET_SECRET` 과 같은 값. 적으면 32자 이상이고 다른 비밀과 달라야 한다. 비밀값이다 |
| `NOTIFICATION_URL` | 비어 있음(보내지 않음) | [알림](#알림-보내기)을 넣는 알림 서버의 주소. compose 가 `http://notification-server:8004` 를 넘긴다. 비우면 발송함에 적기만 한다 |
| `NOTIFICATION_SECRET` | 비어 있음 | 알림 서버에 넣을 때 서명하는 비밀. `notification-server/.env` 의 `ASSET_SERVER_SECRET` 과 같은 값. 주소를 적었으면 32자 이상이어야 뜬다. 비밀값이다 |
| `NOTIFICATION_TIMEOUT_SECONDS` | `5` | 알림 서버를 부를 때 기다리는 시간. 넘기면 다시 보낸다 |

| `IMAGE_STORE_ENDPOINT` | 비어 있음(저장소 없음) | [그림](#그림) 저장소의 주소. compose 가 `http://object-store:8333`(로컬), S3 의 지역 주소(staging)를 넘긴다. 비어 있으면 그림 올리기와 내주기가 503 이다 |
| `IMAGE_STORE_REGION` | `ap-northeast-2` | 서명에 넣는 지역. SeaweedFS 는 아무 값이나 받는다 |
| `IMAGE_STORE_BUCKET`, `IMAGE_STORE_ACCESS_KEY_ID`, `IMAGE_STORE_SECRET_ACCESS_KEY` | 비어 있음 | 버킷과 키. 주소를 적었으면 셋 다 적어야 뜬다. 비밀 키는 루트 `.env` 에 있다(compose 가 넘긴다). 비밀값이다 |
| `IMAGE_STORE_TIMEOUT_SECONDS` | `10` | 저장소에 넣는 요청의 시간 상한 |
| `IMAGE_MAX_BYTES` | `10485760`(10MB) | 올리는 그림의 크기 상한. 프록시의 상한은 11MB 다 |
| `IMAGE_MAX_PIXELS` | `40000000` | 가로 × 세로의 상한. 풀기 전에 머리만 보고 거절한다 |
| `IMAGE_DECODE_MEMORY_MB`, `IMAGE_DECODE_CPU_SECONDS`, `IMAGE_DECODE_WALL_SECONDS` | `768`, `10`, `15` | 그림을 여는 따로 된 프로세스의 상한(주소 공간, CPU 시간, 벽시계) |
| `IMAGE_DECODE_CONCURRENCY` | `2` | 한꺼번에 여는 수. 메모리는 상한 × 이 수까지 쓴다 |

부르는 서버마다 비밀을 따로 둔다(chat 은 `CHAT_SERVER_SECRET`, story 는 `STORY_SERVER_SECRET`). TRPG 는 그 서버가 가져가기 시작할 때 `TRPG_SERVER_SECRET` 으로 더한다.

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
| GET | `/api/v1/asset/me` | 토큰의 주인(`{"user_id"}`, 인증 서버의 `public_id`). 토큰 검증이 이어졌는지 보는 가장 작은 주소다(게임 서버의 `GET /me` 와 같다) | access 토큰 |
| POST | `/api/v1/asset/personas` | [계정 페르소나](#계정-페르소나) 만들기. 201. 처음 만든 것이 기본이다. 상한이면 409 `persona_limit` | access 토큰 |
| GET | `/api/v1/asset/personas` | 자기 페르소나 전부. 기본이 먼저, 그다음 만든 차례 | access 토큰 |
| GET | `/api/v1/asset/personas/{id}` | 하나 읽기. 남의 것과 없는 것은 404 | access 토큰 |
| PATCH | `/api/v1/asset/personas/{id}` | 고치기. 보낸 칸만 바뀐다. 내용이 바뀌면 `revision` 이 오른다 | access 토큰 |
| PUT | `/api/v1/asset/personas/{id}/default` | 기본으로 두기. 다른 것은 기본에서 내린다. `revision` 은 그대로 | access 토큰 |
| DELETE | `/api/v1/asset/personas/{id}` | 지우기. 204. 기본이었으면 가장 먼저 만든 것이 기본이 된다 | access 토큰 |
| GET, PUT | `/api/v1/asset/shortcuts` | [내 단축어](#단축어) 읽기(`{items}`, 없으면 빈 목록), 통째로 바꾸기. 같은 이름, 20개 넘음, 길이 넘음은 422 | access 토큰 |
| POST | `/api/v1/asset/characters` | [캐릭터](#캐릭터와-게시) 만들기. 201. 처음에는 비공개. 1~2단계에는 운영자만(403 `operator_only`). 성인 등급은 성인 확인이 필요하다(403 `adult_content_required`) | access 토큰 |
| GET | `/api/v1/asset/characters` | 자기 캐릭터의 목록(`{items, total}`). 최근에 고친 것부터. `sort=started` 면 쓰인 수가 많은 것부터, 같으면 최근에 고친 것부터(#1165). 줄마다 쓰인 수(`start_count`, 모든 기간, 한 시간까지 늦다)와 관심 수(`heart_count`)가 있다. 공개를 내려도 남는다. `limit`, `offset` | access 토큰 |
| GET | `/api/v1/asset/characters/{id}` | 자기 캐릭터의 초안 하나. 남의 것과 없는 것은 404 | access 토큰 |
| PATCH | `/api/v1/asset/characters/{id}` | 초안 고치기. 보낸 칸만 바뀐다. 게시한 판은 그대로다. 공개나 링크 공개로 두는 것(`visibility`)은 운영자만 | access 토큰 |
| DELETE | `/api/v1/asset/characters/{id}` | 지우기. 204. 판도 함께 지워진다 | access 토큰 |
| GET | `/api/v1/asset/characters/{id}/publish-check` | 게시해 보기(`{ready, problems, removed}`). 판은 생기지 않는다 | access 토큰 |
| POST | `/api/v1/asset/characters/{id}/versions` | 게시. 201. 새 판과 소개에서 걸러 낸 것(`removed`). 막는 것이 있으면 409 `{problems}` | access 토큰 |
| GET | `/api/v1/asset/characters/{id}/versions` | 판의 목록. 최근 것부터 | access 토큰 |
| GET | `/api/v1/asset/characters/{id}/versions/{number}` | 판 하나(굳힌 문서까지) | access 토큰 |
| POST | `/api/v1/asset/lorebooks` | [로어북](#로어북) 만들기 `{name, description?, entries?}`. 201. 1~2단계에는 운영자만(403 `operator_only`) | access 토큰 |
| GET | `/api/v1/asset/lorebooks` | 자기 로어북의 목록(`{items, total}`, 줄마다 `entry_count`). 최근에 고친 것부터. `limit`, `offset` | access 토큰 |
| GET, PATCH, DELETE | `/api/v1/asset/lorebooks/{id}` | 자기 로어북의 초안 하나, 고치기(보낸 칸만, 항목은 목록을 통째로), 지우기(204, 판도 함께). 남의 것과 없는 것은 404 `lorebook_not_found` | access 토큰 |
| POST | `/api/v1/asset/lorebooks/{id}/versions` | 로어북 게시 `{note?}`. 201. 막는 것은 없다 | access 토큰 |
| GET | `/api/v1/asset/lorebooks/{id}/versions`, `/versions/{number}` | 로어북의 판의 목록(최근 것부터), 판 하나(굳힌 문서까지) | access 토큰 |
| POST | `/api/v1/asset/worlds` | story 의 [세계관](#세계관) 만들기. 201. 처음에는 비공개. 1~2단계에는 운영자만(403 `operator_only`). 인물은 자기 캐릭터만(422 `character_not_owned`) | access 토큰 |
| GET | `/api/v1/asset/worlds` | 자기 세계관의 목록(`{items, total}`). 최근에 고친 것부터. `sort=started` 면 쓰인 수가 많은 것부터, 같으면 최근에 고친 것부터(#1165). 줄마다 쓰인 수(`start_count`, 모든 기간, 한 시간까지 늦다)와 관심 수(`heart_count`)가 있다. 공개를 내려도 남는다. `limit`, `offset` | access 토큰 |
| GET, PATCH, DELETE | `/api/v1/asset/worlds/{id}` | 자기 세계관의 초안 하나, 고치기(보낸 칸만), 지우기(204, 판도 함께). 남의 것과 없는 것은 404 | access 토큰 |
| GET | `/api/v1/asset/worlds/{id}/publish-check` | 게시해 보기(`{ready, problems, warnings, removed}`). 판은 생기지 않는다 | access 토큰 |
| POST | `/api/v1/asset/worlds/{id}/versions` | 세계관 게시 `{note?}`. 201. 새 판과 `removed`, `warnings`. 막는 것이 있으면 409 `{problems}` | access 토큰 |
| GET | `/api/v1/asset/worlds/{id}/versions`, `/versions/{number}` | 세계관의 판의 목록(최근 것부터), 판 하나(굳힌 문서까지) | access 토큰 |
| GET | `/api/v1/asset/listings/characters` | 공개 캐릭터의 목록. 최근에 게시한 것부터. 볼 수 있는 등급만. 검색어 `q`([공개 목록의 검색](#캐릭터와-게시)). `hide_adult=true` 면 성인용을 빼고(#986), `orientation`(`male`, `female`)을 주면 마지막 판에 그 태그(`남성향`, `여성향`)가 붙은 것만이다(#987, `app/preferences.py`). `exclude_creators`, `exclude_tag` 는 보는 사람이 막은 제작자와 태그이고 그것의 것을 뺀다([차단](../docs/architecture/blocks.md), #988, `app/exclusions.py`). `creator`(만든 사람의 공개 ID)를 주면 그 사람의 것만이다(제작자 페이지, #992). 줄마다 `creator_id` 가 실린다 `sort=popular` 면 최근 7일에 대화를 많이 시작한 것부터다(#985, [랭킹](../docs/architecture/rankings.md)과 같은 차례). 줄마다 대화를 시작한 모든 수(`start_count`, 한 시간마다 받아 온 것)가 실린다 | 없어도 된다 |
| GET | `/api/v1/asset/listings/characters/hearted`, `/api/v1/asset/listings/worlds/hearted` | 내 관심(하트) 캐릭터와 세계관(#989). 최근에 둔 것부터 `{items, total}`, `limit`, `offset`. 지금 열 수 있는 것만이다(링크 공개도 든다) | access 토큰 |
| GET, PUT, DELETE | `/api/v1/asset/listings/characters/{id}/heart`, `/api/v1/asset/listings/worlds/{id}/heart` | 관심을 읽고, 두고, 거둔다(#989, `app/hearts/`). `{hearted, heart_count}`. 두 번 해도 같다. 열 수 없는 작품에 두거나 읽으면 404, 거두는 것은 비공개로 돌린 뒤에도 된다. 목록과 소개의 줄마다 `heart_count` 가 실린다(작품의 `heart_count`, 두고 거둘 때 같은 트랜잭션에서 고친다). 작품을 지우면 관심도 지워진다 | access 토큰 |
| GET | `/api/v1/asset/listings/characters/{id}` | 공개 캐릭터 하나(마지막 판의 문서와 만든 사람의 공개 ID `creator_id`). 문서의 업적은 비우고 보여도 되는 업적만 `achievements` 에 싣는다(판의 차례, 숨긴 업적은 이름·받는 법·그림이 null, 조건은 싣지 않는다). 볼 수 없으면 404 | 없어도 된다 |
| GET | `/api/v1/asset/listings/worlds` | 공개 세계관의 목록. 최근에 게시한 것부터. 볼 수 있는 등급만. 검색어 `q`, `hide_adult`, `orientation`, `exclude_creators`, `exclude_tag`, `creator`(캐릭터와 같다). 줄마다 `creator_id` 가 실린다 `sort`, `start_count` 도 캐릭터와 같다(세션의 수) | 없어도 된다 |
| GET | `/api/v1/asset/listings/worlds/{id}` | 공개 세계관의 소개(마지막 판에서 보여도 되는 것만: 만든 사람의 공개 ID, 이름, 거른 소개, 태그, 장르, 등급, 대표 그림, 기한, 엔딩 뒤, 공개한 인물, 계정에 남는 엔딩의 수, 업적(판의 차례, 숨긴 업적은 이름·받는 법·그림이 null, 조건은 싣지 않는다)). 볼 수 없으면 404 | 없어도 된다 |
| POST | `/api/v1/asset/listings/characters/{id}/reports` | [신고](#신고와-숨김) `{reason, description?}`. 201. 볼 수 없으면 404, 자기 것은 403 `own_character`, 두 번째는 409 `already_reported` | access 토큰 |
| GET | `/api/v1/asset/admin/character-reports` | [운영자](#신고와-숨김): 열린 신고를 캐릭터마다 묶은 목록(`minor` 가 먼저). 운영자가 아니면 404 | access 토큰(운영자) |
| GET | `/api/v1/asset/admin/characters/{id}/reports` | 운영자: 그 캐릭터의 신고 전부(처리한 것까지) | access 토큰(운영자) |
| PUT | `/api/v1/asset/admin/characters/{id}/reports/outcome` | 운영자: 열린 신고의 처리 `{outcome: actioned \| dismissed, reason}`. `actioned` 면 숨긴다 | access 토큰(운영자) |
| PUT | `/api/v1/asset/admin/characters/{id}/hidden` | 운영자: 숨기기와 풀기 `{hidden, reason}` | access 토큰(운영자) |
| PUT | `/api/v1/asset/admin/worlds/{id}/hidden` | 운영자: story 세계관의 [숨기기와 풀기](#신고와-숨김) `{hidden, reason}`. 없으면 404 | access 토큰(운영자) |
| POST | `/api/v1/asset/images` | [그림](#그림) 올리기. 201. 본문은 그림 파일의 바이트(PNG, JPEG, WebP). 형식이 아니면 415 `image_format`, 열 수 없으면 422 `image_unreadable`, 크면 413, 저장소를 쓸 수 없으면 503 `image_store_unavailable` | access 토큰 |
| GET | `/api/v1/asset/images/{id}` | 그림 내주기. 볼 수 있으면 본문 없이 200 과 `X-Accel-Redirect`, `X-Image-Source`(프록시가 그림을 내준다). 없거나 볼 수 없으면 404. 주인과, 공개 캐릭터나 공개 세계관의 판에 쓰였으면 그 판을 볼 수 있는 사람이 본다 | 없어도 된다 |
| GET | `/api/v1/asset/service/{caller}/personas/{id}` | [다른 서버에](#다른-서버에-내주기) 페르소나의 사본과 `revision`. 토큰의 주인의 것만(아니면 404) | 서버의 서명 + access 토큰 |
| GET | `/api/v1/asset/service/{caller}/personas/{id}/revision` | 페르소나의 지금 `revision`(`{id, revision}`) | 서버의 서명 + access 토큰 |
| GET | `/api/v1/asset/service/{caller}/characters/{id}/latest` | 쓸 수 있는 캐릭터의 마지막 판(`{id, version, rating, published_at, document}`) | 서버의 서명 + access 토큰 |
| GET | `/api/v1/asset/service/{caller}/characters/{id}/latest/number` | 마지막 판의 번호(`{id, version}`). 같은 규칙 | 서버의 서명 + access 토큰 |
| GET | `/api/v1/asset/service/{caller}/worlds/{id}/latest` | 쓸 수 있는 [세계관](#세계관)의 마지막 판(`{id, version, rating, published_at, document}`). 캐릭터와 같은 규칙 | 서버의 서명 + access 토큰 |
| GET | `/api/v1/asset/service/{caller}/worlds/{id}/latest/number` | 세계관의 마지막 판의 번호(`{id, version}`) | 서버의 서명 + access 토큰 |
| POST, DELETE | `/api/v1/asset/service/{caller}/images[/{id}]` | 만든 [장면 그림](#다른-서버에-내주기)을 토큰의 주인의 그림으로 맡기기(본문은 그림의 바이트, 201 과 그림의 행), 지우기(204, 남의 것·없는 것·판에 쓰인 것은 그대로) | 서버의 서명 + access 토큰 |
| GET | `/api/v1/asset/service/{caller}/images/{id}/content` | 토큰의 주인이 볼 수 있는 그림의 바이트(장면 그림의 참고 그림). `GET /images/{id}` 와 같은 규칙이고 아니면 404 | 서버의 서명 + access 토큰 |
| POST | `/api/v1/asset/service/users/{public_id}/withdrawal` | [탈퇴](#탈퇴)한 사람의 페르소나와 비공개 캐릭터와 세계관, 쓰이지 않는 그림을 지운다. 200 `{"status":"processed"}`. 그림 저장소에 닿지 못하면 503 | 인증 서버의 서명 |

### 계정 페르소나

TRPG, chat, story 가 함께 쓰는 "나"의 설정이다(#565, [설계](../docs/architecture/asset-server.md#계정-페르소나)). `app/personas/`.

| 칸 | 제한 | 내용 |
| --- | --- | --- |
| `name` | 1~50자(필수) | 이름. 앞뒤 공백을 뗀다 |
| `description` | 1,000자 | 설명 |
| `image_id` | 그림의 id 또는 `null` | 프로필 그림. 자기가 올린 [그림](#그림)만 붙인다(아니면 422 `image_not_owned`). 주인만 본다 |
| `age`, `gender` | 각 20자 | 적어 두는 글이다("스물일곱", "알 수 없음"). 서버는 이것으로 거르거나 막지 않는다 |
| `form_of_address` | 30자 | 호칭. 모델이 나를 부르는 말 |
| `speech_examples`, `personality` | 각 1,000자 | 말투 예시, 성격. 모델이 읽는다 |
| `is_default` | 응답에만 | 기본인가. 페르소나가 있으면 늘 하나가 기본이다 |
| `revision` | 응답에만 | 1 부터. 내용이 바뀔 때만 오른다(같은 값을 보내거나 기본으로 두는 것은 오르지 않는다) |

- **판이 없다.** 주인만 보고 고친다. 쓰는 서비스는 세션을 시작할 때 사본을 뜨고 `revision` 을 적어 둔다. 지금 것과 다르면 "새 설정으로 바꾸기"를 보인다.
- **고치기.** 보낸 칸만 바뀐다. 글의 칸은 빈 글로 비운다. `null` 은 `image_id` 만 받는다(그림을 뗀다). 글의 칸에 `null` 은 422 다.
- **지우기.** 행을 지운다. 가져간 세션은 사본으로 돈다.
- **상한과 동시성.** 한 사람마다 `PERSONA_MAX_PER_OWNER`(기본 50)까지다. 세거나 기본을 바꾸기 전에 그 사람에 거는 잠금(advisory lock)을 잡는다.
  동시에 만들어도 넘지 않고, 동시에 기본을 바꿔도 기본은 하나다(DB 의 부분 고유 색인 `uq_personas_default_per_owner` 도 막는다).
  고칠 때는 행을 잠근다(`FOR UPDATE`). 두 요청이 같은 `revision` 을 읽고 하나만 올리는 일이 없다.
- 다른 서버(chat, story, TRPG)는 [다른 서버에 내주기](#다른-서버에-내주기)의 주소로 사본과 `revision` 을 가져간다.
- TRPG 의 보관함을 나누는 이관(이름과 설명은 계정 페르소나로, 능력치는 TRPG 의 시트로)은 따로 한다.

### 단축어

대화 중에 "/이름"으로 부르면 미리 적은 연출의 글이 그 턴에만 붙는다(#981, `app/shortcuts/`). 붙이는 것은 chat 과 story 다.

- **제작자 단축어.** 캐릭터와 세계관의 초안에 `shortcuts` 로 적는다. 게시하면 판의 문서에 굳는다(캐릭터 형식 10, 세계관 형식 8). 그 작품의 대화에서만 쓴다.
- **내 단축어.** 계정의 것이다(`GET`, `PUT /api/v1/asset/shortcuts`). 어느 작품에서든 쓴다. 판이 없고 목록을 통째로 주고받는다(적은 차례가 고르는 목록의 차례다).
  chat 과 story 는 말을 보낼 때 [다른 서버에 내주기](#다른-서버에-내주기)의 `GET /api/v1/asset/service/{caller}/shortcuts` 로 가져간다.
- **모양.** `{"name", "description", "body"}`. 이름은 빈칸과 `/` 가 없는 10자까지, 설명 30자, 본문 400자(비울 수 없다). 한 목록에 20개까지, 같은 이름은 두 번 없다(어기면 422).
  상한은 다른 서비스(크랙의 제작자 단축어)를 참고했다.
- **권한.** 본문은 사용자의 입력처럼 다룬다. 붙이는 쪽이 시스템 지시나 게임의 상태(호감도, 소지품)로 쓰지 않는다.
- 탈퇴하면 내 단축어를 지운다. 제작자 단축어는 그 작품과 함께 지워지거나 남는다.

### 소개 글의 HTML

제작자가 쓴 소개 글(HTML 과 인라인 CSS)을 허용 목록으로 거르는 모듈이다(`app/content/html.py`). 캐릭터의 게시(#567)가 쓴다.
규칙은 [공용 코드 규칙의 소개 글의 HTML](../docs/architecture/shared-code.md#소개-글의-html)이다. 화면은 같은 허용 목록으로 DOMPurify 를 한 번 더 거친다.

- `clean_intro(html)` 은 거른 글과 걸러 낸 것(`removed`: 종류와 이름)을 돌려준다. 게시가 걸러 낸 것을 `problems[]` 로 제작자에게 보인다.
  - 종류: `tag`(script, iframe, form …), `attribute`("div.onclick"), `style`(CSS 속성), `link`(https 가 아닌 링크), `image`(우리 그림 저장소의 것이 아닌 그림).
  - 같은 것은 한 번, 처음 나온 차례다.
- 거르는 것은 `nh3` 다. 무엇이 빠졌는지는 `nh3` 가 알려 주지 않아서, 같은 판단 함수로 입력을 따로 훑어 모은다.
  거른 글을 다시 거르면 바뀌지 않고 알릴 것도 없다(테스트가 본다). 거르기와 알리기가 같은 규칙을 쓴다는 뜻이다.
- 링크는 `https://` 만 남고 `rel="noopener noreferrer"` 가 붙는다. 상대 주소(`/login`, `#top`)도 뺀다.
- 그림은 우리 그림 저장소의 주소(`/api/v1/asset/images/{소문자 UUID}`)만 남는다.
- CSS 는 허용 목록의 속성만, 값에 `url(`, `expression(`, `\`(이스케이프)가 없을 때만 남는다. 남는 것이 없으면 `style` 을 뺀다.
- 크기 상한은 50KB(UTF-8 의 바이트, `intro_too_long`)다.
- 허용 목록은 모듈의 상수(`ALLOWED_TAGS`, `GLOBAL_ATTRIBUTES`, `TAG_ATTRIBUTES`, `ALLOWED_STYLE_PROPERTIES`)다. 화면의 DOMPurify 설정과 문서의 표를 이 값과 같게 둔다.
- **app.* 를 가져오지 않는다**(`tests/test_content_boundary.py`). 두 번째로 쓰는 곳(TRPG 시나리오 소개를 asset 으로 옮기는 PR)이 생기면 파일째 `shared/` 로 옮긴다(2026-10-21 결정).

### 캐릭터와 게시

chat 의 상대가 되는 캐릭터다(#567, [설계](../docs/architecture/asset-server.md#게시와-판)). `app/characters/`.
제작자는 초안을 고치고, **게시**하면 판(번호가 오르는 고정된 문서)이 생긴다. chat 은 대화를 시작할 때 판 하나를 가져가 고정한다.

| 칸 | 제한 | 내용 |
| --- | --- | --- |
| `name` | 1~50자(필수) | 이름 |
| `intro_html` | 50KB(UTF-8 바이트) | 소개(HTML 과 인라인 CSS). 초안에는 쓴 그대로 둔다. 게시할 때 거른다([소개 글의 HTML](#소개-글의-html)) |
| `greeting`, `speech_examples` | 각 2,000자 | 인사말(대화를 열 때 먼저 하는 말), 말투 예시. 모델이 읽는다 |
| `age`, `gender` | 각 20자 | 적어 두는 글이다. 거르거나 막지 않는다 |
| `tags` | 10개, 각 20자 | 목록에서 찾을 때 쓴다. 대소문자만 다른 것도 같은 것으로 보아 거부한다 |
| `starts` | 5개 | 시작 상황 `{title(30자), situation(2,000자), hour(0~23, 기본 12)}`. 대화를 열 때 하나를 고른다. 제목이 겹치면 거부한다. `hour` 는 [시작 시각](#시각과-배경) |
| `image_id` | 그림의 id 또는 `null` | 대표 그림. 자기가 올린 [그림](#그림)만 붙인다(아니면 422 `image_not_owned`) |
| `rating` | `all`, `adult` | 이용 등급 |
| `places` | 30개 | [지도](#지도와-물건)의 장소 `{id, name(30자), description(1,000자), image_id, backgrounds}`. 그림은 그 장소의 기본 배경, `backgrounds` 는 [시간대마다의 배경](#시각과-배경) |
| `paths` | 100개 | 두 장소를 잇는 길 `{a, b, minutes(0~1,440)}`. 양쪽으로 다닌다 |
| `start_place` | 장소의 id 또는 `null` | 대화가 시작하는 장소 |
| `items` | 50개 | 물건 `{id, name(30자), description(500자), kind(thing, clothing), consumable, giftable, image_id}`. `consumable` 이면 쓰면 하나 없어진다. `giftable` 이면 상대가 줄 수 있다 |
| `start_items` | 20개 | 사용자가 처음에 가진 물건 `{item(물건의 id), count(1~99)}` |
| `affection` | 객체 또는 `null` | [호감도](#호감도). 없으면 호감도가 없는 캐릭터다 |
| `event_scenes` | 30개 | [이벤트 씬](#이벤트-씬) `{id, title(30자), image_id, description(300자), collectible, when: {kind, target}}` |
| `sprites` | 30개 | [캐릭터 그림](#캐릭터-그림) `{id, image_id, expression(20자), outfit(옷의 id 또는 null)}` |
| `achievements` | 50개 | [업적](#캐릭터의-업적) `{id, name(40자), description(200자), hidden, image_id, when: {match, items}}` |
| `lorebooks` | 3개 | 가리키는 [로어북](#로어북)의 id. 자기 로어북만(아니면 422 `lorebook_not_owned`). 게시할 때 그 마지막 판이 판에 복사된다 |
| `references_allowed` | 참·거짓, 처음에는 거짓 | 참고 자료(SRD, 위키백과)를 대화에 섞어도 되는가. 허용해도 사용자가 대화마다 켜야 섞인다(chat). null 로 비울 수 없다 |
| `images` | 그림 목록, 300개까지 | 이미지 코드(F28, `app/image_codes.py`). 줄은 `{code, name, description, image_id, mode}` 다. 코드(5자, 헷갈리는 글자 없음)가 없는 줄은 서버가 짓고, 있던 줄은 코드를 그대로 보낸다. 이름은 영문·숫자·한글·`_-/` 30자(폴더/이름, 예 `SA/E3`), 겹치거나 다른 줄의 코드와 같으면 422. `mode` 는 `auto`(모델이 설명을 보고 고름)나 `manual`(제작자가 글에 `{img:코드}` 를 넣음). 내 그림만 붙는다. 외부 주소는 받지 않는다 |
| `visibility` | `private`, `public`, `unlisted` | 공개 범위. 처음에는 비공개. 고칠 때만 바꾼다. `unlisted` 는 링크 공개(#993) |
| `latest_version`, `published_at` | 응답에만 | 마지막으로 게시한 판의 번호와 시각 |

첫 칸은 대화에 필요한 핵심만이었다(2026-10-21 유저 결정). 지도와 물건은 chat 의 만드는 순서 4 에서 캐릭터에 넣었다(2026-10-22 유저 결정, 판의 형식 2).
호감도는 판의 형식 3, 시작 시각과 시간대 배경은 형식 4, 이벤트 씬은 형식 5, 캐릭터 그림은 형식 6, 줄 수 있는 물건과 모델이 바꾸는 호감도의 크기는 형식 7, 로어북은 형식 8, 장르는 형식 9, 제작자 단축어는 형식 10, 업적은 형식 11, 참고 자료의 허용은 형식 12, 그림 목록은 형식 13 에서 더했다. 상대의 시작 차림은 chat 이 그 단계에 갈 때 판의 형식을 올려 더한다.

**장르**(`genre`, 2026-10-31 유저 결정). 캐릭터와 세계관이 `app/genres.py` 의 목록에서 **반드시 하나**를 고른다. 만들 때 없으면 422 이고, null 로 비울 수 없다(다른 장르로 바꿀 수는 있다).
TRPG 시나리오의 장르와 같은 목록이고(판타지, 무협, 현대 판타지, SF, 아포칼립스, 공포, 추리, 로맨스, 일상, 대체역사, 개그), 남성향·여성향과 성인용은 장르가 아니다.
게시할 때 판에 굳고(캐릭터 형식 9, 세계관 형식 4), 공개 목록과 소개에 실린다. 화면은 이 값으로 대화·장면·소개의 테마를 고른다(장르마다 테마가 있다).
장르가 생기기 전에 만든 캐릭터·세계관은 판타지로 채웠고(시나리오와 같다), 이미 게시한 판의 문서에도 그 장르를 적었다(마이그레이션 `genre required`). 만든 사람이 고쳐 다시 게시하면 바뀐다.

**그림은 셋이다**(2026-10-23 유저 결정). 캐릭터 그림(배경이 투명한 서 있는 그림), 배경(장소마다, 시간대마다), 이벤트 씬(CG. 배경과 캐릭터를 대신해 특정 상황을 그린 그림)이다.
보통의 장면은 배경 위에 캐릭터 그림을 겹친다(화면의 일). 대표 그림(`image_id`)은 목록과 프로필에 쓰는 그림으로 따로 있다.

- **누가 만드나.** 1~2단계에는 운영자만 만든다(`CHARACTERS_FOR_EVERYONE` 거짓, 403 `operator_only`). 3단계에서 열어도 **공개로 두는 것은 운영자만**이다.
  일반 사용자의 공개는 `PUBLIC_FOR_EVERYONE` 으로 연다(#678, [신고와 숨김](#신고와-숨김)이 생겼다. 관리자 화면 E4 와 약관이 준비되면 켠다).
- **등급.** 성인 등급(`adult`)은 성인 확인을 한 사람이나 운영자만 쓴다(`app/ratings.py` 의 `allowed_ratings`, 게임 서버와 같은 규칙). 나이와 성별로는 거르지 않는다.
- **게시.** 막는 것은 시작 상황이 없는 것(`start_missing`), 남의 그림(`image_not_owned`), 맞지 않는 [지도와 물건](#지도와-물건), [호감도](#호감도), [이벤트 씬](#이벤트-씬), [캐릭터 그림](#캐릭터-그림), 게시한 적이 없거나 지운 [로어북](#로어북)이다. 소개는 허용 목록으로 걸러 판에 넣고, 걸러 낸 것을 `removed` 로 알린다(게시는 된다).
  - 판은 바뀌지 않는다. 번호는 1 부터 오른다. 같은 캐릭터를 동시에 게시하면 행을 잠가 차례로 번호를 준다.
  - 판의 문서(`document`)는 형식 번호(`format`, 지금 9)를 갖는다. 칸이 늘면 번호를 올리고 받는 쪽이 번호로 읽는 법을 고른다.
    형식 1 의 판(지도와 물건이 없다), 형식 2 의 판(호감도가 없다), 형식 3 의 판(시작 시각과 시간대 배경이 없다), 형식 4 의 판(이벤트 씬이 없다), 형식 5 의 판(캐릭터 그림이 없다), 형식 6 의 판(줄 수 있는 물건이 없고 모델이 바꾸는 크기는 기본 3), 형식 7 의 판(로어북이 없다), 형식 8, 9 의 판도 그대로 읽힌다(빈 칸으로, 시작 시각은 정오).
    형식 5 의 이벤트 씬은 그때의 이름(`illustrations`, 장면의 설명 `scene`)을 지금의 이름으로 바꿔 읽는다.
- **공개 목록.** 공개이고 게시한 판이 있는 캐릭터의 **마지막 판**을 낸다(초안이 아니다). 등급은 **판의 등급**으로 거른다. 초안의 등급을 바꿔도 다음 판까지는 게시한 판이 나간다.
  로그인하지 않은 사람과 성인 확인을 하지 않은 사람에게 성인 캐릭터는 없는 것이다(404). 토큰을 보냈는데 틀렸으면 401 이다.
- **공개 목록의 검색(#984).** 검색어 `q`(50자까지)가 `#`로 시작하면 마지막 판에 그 태그가 붙은 것, 아니면 마지막 판의 이름에 그 글이 들어 있는 것이다(대소문자를 가리지 않는다).
  공백뿐이거나 `#` 하나뿐이면 422 다. 등급 거르기는 검색하지 않을 때와 같다. 이름은 글자 조각 색인(`ix_character_versions_name_trgm`, `ix_world_versions_name_trgm`)으로 찾는다.
  세계관의 목록도 같다. 만든 사람의 이름으로 찾는 것은 제작자 프로필(#992)이 생긴 뒤다.
- **링크 공개(#993, `unlisted`).** 목록과 검색에 나오지 않고 수도 세지 않는다. 주소(작품 ID)를 아는 사람은 소개를 열고(`/listings/…/{id}`), 신고하고,
  다른 서버(chat, story)가 판을 가져가고, 판의 그림을 본다. 등급 거르기와 운영자의 숨김은 공개와 같다. 정할 수 있는 사람도 공개와 같다(지금은 운영자만).
  링크 값을 따로 두지 않는다. ID 는 추측할 수 없는 UUID 다. 링크를 막으려면 비공개로 돌린다(그 뒤에 다시 열면 같은 주소다).
  탈퇴할 때 비공개 작품만 지운다. 링크 공개는 공개처럼 남는다(남이 이미 쓰고 있을 수 있다). 세계관도 같다.
- 지우면 판도 함께 지워진다. 이미 가져간 대화는 사본으로 돈다.
- chat(나중에 story)은 [다른 서버에 내주기](#다른-서버에-내주기)의 주소로 마지막 판을 가져가고, 지금의 번호를 묻는다.

#### 지도와 물건

chat 의 대화에서 지도를 펼쳐 갈 곳을 고르고, 소지품을 열어 쓰거나 건넨다(chat 서버 설계의 "장소와 소지품"). 여기서는 그 정의만 갖는다.
지금 어디에 있고 무엇을 가졌는지(상태)는 chat 이 대화의 가지마다 갖는다.

- **id.** 장소와 물건은 캐릭터 안에서 고유한 id(영문자, 숫자, `_`, `-`, 40자)를 갖는다. 길과 시작 소지품이 이것을 가리키고, chat 의 상태가 이것을 적는다.
  판이 바뀌어도 같은 것은 같은 id 로 둔다(만드는 화면이 정해 붙인다). 같은 id 가 두 번 있으면 422 다.
- **길.** 서로 다른 두 장소를 잇는다(제자리 길은 422). 같은 두 장소를 잇는 길은 하나다(차례를 가리지 않는다). 숨은 길과 찾기는 TRPG 의 규칙이라 없다. chat 은 가 본 곳만 보이는 안개를 쓴다.
- **옷.** `kind` 가 `clothing` 인 물건은 건네면 상대의 차림에 들어간다(chat 이 한다).
- **쓰기.** `consumable` 이 참인 물건(음식 등)은 쓰면 하나 없어진다. 거짓이면(우산 등) 남는다(2026-10-22 유저 결정, chat 이 한다).
- **받기.** `giftable` 이 참인 물건만 chat 의 모델이 "상대가 사용자에게 준다"고 제안할 수 있다(#676). 기본은 거짓이다. 받아들이는 것은 chat 의 서버다.
- **그림.** 장소의 배경과 물건의 그림도 자기가 올린 그림만 붙인다(422 `image_not_owned`). 게시하면 판에 쓰인 그림으로 적혀 공개 캐릭터의 그림처럼 보인다.
- **어긋남은 게시에서.** 초안은 고치는 중이라 어긋나도 둔다(장소를 지웠는데 길이 남았다). 게시가 막는다.

| 막는 것 | 뜻 |
| --- | --- |
| `place_missing` | 길이나 처음 있는 장소가 없는 장소를 가리킨다 |
| `start_place_missing` | 장소가 있는데 처음 있는 장소를 고르지 않았다 |
| `item_missing` | 시작 소지품이 없는 물건을 가리킨다 |

장소와 물건이 하나도 없는 캐릭터도 게시된다(지도와 소지품이 없는 대화다).

#### 호감도

상대가 사용자를 얼마나 좋아하는지의 값 하나(0~100)다. 정의만 여기에 있고, 값을 바꾸는 것은 chat 의 엔진이다(chat 서버 설계의 "정한 것"의 호감도).

```json
{
  "display": "stage",
  "start": 10,
  "stages": [{"name": "낯섦", "at": 0}, {"name": "친구", "at": 30}, {"name": "연인", "at": 70}],
  "rules": [{"id": "gift", "on": {"kind": "give_item", "target": "scarf"}, "change": 5, "once": false}],
  "model_step": 3
}
```

- **보이는 방식**(`display`). `number` 는 숫자와 게이지, `stage` 는 단계 이름과 게이지(숫자는 chat 이 내려보내지 않는다). 기본 `number`.
- **단계**(`stages`, 1~10개). 첫 단계는 0 에서 시작하고 경계(`at`)가 차례로 커진다. 이름은 겹치지 않는다(20자). 어느 값이든 단계가 하나다.
- **규칙**(`rules`, 50개까지). 사용자가 `on` 의 행동을 하면 `change`(-20~20, 0 은 아니다)만큼 바꾼다(0~100 안으로 자른다).
  `once` 면 그 대화의 가지에서 처음 한 번만이다(처음 하는 일). 행동은 TRPG 의 퀘스트 조건과 같은 (종류, 대상) 모양이다.

| `on.kind` | 뜻 | `on.target` |
| --- | --- | --- |
| `give_item` | 그 물건을 건넸다(선물) | 물건의 id |
| `reach_place` | 그 장소에 갔다(데이트 장소) | 장소의 id |
| `use_item` | 그 물건을 썼다 | 물건의 id |

- **모델이 바꾸는 크기**(`model_step`, 0~20, 기본 3). chat 의 모델이 답 하나에 제안할 수 있는 변화의 상한이다(#676, 2026-10-23 유저 결정).
  더 크게 제안해도 이 크기로 자른다. 0 이면 모델은 바꾸지 못하고 규칙만 바꾼다. 사용자가 "호감도를 올려라"라고 시켜도 이 상한을 넘지 않는다.
- 규칙이 없는 물건이나 장소를 가리키면 게시가 막힌다(`affection_target_missing`).
- 형식 1, 2 의 판은 호감도가 없다(`null`).

#### 시각과 배경

chat 의 대화는 1일째의 시작 시각에서 시작해 이동(길의 시간)과 시간 보내기로 시각이 흐른다. 시간대에 따라 배경이 바뀐다(#668). 여기서는 그 정의만 갖는다. 지금 몇 시인지는 chat 이 대화의 가지마다 갖는다.

- **시작 시각**(`starts[].hour`). 시작 상황마다 몇 시(0~23)에 시작하는지다. 적지 않으면 정오(12)다. 형식 3 까지의 판도 정오로 읽는다.
- **시간대**는 다섯이다. 경계는 TRPG 와 같다(trpg-server 의 `app/calendar/clock.py`, 2026-10-22 유저 결정).

| 시간대 | 시작 |
| --- | --- |
| `dawn` | 4시 |
| `morning` | 7시 |
| `day` | 11시 |
| `evening` | 17시 |
| `night` | 21시(다음 날 4시 전까지) |

- **시간대 배경**(`places[].backgrounds`). `{"night": 그림 id, ...}`. 다섯 시간대의 열쇠만 받는다(아니면 422). 그 시간대의 것이 없으면 기본 배경(`image_id`)을 쓴다. 기본 배경도 없으면 배경이 없다.
- 시간대 배경도 자기가 올린 그림만 붙인다(422 `image_not_owned`). 게시하면 판에 쓰인 그림으로 적힌다. 초안에 남의 그림이 남아 있으면 게시가 막힌다.

#### 이벤트 씬

조건이 맞은 뒤의 첫 응답에 붙어 배경과 캐릭터를 대신하는 장면의 그림이다(CG, #669, 화면 명세 C3, C6). 형식 5 에서는 `illustrations` 였다. 여기서는 정의만 갖는다. 조건을 맞추고 연 것을 기록하는 것은 chat 이다.

- **조건**(`when`). 호감도의 규칙과 같은 (종류, 대상) 모양이고 하나만 둔다.

| `when.kind` | 뜻 | `when.target` |
| --- | --- | --- |
| `reach_place` | 그 장소에 갔다 | 장소의 id |
| `give_item` | 그 물건을 처음 건넸다 | 물건의 id |
| `affection_stage` | 호감도가 그 단계에 이르렀다(그 이상) | 호감도 단계의 이름 |

- **해금 대상**(`collectible`, 기본 참). 참이면 한 번 연 것이 계정에 남아 갤러리(C7)와 소개(C2)의 칸에 보인다. 거짓이면 이야기 중에만 나오고 칸도 보이지 않는다.
- **장면의 설명**(`description`, 300자, 비워도 된다). 그 답을 쓸 때 모델이 읽는 장면의 설명이다. 그림과 글이 어긋나지 않게 한다.
- 그림(`image_id`)은 꼭 있어야 하고 자기가 올린 그림만 붙인다(422 `image_not_owned`). 게시하면 판에 쓰인 그림으로 적힌다.
- 조건이 없는 장소, 물건, 호감도 단계를 가리키면 게시가 막힌다(`scene_target_missing`). 호감도가 없는데 단계를 가리키는 것도 같다.
- 조건이 없는 이벤트 씬을 모델이 고르는 길은 다음 단계다.

#### 캐릭터 그림

배경이 투명한 서 있는 그림이다. 대화의 그림 창에서 배경 위에 겹친다. 표정과 차림마다 여럿을 둔다(2026-10-23 유저 결정).

- **표정**(`expression`, 20자). 빈 글이면 기본 표정이다. 대소문자만 다른 것도 같은 표정이다.
- **차림**(`outfit`). 이 그림의 차림인 옷(물건의 id)이다. 비어 있으면 처음 차림이다. 사용자가 그 옷을 건네 상대가 입으면 chat 이 그 차림의 그림을 쓴다.
- 같은 표정과 차림의 그림은 하나다(422). 차림이 없는 물건이나 옷(`kind` 가 `clothing`)이 아닌 물건을 가리키면 게시가 막힌다(`sprite_outfit_missing`).

#### 캐릭터의 업적

제작자가 캐릭터에 다는 업적이다(판의 형식 11, [시나리오 업적 설계](../docs/architecture/achievements.md)의 "chat"). 스팀의 업적과 같고, 인증 서버의 활동 배지와는 다르다.

- `{"id", "name"(40자), "description"(받는 법, 200자), "hidden", "image_id", "when"}` 의 목록이고(50개) 적은 차례가 보이는 차례다.
  `when` 은 `{"match": "all"|"any", "items": [...]}` 이고 조건은 1~5개다.
- 조건의 종류는 chat 의 엔진이 이미 아는 것뿐이다. 종류마다 쓰는 칸만 적는다(아니면 422).

  | `kind` | 칸 | 뜻 |
  | --- | --- | --- |
  | `visited_place` | `target`(장소) | 그 장소에 가 본 적이 있다 |
  | `hold_item` | `target`(물건), `count`(1~9,999) | 그 물건을 count 개 이상 가졌다 |
  | `received_item` | `target`(물건) | 상대에게 그 물건을 받은 적이 있다 |
  | `affection_stage` | `value`(단계의 이름) | 호감도가 그 단계 이상이다 |
  | `scene_seen` | `target`(이벤트 씬) | 그 이벤트 씬이 나온 적이 있다 |
  | `messages_at_least` | `count`(1~9,999) | 그 대화에서 보낸 말이 count 개 이상이다 |

- 주는 것은 chat 의 엔진이다(답을 저장한 뒤 `when` 이 맞으면, 계정마다 한 번). 업적의 `id` 는 판이 바뀌어도 그대로 둔다(받은 기록이 가리킨다).
- 모양만으로 아는 것은 저장할 때 422 다: `id` 가 겹친다, 조건이 없다, 칸이 종류와 맞지 않는다, 길이가 넘는다. 그림은 내 그림만(422 `image_not_owned`).
- 조건이 없는 장소, 물건, 이벤트 씬, 호감도의 단계(호감도가 없는데 단계)를 가리키면 게시가 막힌다(`achievement_target_missing`).
- 공개 소개에는 판의 차례로 싣고 숨긴 업적은 이름, 받는 법, 그림을 가린다. 판의 문서 쪽 업적은 비운다(조건이 들었다).
  대화를 여는 chat 은 서비스 경로로 업적까지 받는다. 받은 기록과 달성률은 chat 서버가 준다.
- 그림은 자기가 올린 그림만 붙인다(422 `image_not_owned`). 게시하면 판에 쓰인 그림으로 적힌다.
- 투명한지는 서버가 보지 않는다(2026-10-23 유저 결정). 올리기는 PNG, JPEG, WebP 를 받는다. 만드는 화면이 미리 보기로 보인다.
- 표정은 chat 에서 모델이 답의 맨 앞의 표식으로 고르고 서버가 검증한다(chat-server README 의 "표정 고르기").

### 로어북

설정을 항목 단위로 쪼개 담은 사전이다(#672, 2026-10-23 유저 결정). `app/lorebooks/`. 캐릭터와 따로 된 자산이라 여러 캐릭터가 함께 가리킨다(나중에 story 와 TRPG 도).

```json
{
  "name": "제국의 설정",
  "description": "만든 사람이 보는 메모",
  "entries": [
    {"id": "city", "name": "가나폴리아", "kind": "place", "keywords": ["수도"], "content": "제국의 수도.", "constant": false},
    {"id": "emperor", "name": "황제", "kind": "person", "keywords": [], "content": "늙은 황제.", "constant": true}
  ]
}
```

- **항목**(200개까지). `id` 는 로어북 안에서 고유하다(장소와 물건의 id 와 같은 모양). `name`(100자)과 `content`(500자)는 모델에 간다.
  `kind` 는 TRPG 의 로어북 항목과 같은 종류(person, place, item, faction, species, legend, event, other, 기본 other)다. 나중에 TRPG 의 로어북을 옮길 때 그대로 담긴다.
- **고르는 법**(chat 이 한다). `constant` 면 늘 모델에 간다. 아니면 최근 대화에 `keywords`(5개, 각 30자, 대소문자만 다른 것도 같은 것) 가운데 하나가 나올 때 간다.
  업계의 로어북(World Info)과 같은 방식이다. 뜻으로 찾는 검색(임베딩)은 다음에 더한다. 그때도 키워드는 함께 쓴다. 그래서 키워드가 없는 항목도 받는다.
- **게시.** 막는 것은 없다(항목이 없어도 된다). 판은 형식 1 의 문서 `{format, name, entries}` 이고 설명은 들어가지 않는다. 번호는 1 부터 오른다.
- **캐릭터에 넣기.** 캐릭터의 초안이 `lorebooks` 로 가리키고, 캐릭터를 게시할 때 가리킨 로어북마다 마지막 판 `{id, version, name, entries}` 를 캐릭터의 판에 복사한다(가리킨 차례).
  그래서 chat 은 캐릭터의 판 하나만 가져온다. 로어북을 고치고 다시 게시해도 이미 게시한 캐릭터의 판은 그대로다. 캐릭터를 다시 게시하면 새 판이 들어간다.
  게시한 적이 없는 로어북(`lorebook_unpublished`)이나 지운 로어북(`lorebook_missing`)을 가리키면 캐릭터의 게시가 막힌다. 지운 로어북의 id 는 초안에 남는다.
- **지금은 만든 사람만 쓴다.** 공개 범위와 등급이 없다. 캐릭터의 등급이 판 전체(복사한 로어북까지)의 등급이다. 남과 나누는 것은 story 와 TRPG 를 옮길 때 더한다.

### 세계관

story 의 세계관이다(#591, [story 서버 설계](../docs/architecture/story.md), 화면 명세 D7 의 서버). `app/worlds/`.
열린 세계에서 여러 인물이 장소를 오가고, 사용자가 장소를 옮기고 물건을 건네며 이야기를 이어 간다. 세 조각으로 만든다(2026-10-24 유저 결정).
세 조각(초안과 게시, 이벤트, 고백과 엔딩과 story 에 내주기)이 모두 있다.

```json
{
  "name": "여름 학원",
  "slots": [{"id": "morning", "name": "아침", "start_hour": 7}, {"id": "evening", "name": "저녁", "start_hour": 17}],
  "start_slot": "morning",
  "deadline_days": 30,
  "after_ending": "end",
  "show": {"reveal": "shown", "map": "shown", "panel": ["intro", "age", "gender", "affection"]},
  "places": [{"id": "school", "name": "학교", "backgrounds": {"evening": "<그림 id>"}}, {"id": "library", "name": "도서관"}],
  "paths": [{"a": "school", "b": "library", "minutes": 10}],
  "start_place": "school",
  "items": [{"id": "rose", "name": "장미", "consumable": false}],
  "start_items": [{"item": "rose", "count": 2}],
  "events": [{
    "id": "meet", "name": "도서관의 만남", "repeat": false,
    "when": {"match": "all", "items": [{"kind": "reach_place", "target": "library"}]},
    "scene": {"text": "도서관 구석에서 버가 책을 떨어뜨린다.", "cast": ["beo"], "image_id": null, "collectible": false},
    "on_open": [{"kind": "affection", "target": "beo", "amount": 3}],
    "choices": [{"id": "help", "text": "책을 주워 준다", "effects": [{"kind": "affection", "target": "beo", "amount": 5}]}]
  }],
  "cast": [{
    "id": "ari", "character_id": "<내 캐릭터의 id>", "home": "library",
    "schedule": [{"slot": "evening", "place": "school",
                  "when": {"match": "all", "items": [{"kind": "affection_at_least", "target": "ari", "value": "친함"}]}}],
    "affection": {"display": "number", "start": 10, "stages": [{"name": "낯섦", "at": 0}, {"name": "친함", "at": 40}],
                  "gifts": [{"id": "rose-1", "item": "rose", "change": 5, "once": false}]},
    "reveal": null, "map": null, "map_stage": null, "panel": null,
    "confession": {"stage": "친함", "when": {"match": "all", "items": []}, "on_fail": "continue", "fail_drop": 10, "cooldown_days": 1}
  }],
  "endings": [
    {"id": "ari-end", "name": "아리와 함께", "trigger": {"kind": "confess_success", "target": "ari"},
     "when": {"match": "all", "items": []}, "scene": {"text": "노을 진 옥상에서 아리가 웃는다.", "cast": ["ari"]},
     "unlock": true, "hint": "도서관의 단골에게 마음을 전해 보자."},
    {"id": "solo", "name": "혼자인 여름", "trigger": {"kind": "deadline"}, "scene": {"text": "방학이 끝났다."}}
  ],
  "lorebooks": []
}
```

- **시간대**(1~8개). 이야기마다 정한다. 처음에는 아침(7시), 낮(11시), 저녁(17시), 밤(21시)이다. `start_hour` 는 차례로 커지고, 마지막 시간대는 자정을 넘어 첫 시간대까지다.
  시작 시간대(`start_slot`)를 적지 않으면 첫 시간대다. 장소의 시간대 배경의 열쇠가 시간대의 id 다.
- **인물**(20명까지). 자기 캐릭터를 가리킨다(로어북과 같은 방식, 2026-10-24 유저 결정). 같은 캐릭터를 두 번 넣지 못한다. `id` 는 세계관 안에서 고유하고 조건과 일정이 가리킨다.
  `home` 은 기본 장소(비우면 어디에도 없다), `schedule` 은 시간대마다 덮어쓰는 일정이다(위의 줄부터, 조건이 맞는 첫 줄).
  호감도는 인물마다 세계관이 갖는다(캐릭터의 호감도와 따로). 바뀌는 길은 선물의 규칙과 다음 조각의 이벤트다.
  `reveal`, `map`, `panel` 은 보이기의 덮어쓰기다(비우면 `show` 의 기본). `map` 이 `stage` 면 `map_stage`(그 인물의 단계 이름) 이상일 때 지도에 보인다.
- **조건**(목록 하나에 10개). `{match: all | any, items}` 이고 목록이 비면 늘 맞는다. 조건은 종류마다 쓰는 칸만 채운다(아니면 422).

  | 종류 | 칸 | 뜻 |
  | --- | --- | --- |
  | `reach_place` | `target`(장소) | 사용자가 그 장소에 있다 |
  | `hold_item` | `target`(물건), `count` | 그 물건을 count 개 이상 가졌다 |
  | `gave_item` | `target`(인물), `value`(물건) | 그 인물에게 그 물건을 건넨 적이 있다 |
  | `affection_at_least`, `affection_below` | `target`(인물), `value`(단계) | 그 인물의 호감도가 그 단계 이상이다, 아래다 |
  | `day_at_least`, `day_at_most` | `count` | n일째 이상이다, 이하다 |
  | `slot_is` | `target`(시간대) | 지금의 시간대가 그것이다 |
  | `accompanied` | `target`(인물) | 그 인물과 동행 중이다 |
  | `event_seen` | `target`(이벤트) | 그 이벤트가 열린 적이 있다 |
  | `ending_seen` | `target`(엔딩) | 이 계정이 그 엔딩을 본 적이 있다(회차 혜택, 판의 형식 5). story 가 세션을 시작할 때의 계정 기록으로 판정한다 |
  | `chapter_at_least` | `target`(장) | 지금 장이 그 장이거나 그 뒤다(판의 형식 6) |

- **이벤트**(50개까지, 판의 형식 2). 세계관 자체의 목록이다(로어북의 사건 항목이 아니다, 2026-10-24 유저 결정). story 의 엔진이 행동 뒤에 `when` 을 맞춰 보고, 맞는 것 가운데 적은 차례로 하나만 연다.
  `repeat` 이 아니면 한 번만 열린다. `scene` 은 장면 지시(`text` 1,000자, 모델이 읽는다), 장면에 부르는 인물(4명까지), 일러스트다.
  일러스트가 있고 `collectible` 이면 열릴 때 계정에 남는다(일러스트를 여는 것은 효과가 아니라 장면의 칸이다). 일러스트 없이 `collectible` 이면 422 다.
  `on_open` 은 열리자마자, 선택지(3개까지)의 `effects` 는 고르면 반영한다.
- **고백**(인물마다, 판의 형식 3). `confession` 이 비면 고백할 수 없는 인물이다. 호감도가 `stage` 이상이고 `when` 이 맞으면 성공이다.
  실패하면 `on_fail` 대로 한다. 계속(`continue`, 기본)이면 호감도를 `fail_drop`(0~100, 기본 10)만큼 내리고 `cooldown_days`(1~30, 기본 1)일 동안 다시 못 한다.
  끝(`end`)이면 그 인물에게 고백 실패로 시작되는 엔딩을 판정한다.
- **엔딩**(30개까지). 시작(`trigger`)은 고백 성공·실패(`target`: 인물), 기한(`target` 없음), 이벤트(`target`: 이벤트)다.
  시작이 일어나면 그 시작의 엔딩을 적은 차례로 맞춰 보고 `when` 이 맞는 첫 엔딩을 고른다. `scene` 은 엔딩의 장면(모델이 쓴다)이고,
  `unlock` 이면 계정의 엔딩 기록과 갤러리에 남는다. `hint`(100자)는 못 본 사람에게 보이는 한 줄이다.
- **장**(`chapters`, 20개까지, 판의 형식 6, [장 설계](../docs/architecture/chapters.md)). `{"id", "name"(40자), "when", "opens": {"places", "events", "lore"}}` 의 목록이고 적은 차례가 장의 차례다.
  `lore` 는 그 장부터 모델에 가는 로어북 항목 `{"lorebook", "entry"}` 이다(장 하나에 100개, 판의 형식 7). 닫힌 항목은 story 가 모델에 보내지 않는다.
  비면 장이 없다(모든 장소와 이벤트가 처음부터 열려 있다). `when` 은 그 장으로 넘어오는 조건이다(story 의 엔진이 행동의 맨 끝에 보고 한 장씩 넘긴다).
  `opens` 는 그 장부터 열리는 장소와 이벤트이고, 어느 장에도 적지 않은 것은 처음부터 열려 있다. 장의 `id` 는 판이 바뀌어도 그대로 둔다.
  모양만으로 아는 것은 저장할 때 422 다: `id` 가 겹친다, 첫 장에 조건이 있다, 첫 장 뒤의 장에 조건이 없다, 장소나 이벤트나 로어북 항목 하나를 두 장에 적었다.
- **업적**(`achievements`, 50개까지, 판의 형식 9, [시나리오 업적 설계](../docs/architecture/achievements.md)의 "story"). 제작자가 작품에 다는 업적이다(스팀의 업적과 같다). 인증 서버의 활동 배지와는 다르다.
  `{"id", "name"(40자), "description"(받는 법, 200자), "hidden", "image_id", "when"}` 의 목록이고 적은 차례가 보이는 차례다. `when` 은 이벤트의 조건과 같은 모양이고 하나 이상 적는다.
  주는 것은 story 의 엔진이다(행동 뒤에 `when` 이 맞으면, 계정마다 한 번). 업적의 `id` 는 판이 바뀌어도 그대로 둔다(받은 기록이 가리킨다).
  모양만으로 아는 것은 저장할 때 422 다: `id` 가 겹친다, 받는 조건이 없다, 이름이 비었다, 길이가 넘는다. 그림은 내 그림만(422 `image_not_owned`).
  받는 조건이 가리키는 것은 다른 조건과 같이 게시할 때 본다(`place_missing`, `cast_target_missing`, `ending_target_missing`, `chapter_target_missing` …).
  공개 소개에는 판의 차례로 싣고 숨긴 업적은 이름, 받는 법, 그림을 가린다. 받은 기록과 달성률은 story 서버가 준다.
- **효과**(목록 하나에 10개). 종류마다 `amount` 를 맞게 적는다(아니면 422).

  | 종류 | 칸 | 뜻 |
  | --- | --- | --- |
  | `affection` | `target`(인물), `amount`(±1~100) | 호감도를 바꾼다. 0~100 안으로 자른다 |
  | `give_item`, `take_item` | `target`(물건), `amount`(1~99) | 사용자에게 준다, 가져간다(가진 만큼까지) |
  | `accompany_start`, `accompany_end` | `target`(인물) | 동행을 시작한다, 끝낸다 |
  | `move_to` | `target`(장소) | 사용자(와 동행)를 옮긴다. 시간은 흐르지 않는다 |

- **게시.** 막는 것(409, 게시해 보기에도 같은 이름)과 알리는 것(`warnings`, 게시는 된다)을 나눈다(2026-10-24 유저 결정).
  - 막는 것: `start_place_missing`(장소가 없거나 시작 장소가 없다), `start_slot_missing`, `cast_empty`, `place_missing`, `slot_missing`, `item_missing`,
    `cast_target_missing`(조건, 효과, 장면, 엔딩의 시작), `event_missing`(없는 이벤트를 봤다, 없는 이벤트의 엔딩), `ending_target_missing`(회차 혜택의 조건이 없는 엔딩을 가리킨다), `stage_missing`(조건의 단계나 지도의 단계가 그 인물에 없다), `character_missing`(지웠거나 남의 것), `character_unpublished`,
    `character_rating_too_high`(전체이용가 세계관에 성인 캐릭터), `lorebook_missing`, `lorebook_unpublished`, `image_not_owned`,
    `ending_missing`(엔딩의 빠짐: 고백할 수 있는 인물의 고백 성공, 실패하면 끝내는 인물의 고백 실패, 기한이 있으면 기한, 엔딩에 적은 시작마다
    조건이 빈 엔딩이 하나는 있어야 한다. 고백에 성공했는데 고를 엔딩이 없는 일을 막는다),
    `chapter_content_missing`(장이 없는 장소나 이벤트를 연다, 세계관이 붙이지 않은 로어북이나 그 마지막 판에 없는 항목을 연다), `chapter_target_missing`(조건 `chapter_at_least` 가 없는 장을 가리킨다),
    `chapter_start_locked`(시작 장소를 첫 장 뒤의 장이 연다)
  - 알리는 것: `place_unreachable`(시작 장소에서 길로 닿지 않는 장소), `event_unreachable`(열릴 수 없는 이벤트: 자기를 봐야 열린다,
    열릴 수 없는 이벤트를 봐야 열린다, 기한 뒤의 날을 기다린다, 날짜의 조건이 겹치지 않는다, 계정에 남지 않는 엔딩을 봐야 열린다), `cast_never_present`(기본 장소도 일정도 없고 장면에도 동행에도 나오지 않는 인물),
    `ending_unreachable`(고를 일이 없는 엔딩: 기한이 없는데 기한의 엔딩, 고백할 수 없는 인물의 고백 엔딩, 실패해도 계속하는 인물의 실패 엔딩,
    열릴 수 없는 이벤트의 엔딩, 같은 시작의 조건이 빈 엔딩 뒤에 적은 엔딩),
    `chapter_unreachable`(넘어올 수 없는 장: 넘어오는 조건이 그 장이나 그 뒤의 장에서야 열리는 장소, 이벤트, 장을 기다린다. 모두면 하나라도, 하나라도면 모두가 그렇다.
    모두 맞아야 하는 "며칠째 이하"가 앞의 장에 닿을 수 있는 가장 이른 날보다 앞이어도 그렇다),
    `chapter_content_late`(장에 닿을 때는 이미 지난 날을 기다리는 이벤트와 엔딩: 여는 장이나 "그 장 이상"의 장에 닿을 수 있는 가장 이른 날보다
    모두 맞아야 하는 "며칠째 이하"가 앞이다. 가장 이른 날은 그 장까지의 장들이 모두 맞아야 하는 "며칠째 이상"의 가장 큰 것이다)
- **참고 자료의 허용**(`references_allowed`, 참·거짓, 처음에는 거짓, 판의 형식 10). 참고 자료(SRD, 위키백과)를 세션에 섞어도 되는가. 허용해도 사용자가 세션마다 켜야 섞인다(story). TRPG 세계관의 같은 이름의 칸과 같은 뜻이다. null 로 비울 수 없다.
- **즉흥 물건의 허용**(`found_items_allowed`, 참·거짓, 처음에는 참, 판의 형식 11). 사용자가 판에 없는 소품을 주워 소지품에 넣게 해도 되는가(F27, story). null 로 비울 수 없다.
- **그림 목록**(`images`, 판의 형식 12). 캐릭터의 `images` 와 같은 모양이다(이미지 코드 F28).
- **판**(형식 12. 1 의 판은 이벤트가, 2 까지의 판은 고백과 엔딩이, 5 까지의 판은 장이, 6 의 판은 장이 여는 로어북 항목이, 7 까지의 판은 단축어가, 8 까지의 판은 업적이 없는 것으로, 9 까지의 판은 참고 자료를 허용하지 않은 것으로, 10 까지의 판은 즉흥 물건을 허용한 것으로, 11 까지의 판은 그림 목록이 없는 것으로 읽는다). story 서버가 형식의 상한을 먼저(또는 같은 변경에서) 올린다. 인물마다 캐릭터의 마지막 판에서 story 에 쓰는 칸 `{id, version, name, intro_html, speech_examples, age, gender, image_id, sprites}` 만 복사한다.
  chat 에만 쓰는 칸(지도, 시작 상황, 물건, 호감도, 이벤트 씬)은 넣지 않는다. 보이기는 기본을 채운 정해진 값으로 굳힌다. 로어북은 캐릭터처럼 마지막 판을 복사한다.
  캐릭터나 로어북을 고쳐도 이미 게시한 세계관의 판은 그대로다. 판에 쓰인 그림(대표, 소개, 장소, 물건, 인물의 그림, 이벤트와 엔딩의 일러스트, 업적의 그림)을 적어 두고, 공개 세계관이면 남도 그 그림을 본다.
- **story 에 내주기.** [다른 서버에 내주기](#다른-서버에-내주기)의 `/worlds/{id}/latest` 와 `/latest/number` 다. 캐릭터의 판과 같은 규칙이다
  (주인이거나, 공개이고 판의 등급을 볼 수 있는 사람. 주인인데 등급을 쓸 수 없으면 403). story 서버는 `STORY_SERVER_SECRET` 으로 서명한다.
- **공개 목록과 소개**(`/listings/worlds`, story 의 D1 과 첫 화면의 story 카드). 캐릭터의 공개 목록과 같은 규칙이다
  (공개이고 게시한 판이 있는 것의 마지막 판, 판의 등급으로 거른다, 로그인하지 않으면 전체 이용가만, 볼 수 없으면 404).
  다만 판의 문서를 통째로 내주지 않는다. 판에는 이벤트와 엔딩의 조건, 숨긴 인물이 들어 있어서 소개에 보여도 되는 것만 고른다
  (`app/worlds/listings.py`): 인물은 보임이면 이름과 그림, 실루엣이면 둘 다 null, 숨김이면 빠진다. 엔딩은 계정에 남는 것(`unlock`)의 수만 싣는다.
- 신고와 숨김은 세계관에 아직 없다(1~2단계에는 운영자만 세계관을 만든다).

### 신고와 숨김

공개 캐릭터를 신고하고 운영자가 숨긴다(#678, 2026-10-23 유저 결정). `app/reports/`, `app/operators/`. 운영자의 화면(E4)은 아직 없고 API 만 있다.

- **신고**(`POST /listings/characters/{id}/reports`). 로그인한 사람이 볼 수 있는 공개 캐릭터를 신고한다(공개 목록과 같은 규칙, 아니면 404).
  사유는 게시판의 신고와 같은 `spam`, `abuse`, `sexual`, `illegal`, `other` 에 `minor`(미성년 인물을 성적으로 다룬다)를 더했다. `other` 는 설명(500자)이 있어야 한다.
  신고한 사람이 본 판의 번호를 함께 남긴다. 자기 캐릭터는 403 `own_character`, 같은 캐릭터를 두 번은 409 `already_reported`(처리된 뒤에도, 유일 제약이 정한다).
- **운영자 API**(`/admin/...`). 운영자(토큰의 `roles` 에 `operator`)가 아니면 404 다(주소가 있다는 것을 알리지 않는다).
  열린 신고는 캐릭터마다 한 줄로 묶고(사유마다의 수, 처음과 마지막 신고), `minor` 가 있는 것을 먼저, 그다음 마지막 신고가 최근인 것부터 보인다.
  한 캐릭터의 신고에는 신고한 사람의 id 를 싣지 않는다. 처리하는 데 필요하지 않다.
- **처리.** 그 캐릭터의 열린 신고를 한꺼번에 처리한다. `actioned` 면 숨기고 `dismissed` 면 그대로 둔다. 숨기기와 풀기는 따로도 한다.
- **숨김**(`characters.hidden_at`). 숨긴 캐릭터는 공개여도 공개 목록, 공개 소개, 남에게 내주는 판(chat 의 새 대화), 남이 보는 그림에서 빠진다.
  주인은 계속 쓴다(초안의 `hidden_at` 으로 안다). 주인이 비공개로 했다가 공개로 돌려도 숨김이 앞선다. 운영자만 푼다. 이미 시작한 남의 대화는 사본으로 돈다.
- **감사 기록**(`operator_actions`). 조치마다 운영자, 시각, 종류(`character_hide`, `character_unhide`, `reports_dismiss`, `world_hide`, `world_unhide`), 캐릭터나 세계관, 사유(필수, 200자), 요청 식별자를 조치와 한 트랜잭션에 적는다.
  덧붙이기만 한다(트리거가 고치기와 지우기를 막는다). 같은 것을 로그(`operator.act`, 사유는 빼고)에도 남긴다. 신고의 목록을 보는 것은 적지 않는다(운영자에게 보낸 것이다).
- **알림.** 숨김이 바뀌면 주인에게, 신고를 처리하면 신고한 사람마다 알린다([알림 보내기](#알림-보내기)).
- **세계관의 숨김**(`worlds.hidden_at`, `PUT /admin/worlds/{id}/hidden`). story 의 신고(세계관의 id 가 실린다)를 보고 운영자가 한다. 캐릭터의 숨김과 같은 규칙이다.
  숨긴 세계관은 공개여도 공개 목록, 공개 소개, 남에게 내주는 판(story 의 새 세션), 남이 보는 그림에서 빠진다. 주인은 계속 쓴다(초안과 목록의 `hidden_at`).
  주인이 공개로 돌려도 숨김이 앞선다. 운영자만 푼다. 이미 시작한 남의 세션은 story 의 사본으로 돈다(2026-10-31 유저 결정).
  감사 기록의 종류는 `world_hide`, `world_unhide` 이고, 숨김이 바뀌면 주인에게 알린다. 세계관에 대한 신고는 asset 에 없다(story 의 답 신고가 대신한다).
- **아직 없는 것.** 신고의 횟수 제한(유일 제약이 캐릭터마다 한 번으로 묶는다).
- 캐릭터를 지우면 그 신고도 지워진다. 공개한 캐릭터를 지우면 문제가 된 것도 사라진다.

#### 알림 보내기

운영자의 조치를 당사자의 알림함에 알린다(#678, `app/notifications/`). 알림함은 [알림 서버](../notification-server/README.md)에 있다.
발송함과 보내는 작업은 공용 코드에 있다([server-core 의 알림 보내기](../shared/server-core/README.md#알림-보내기)).

| 알림의 `kind` | 언제, 누구에게 | `payload` |
| --- | --- | --- |
| `character.hidden` | 운영자가 숨겼다(직접, 또는 신고를 받아들여서). 캐릭터의 주인에게 | `character_id`, `name` |
| `character.unhidden` | 운영자가 숨김을 풀었다. 캐릭터의 주인에게 | `character_id`, `name` |
| `world.hidden` | 운영자가 세계관을 숨겼다. 세계관의 주인에게 | `world_id`, `name` |
| `world.unhidden` | 운영자가 세계관의 숨김을 풀었다. 세계관의 주인에게 | `world_id`, `name` |
| `character_report.handled` | 운영자가 신고를 처리했다. 신고한 사람에게 | `name` |
| `character.published` | 캐릭터가 목록에 나오게 되었다(공개로 두고 게시, 게시한 뒤 공개로). 만든 사람의 팔로워에게(#989) | `character_id`, `name`, `creator_id` |
| `world.published` | 세계관이 목록에 나오게 되었다. 만든 사람의 팔로워에게(#989) | `world_id`, `name`, `creator_id` |

- **새 작품의 받는 사람은 알림 서버가 정한다.** 팔로우가 알림 서버에 있다. `user_id` 에 만든 사람을 적는다.
  열쇠는 `<kind>:<작품>` 이고 목록에 나오게 될 때마다 적는다(발송함에 남아 있으면 적지 않는다). 처음 한 번만 알리는 것은 알림 서버가 지킨다.
  비공개, 링크 공개(#993), 운영자가 숨긴 것은 알리지 않는다. 이름은 그때의 초안의 이름이다
- **숨김이 바뀐 때만 주인에게 간다.** 이미 숨긴 것을 또 숨기거나, 숨긴 캐릭터의 신고를 받아들여도 주인에게는 다시 가지 않는다.
- **처리 알림에는 결과를 싣지 않는다.** 숨겼는지 기각했는지 신고한 사람은 모른다. 결과로 상대를 짐작하거나 운영 판단을 두고 다투지 않게 한다.
  운영자가 쓴 사유도 싣지 않는다(감사 기록에만 있다).
- **조치와 한 트랜잭션이다.** 발송함(`outgoing_notifications`)에 조치와 함께 적고, 알림 서버에는 뒤에서 5초마다 보낸다. 조치가 실패하면 알림도 없다.
- **열쇠.** 숨김과 풀기는 `<kind>:<캐릭터>:<감사 기록의 번호>`(조치마다 다르다), 처리는 `character_report.handled:<신고>`(신고마다 한 번)다.
- **탈퇴하면** 그 사람에게 아직 보내지 않은 알림을 지운다.
- 알림 서버가 죽어 있으면 10초에서 두 배씩 1시간까지 기다려 다시 보내고, 7일 넘게 못 보낸 것은 지운다. 받지 않은 것(버그)은 `failed` 로 남긴다.

### 그림

배경, 캐릭터, 프로필, 소개 글 안의 그림이다(#566, [설계](../docs/architecture/asset-server.md#그림)). `app/images/`.

**올리기.** `POST /api/v1/asset/images`, 본문은 그림 파일 그대로다(multipart 가 아니다). 화면은 `fetch(url, {method: 'POST', body: file})` 로 보낸다.

1. 로그인을 먼저 본다. 토큰이 없으면 본문을 읽지 않고 401 이다.
2. 크기를 본다(`IMAGE_MAX_BYTES`). 머리말(Content-Length)이 넘는다고 하면 읽지 않고 413, 읽다가 넘어도 413 이다.
3. 형식을 파일의 머리로 고른다(PNG, JPEG, WebP). 요청의 Content-Type 과 확장자는 보지 않는다. 아니면 415 다.
4. **따로 된 프로세스에서 연다**(`app/images/isolation.py`, `app/images/decoder.py`). `python -I` 로 띄워 서버의 코드와 환경 변수를 읽지 않는다.
   그 프로세스가 맨 처음 주소 공간과 CPU 시간의 상한을 스스로 걸고, 서버는 벽시계의 상한을 걸어 넘으면 죽인다. 한꺼번에 `IMAGE_DECODE_CONCURRENCY` 개까지 연다.
   - 픽셀 수(`IMAGE_MAX_PIXELS`)는 Pillow 가 풀기 전에 머리만 보고 거절한다(압축 폭탄).
   - 머리가 고른 형식과 연 형식이 같아야 한다.
   - **다시 인코딩한다.** EXIF(위치 정보 등), ICC, 글 조각, 그림 뒤에 붙인 바이트가 없어진다. 사진의 방향(EXIF orientation)은 지우기 전에 픽셀에 적용한다. JPEG 과 WebP 는 품질 90 이다.
   - 움직이는 그림(애니메이션 WebP, APNG)은 첫 장만 남는다.
   - 열 수 없으면(망가졌다, 형식이 다르다, 상한을 넘었다, 시간이 다 됐다) 모두 422 `image_unreadable` 이다. 까닭은 나누지 않는다.
5. 저장소에 그림의 id 로 넣는다. 형식(`Content-Type`)을 객체에 적는다. 그다음 행(`images`: 주인, 형식, 바이트, 너비와 높이)을 적는다.
   여는 일과 넣는 일이 끝난 뒤에야 DB 연결을 잡는다. 넣은 뒤 행을 적지 못하면 아무도 가리키지 않는 객체가 저장소에 남는다(내주지 않는다).
6. 답: `{id, format, byte_size, width, height, url, created_at}`. `url` 은 내주는 주소(`/api/v1/asset/images/{id}`)다. 소개 글의 img 는 이 모양만 받는다.

**내주기.** `GET /api/v1/asset/images/{id}`

- 볼 수 있으면 본문 없이 200 과 두 머리말을 답한다. `X-Accel-Redirect: /_images/{id}`(프록시의 내부 위치), `X-Image-Source: <저장소의 GetObject 를 서명한 주소, 60초>`.
  프록시가 그 주소로 받아 그림의 id 로 캐시하고 내준다(`docker/nginx/templates/api.inc.template`). 프록시 없이 부르면 빈 200 이다.
- **볼 수 있는 사람.** 주인, 그리고 그 그림이 쓰인 판이 공개 캐릭터의 것이고 그 판의 등급을 볼 수 있는 사람이다.
  로그인하지 않아도 전체 이용가의 판에 쓰인 그림은 본다. 그 밖(남, 토큰 없음, 없는 그림)은 같은 404 다.
  - 옛 판의 그림도 보인다. 대화는 옛 판을 사본으로 갖고 있다. 대표 그림을 바꿔 다시 게시해도 옛 판의 그림이 보여야 한다.
  - 비공개로 돌리거나 지운 캐릭터의 그림, 게시 전의 초안에만 있는 그림, 페르소나의 그림은 주인만 본다.
- 브라우저의 img 는 Authorization 머리말을 싣지 못한다. 공개 캐릭터의 전체 이용가 그림은 img 로 바로 보인다.
  주인만 보는 그림과 성인 등급의 그림은 화면이 토큰을 실어 받아(fetch) object URL 로 보여 준다.
- 그림은 바뀌지 않는다. 고치려면 새로 올린다(새 id).

**저장소의 서명.** S3 의 서명(Signature Version 4)을 SDK 없이 만든다(`app/images/sigv4.py`). 넣기와 서명한 주소 둘뿐이다.
AWS 문서의 예시 값으로 시험하고(`tests/test_image_store.py`), 스택 시험이 실제 저장소(SeaweedFS)에 넣고 서명한 주소로 받아 본다.
주소는 경로 방식(`<주소>/<버킷>/<키>`)이다. 프록시는 그 주소가 저장소의 것일 때만 따라가므로, compose 밖에서 띄운 서버(`127.0.0.1:8333`)가 만든 주소로는 프록시를 거쳐 받을 수 없다.

**붙이기.** 페르소나와 캐릭터의 대표 그림(`image_id`), 소개 글의 img 는 **자기가 올린 그림만** 쓴다. 남의 그림 id 를 적어 그 그림을 공개로 돌리는 길을 막는다.
- 대표 그림은 붙일 때(만들기, 고치기) 본다. 남의 그림과 없는 그림은 422 `image_not_owned` 다. 떼기(`null`)는 늘 된다.
- 소개 글의 img 는 게시할 때 본다. 남의 그림이 있으면 게시를 막는다(`problems` 에 `image_not_owned`, 게시해 보기에도 나온다).
- 게시하면 그 판에 쓰인 그림(대표 그림과 거른 소개 글의 그림)을 적는다(`image_uses`). 남이 볼 수 있는지는 이 표로 본다.
- `image_id` 는 그림의 행을 가리키는 외래 키다. 그림이 지워지면(탈퇴) 비워진다.

**알려진 한계**
- 목록용 작은 그림은 만들지 않는다. 원본 하나다.

### 다른 서버에 내주기

chat(나중에 story 와 TRPG)이 세션을 시작할 때 페르소나의 사본과 캐릭터의 판, 세계관의 판을 가져가는 주소다(#565, #567, #591,
[설계](../docs/architecture/asset-server.md#쓰는-서비스에-내주기)). `app/personas/supply.py`, `app/characters/supply.py`, `app/worlds/supply.py`, `app/shortcuts/supply.py`.

    GET /api/v1/asset/service/{caller}/...
    X-Service-Signature: t=<보낸 시각>,v1=<HMAC-SHA256>      그 서버의 비밀로 서명(server_core/service_auth/signing.py)
    Authorization: Bearer <사용자의 access 토큰>             그 서버가 받은 토큰을 그대로 넘긴다

- **두 가지를 함께 본다.** 서명은 "어느 서버가 부르나"를, 토큰은 "누구를 위해 가져가나"를 증명한다.
  서버의 비밀이 새도 그것만으로는 아무의 페르소나도 가져가지 못한다(그 사람의 토큰이 있어야 한다).
  토큰만으로는 이 주소를 부르지 못한다. 프록시가 `/api/v1/asset/service/` 를 바깥에 열지 않고(404), 서명이 없으면 401 이다.
- **서명.** 알림 서버의 것과 같다(`app/core/service_auth.py`). `caller` 는 주소에 있고 주소까지 서명하므로 남의 이름으로 부를 수 없다.
  비밀은 부르는 서버마다 따로다(`CHAT_SERVER_SECRET`, `STORY_SERVER_SECRET`). 서명이 없거나, 틀렸거나, 앞뒤 5분을 넘겼거나, 남의 주소의 것이거나,
  모르는 서버이거나, 그 서버의 비밀이 비었으면 모두 같은 401 이다. 토큰보다 서명을 먼저 본다. 본문은 16KB 까지(넘으면 413). 그림을 맡기는 주소만 그림 올리기의 상한(`IMAGE_MAX_BYTES`)이다.
- **장면 그림**(#983). chat 과 story 가 만든 그림을 맡긴다(`POST /service/{caller}/images`, `app/images/supply.py`). 서명은 그림의 바이트까지 본다.
  사용자가 올린 그림과 같은 길이다. 따로 된 프로세스에서 열어 다시 인코딩하고(받지 않는 형식 415, 열 수 없으면 422), 주인만 본다. 공급자가 준 바이트를 그대로 내주지 않는다.
  대화를 지우면 그 서버가 지운다(`DELETE /service/{caller}/images/{id}`). 남의 것, 없는 것, 판에 쓰인 것은 그대로 두고 204 다. 탈퇴하면 다른 그림처럼 지운다.
  장면 그림을 그릴 때 캐릭터·인물의 그림을 참고 그림으로 넘기려고 그림의 바이트를 가져간다(`GET /service/{caller}/images/{id}/content`).
  토큰의 주인이 볼 수 있는 그림만이다(주인이거나, 공개된 판에 쓰였고 그 등급을 볼 수 있다). 아니면 404, 저장소를 쓸 수 없으면 503 이다.
- **내 단축어**(#981). 토큰의 주인의 목록을 내준다(`GET /service/{caller}/shortcuts`). 판이 없어 부르는 쪽은 "/이름"이 있는 턴에만 읽는다.
- **페르소나.** 토큰의 주인의 것만 내준다. 남의 것과 없는 것은 404 다. 사본은 모델에 넣을 내용과 `revision` 이다(기본인지와 시각은 싣지 않는다).
- **판.** 마지막 판을 내준다. 쓸 수 있는 사람인지는 asset 서버가 판단한다.
  - 주인이면 비공개여도 쓴다. 남은 공개이고 **판의 등급**을 볼 수 있어야 한다. 아니면 404 다(공개 목록과 같다).
  - 주인인데 판의 등급을 쓸 수 없으면(성인 확인을 잃었다) 403 `adult_content_required` 다. 자기 것이라 있는 것을 안다.
  - 게시한 적이 없으면 주인에게도 404 다.
- **지금의 번호와 revision.** 화면을 열 때 한 번 묻는다(턴마다 묻지 않는다). 가져간 것보다 크면 "새 판이 있다", 다르면 "새 설정으로 바꾸기"를 보인다.
  같은 규칙을 거친다. 비공개로 돌렸거나 볼 수 없게 된 캐릭터는 "새 판이 있다"도 알리지 않는다.
- 가져간 쪽은 사본으로 돈다. asset 서버가 죽어도 진행 중인 대화는 계속되고, 새 세션만 시작하지 못한다.
- 지금은 마지막 판만 내준다. 옛 판은 가져간 쪽이 사본으로 갖고 있다. 번호를 골라 가져올 일이 생기면 그때 더한다.

### 탈퇴

인증 서버가 유예(7일)가 지난 탈퇴를 알리면 그 사람의 것을 지운다([탈퇴](../docs/architecture/withdrawal.md)). `app/withdrawal/`.

    POST /api/v1/asset/service/users/{public_id}/withdrawal
    본문: {"withdrawn_at": "2026-10-28T03:00:00Z"}
    서명: 인증 서버의 비밀(AUTH_SERVER_SECRET). 사용자의 토큰은 없다

- **지우는 것.** 페르소나 모두, 내 단축어, 그 사람이 둔 관심(#989, 작품마다의 관심 수도 뺀다), 비공개 캐릭터(판까지), 비공개 [세계관](#세계관)(판까지), [로어북](#로어북) 모두(판까지). 한 트랜잭션이다. 남긴 공개 캐릭터의 판에 복사된 로어북은 남는다.
  그다음 그 사람의 [그림](#그림) 가운데 남은 판(남긴 공개 캐릭터와 공개 세계관의 판)에 쓰이지 않은 것을 저장소에서 지우고, 그 행을 지운다.
  남긴 공개 캐릭터의 초안이 가리키던 그림이 지워지면 초안의 `image_id` 가 비워진다.
  저장소에서 지우다 실패하면 503 이다. 행이 남아 있어 인증 서버가 다시 보낸 알림이 마저 지운다.
- **남기는 것.** 공개 캐릭터와 공개 세계관, 그 판. 남이 쓰는 것이다. 1~2단계에는 운영자만 공개로 둔다. 가져간 세션은 사본으로 돈다.
- **멱등.** 같은 알림이 다시 와도, 이 서버에 그 사람의 것이 없어도 200 `{"status":"processed"}` 다. 그 밖의 답이면 인증 서버가 다시 보낸다.
- **서명.** 인증 서버의 비밀은 부르는 서버의 표(`CHAT_SERVER_SECRET` 등)와 따로다. 그 비밀로는 페르소나와 판을 가져가지 못하고,
  chat 의 비밀로는 탈퇴를 알리지 못한다. 서명이 맞지 않으면 401, 본문의 모양이 틀리면 422 이고 아무것도 지우지 않는다. 본문의 모르는 칸은 버린다.
- 따로 로그를 남기지 않는다. 요청의 줄(`http.request`)에 경로의 틀과 결과가 남는다. 공개 ID 는 남기지 않는다.
- 보내는 쪽은 인증 서버의 워커(`auth-welcome-credits`)다. 인증 서버의 `ASSET_SECRET` 이 비어 있으면 보내지 않고 쌓아 둔다. 비밀을 적으면 그 전에 쌓인 것부터 온다.
### 토큰 검증

공용 코드 `shared/server-core` 의 것(`server_core/auth/`)을 쓴다(#588). 알림 서버와 같다. 규칙의 설명은
[게임 서버의 토큰 검증](../trpg-server/README.md#토큰-검증)에 있다. 토큰의 주인(`CurrentUser`)에는 성인 등급(`adult_content`)과
운영자(`is_operator`)도 실린다. 캐릭터의 만들기와 공개, 등급(`app/ratings.py`)이 그것을 본다. 로그인 없이도 읽는 주소(공개 목록)는 `OptionalUser` 를 쓴다.

- 공개키: 처음 필요할 때 가져와 5분 기억한다. 모르는 `kid` 면 다시 가져오되 60초에 한 번만. 30분 넘게 못 가져오면 버리고 503.
- 끊긴 세션: 서버가 뜨자마자, 그 뒤 30초마다 인증 서버의 목록을 받는다. `ver` 가 그 사람의 `min_ver` 보다 낮은 토큰은 401.
- 토큰의 대상(`aud`)에 `ai-trpg-asset` 이 있어야 한다. 인증 서버의 `JWT_AUDIENCE` 기본값에 이 이름을 더하는 것은 인증 세션이 한다.
  그 전에 발급된 토큰에는 이 이름이 없어서 401 이다(access 토큰은 15분 뒤 저절로 맞는다).
  인증 서버의 `.env` 에 `JWT_AUDIENCE` 를 적어 둔 PC 는 그 줄에도 이 이름을 더한다.

## 로그

[관측 규격](../docs/observability.md)을 따른다. 공용 코드 `shared/server-core` 의 `server_core/observability/` 를 쓴다(#588).
이 서버의 이름(`asset-server`)은 설정(`app/core/config.py` 의 `service_name`)이 넘긴다. 공용 코드가 남긴 줄의 `logger` 는 `server_core.*` 다.

- 로그는 한 줄에 하나의 JSON 이다(`service`: `asset-server`). 표준 오류로 나간다.
- 요청마다 `X-Request-ID` 를 걸고 응답에 돌려준다. 요청이 끝나면 한 줄(`http.request`)을 남긴다. 주소는 경로의 틀로 적고 실제 값과 쿼리는 적지 않는다.
- 인증 서버를 부를 때 `traceparent` 로 추적을 이어 준다. span 을 내보내면 그 호출의 span 이 부모가 된다.
- 처리하지 못한 예외는 내부를 드러내지 않는 500 이다. 원인은 로그에 남는다. DB 주소, 토큰 같은 것은 로그에서도 가린다.

| `operation` | 언제 |
| --- | --- |
| `http.request` | 요청이 끝났다 |
| `auth.revocations_fetch` | 끊긴 세션의 목록을 받지 못했다(`warning`, `auth.revocations_unavailable`) |

## 추적

요청, 인증 서버를 부르는 것, 쿼리를 span 으로 남겨 `OTEL_EXPORTER_OTLP_ENDPOINT` 로 민다. 수집기가 Tempo 에 넘긴다.
규칙과 까닭은 [관측 규격](../docs/observability.md)의 "3. 추적"에 있다. 주소가 비어 있으면 span 이 생기지 않고 로그는 지금과 같다.

| span | 이름 | 코드 |
| --- | --- | --- |
| 요청 | `GET /api/v1/asset/me`(메서드와 경로의 틀). 상태 확인은 걸지 않는다 | `server_core/observability/request_spans.py` |
| 인증 서버를 부르는 것 | `HTTP GET` | `server_core/observability/http_spans.py` |
| 쿼리 | `db SELECT personas`(종류와 테이블). 손으로 쓴 것은 `db SELECT` | `server_core/observability/db_spans.py` |
| 뒤의 작업 | 작업의 이름. 한 바퀴가 새 추적 하나다 | `server_core/observability/spans.py` 의 `job_span` |

- 로그의 `trace_id` 가 span 의 trace id 와 같다. 요청의 span 에는 `request_id`, 작업의 span 에는 `job_id` 를 싣는다
- 싣지 않는 것: 주소의 경로와 뒤의 값, 머리말, 본문, SQL 의 문장과 값, 예외의 글. 쿼리가 실패하면 SQLSTATE 만 적는다
- 요청이나 작업 밖의 쿼리와 호출(끊긴 세션의 목록을 30초마다 받는 것)은 span 을 걸지 않는다
- 뒤의 작업을 감싸는 틀(`job_span`, `job_scope`, `measured_job`)은 아직 쓰는 곳이 없다. 그림의 정리 작업 같은 것이 생기면 쓴다. 테스트는 `tests/jobs.py` 의 바퀴로 본다
- span 은 따로 도는 스레드가 묶어서 보낸다. 서버가 꺼질 때 남은 것을 보낸다(5초 안). 수집기가 죽어 있어도 요청은 영향을 받지 않는다

## 메트릭

요청, DB, 뒤의 작업을 세어 `OTEL_EXPORTER_OTLP_ENDPOINT` 로 15초마다 민다. 수집기가 Prometheus 에 넘긴다.
이름과 label 은 [관측 규격](../docs/observability.md)의 "메트릭"에 있다. 주소가 비어 있으면 세기만 하고 보내지 않는다.

| 메트릭 | label | 세는 곳 |
| --- | --- | --- |
| `http_server_requests_total`, `http_server_request_duration_seconds`, `http_server_active_requests` | `method`, `route`(경로의 틀), `status_code` | `server_core/observability/request_metrics.py`. 미들웨어의 맨 바깥이다 |
| `db_up` | 없음 | `server_core/readiness.py`. 준비 상태 확인이 본 DB |
| `db_pool_connections`, `db_pool_connections_max`, `db_pool_wait_seconds` | `state`(`idle`, `in_use`) | `server_core/observability/pool_metrics.py`. 풀은 5 + 넘칠 때 10 이다 |
| `background_jobs_started_total`, `background_jobs_finished_total`, `background_jobs_running`, `background_job_duration_seconds` | `operation`, `result` | `server_core/observability/metrics.py` 의 `measured_job`. 아직 쓰는 작업이 없다 |

- 계측기는 공용 코드(`server_core/observability/metrics.py`)에 한 묶음으로 있다. 이 서버만의 계측기가 생기면 `InstrumentSet` 으로 더한다(알림 서버의 `app/notifications/metrics.py`).
  테스트는 `server_core/testing/metrics.py` 로 메모리에 모아 이름, 단위, label 을 본다(`metrics` fixture)
- 보내는 길은 공용 코드의 테스트가 가짜 수집기로 본다. 이 서버가 꺼질 때 이 서버의 이름으로 보내는지는 `tests/test_tracing_setup.py` 가 본다
- 대시보드와 경보, Prometheus 에 들어오는지 보는 CI(`stack`)는 인프라 세션의 PR 과 함께 붙는다

## DB

DB 인스턴스는 다른 서버와 같고, 계정과 스키마는 따로다. asset 서버는 `asset` 계정으로 `asset`
스키마(테스트는 `asset_test`)만 쓴다. 다른 서버의 스키마에 닿지 못하는 것을 테스트(`tests/test_schema_isolation.py`)가 확인한다.

테이블은 `personas`(#565), `characters`, `character_versions`(#567), `worlds`, `world_versions`, `world_image_uses`(#591) 등이다. 모델을 새로 만들면 `migrations/env.py` 와 `tests/cleaning.py` 에서 그 모듈을 불러온다.

### 마이그레이션

```powershell
cd asset-server
uv run alembic upgrade heads                          # 개발용 스키마에 적용
$env:DB_SCHEMA = 'asset_test'; uv run alembic upgrade heads; Remove-Item Env:DB_SCHEMA   # 테스트용 스키마에 적용
uv run alembic check                                  # 모델을 바꾸고 마이그레이션을 안 만들었는지 검사
uv run alembic revision --autogenerate -m "설명"       # 모델과 DB 를 비교해 새 마이그레이션 만들기
```

DB 주소와 스키마는 앱과 같은 설정(`.env`)에서 읽는다. `alembic.ini` 에는 적지 않는다.
어디까지 적용했는지 적는 표(`alembic_version`)도 스키마마다 따로 있다.

첫 배포 전에 쌓인 마이그레이션 28개를 기준선 하나(`baseline`, `515a58e78e7f`)로 합쳤다(#1273). 옛 사슬로 만든 스키마와 같은지는 `tools/compare_schemas.py` 로 견주었다(칸의 차례만 다르다).
사슬은 뿌리 하나에서 시작해야 한다(`tests/test_migration_graph.py`). 새 마이그레이션은 지금의 끝을 부모로 적는다. 끝은 여럿이어도 된다.
기준선 전에 만든 DB 는 옛 리비전을 가리켜 멈춘다. 옛 main 에서 끝까지 올려 둔 DB 라면 데이터를 두고 표시만 바꾼다(`uv run alembic stamp --purge 515a58e78e7f`, 테스트용 스키마도 같다). 그 뒤 `uv run alembic check` 가 바뀐 것이 없다고 하면 된다.

## 테스트

테스트는 실제 PostgreSQL 의 `asset_test` 스키마에서 돈다. `.env`의 `DATABASE_URL`을 그대로 쓴다.
테스트용 스키마에 마이그레이션을 먼저 적용한다(위의 "마이그레이션"). 테스트는 시작할 때마다 테이블을 비운다.

```powershell
cd asset-server
uv run pytest
uv run ruff check .
uv run ruff format --check .
uv run pyright
```

타입은 pyright 의 standard 로 `app` 과 `tests` 를 본다(`pyproject.toml` 의 `[tool.pyright]`). 테스트에서만 None 의 검사 셋을 끈다.

CI 는 `.github/workflows/asset-server.yml` 이다. 린트, 모양, 타입, 의존성 취약점, 마이그레이션(적용, 누락, 되돌리기), 테스트와 커버리지(95% 이상)를 본다.
관문(`ci.yml`)이 이 워크플로를 부르게 하는 것은 인프라 세션의 PR 이다. 그 전에는 main 에 들어간 뒤의 push 에서만 돈다.
