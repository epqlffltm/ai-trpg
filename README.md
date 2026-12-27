# ai-trpg

[![auth-server](https://github.com/epqlffltm/ai-trpg/actions/workflows/auth-server.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/auth-server.yml)
[![trpg-server](https://github.com/epqlffltm/ai-trpg/actions/workflows/trpg-server.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/trpg-server.yml)
[![board-server](https://github.com/epqlffltm/ai-trpg/actions/workflows/board-server.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/board-server.yml)
[![billing-server](https://github.com/epqlffltm/ai-trpg/actions/workflows/billing-server.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/billing-server.yml)
[![notification-server](https://github.com/epqlffltm/ai-trpg/actions/workflows/notification-server.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/notification-server.yml)
[![asset-server](https://github.com/epqlffltm/ai-trpg/actions/workflows/asset-server.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/asset-server.yml)
[![chat-server](https://github.com/epqlffltm/ai-trpg/actions/workflows/chat-server.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/chat-server.yml)
[![story-server](https://github.com/epqlffltm/ai-trpg/actions/workflows/story-server.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/story-server.yml)
[![web](https://github.com/epqlffltm/ai-trpg/actions/workflows/web.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/web.yml)
[![app](https://github.com/epqlffltm/ai-trpg/actions/workflows/app.yml/badge.svg)](https://github.com/epqlffltm/ai-trpg/actions/workflows/app.yml)

AI GM이 진행하는 TRPG 플랫폼. 판정은 게임 엔진이 하고 LLM은 서술만 담당한다.

## 한눈에 보기

1인 프로젝트다. 백엔드, 게임 서버, 언어 모델 서빙을 함께 익히려고 만들었다. 실제 서비스가 아니고 결제는 연습용이다.

- **무엇을 하나**: 여럿이 한 테이블에 앉아 행동을 선언하면 엔진이 판정하고 언어 모델이 장면을 쓰는 TRPG(`trpg`), 캐릭터와의 1:1 대화(`chat`), 세계관을 따라가는 스토리(`story`). 셋이 로그인, 크레딧, 자산, 알림을 함께 쓴다.
- **크기**: 서버 여덟(Django 하나, FastAPI 여섯, Go 하나), 화면(React), 앱 껍데기(Capacitor). 테스트는 파이썬 13,100여 개, Go 1,100여 개, 화면 1,400여 개다(2026-12).
- **어디까지 왔나**: staging 구성으로 띄운 VM 에서 한 판이 끝까지 도는 것을 봤다. 외부에 연 적은 없다.

```mermaid
flowchart LR
  user(["브라우저 · 앱"]) --> proxy["프록시 (nginx)"]
  subgraph servers["서버 여덟"]
    auth["auth · Django"]
    trpg["trpg · FastAPI"]
    chat["chat · FastAPI"]
    story["story · FastAPI"]
    asset["asset · FastAPI"]
    board["board · FastAPI"]
    noti["notification · FastAPI"]
    billing["billing · Go"]
  end
  proxy --> servers
  trpg & chat & story -->|"서술 값 홀드 · 확정"| billing
  trpg & chat & story -->|"자산 사본"| asset
  trpg & chat & story --> llm[("언어 모델<br/>Ollama · 외부 API")]
  servers --> db[("PostgreSQL + pgvector<br/>Redis")]
```

### 핵심 결정

| 결정 | 왜 | 어디 |
| --- | --- | --- |
| 판정은 엔진, 서술은 모델 | 모델이 틀려도 게임 상태가 망가지지 않아야 한다. 주사위, 판정, 피해는 순수 함수고, 라운드를 닫을 때 엔진이 결과를 정한 뒤에 모델을 부른다. 모델의 글은 상태를 바꾸지 못한다 | `trpg-server/app/engine/`, `trpg-server/app/rounds/closing.py` |
| 모델을 부르는 동안 DB 연결을 쥐지 않는다 | 서술은 수십 초가 걸린다. 그동안 연결과 잠금을 잡고 있으면 다른 요청이 막힌다 | `trpg-server/app/rounds/closing.py` |
| 서술 값은 먼저 잡고 나중에 확정한다 | 서술이 실패하면 돈을 받지 않아야 한다. 홀드로 잡고, 성공하면 확정하고, 실패하면 돌려준다. 서버끼리의 요청은 서명으로 확인한다. 주문은 중복 방지 키로 두 번 만들어지지 않게 한다 | `billing-server/`, `trpg-server/app/billing/`, `shared/server-core/src/server_core/service_auth/` |
| 실패를 정해 둔 대로 다룬다 | 호출마다 60초, 모델마다 두 번, 라운드마다 세 번까지다. 넘으면 서술을 그만두고 값을 돌려준다. 호출은 성공과 실패를 가리지 않고 모두 기록한다(까닭, 걸린 시간, 토큰) | `trpg-server/app/rounds/retrying_narrator.py`, `trpg-server/app/ai_log/` |
| 모델 창구를 갈아 끼운다 | 로컬 모델(Ollama)과 외부 API 를 같은 모양으로 부른다. 가격표, 경로, 재시도 예산도 여기에 둔다 | `shared/ai-core/` |
| DB 는 하나, 계정과 스키마는 서버마다 | 한 서버가 다른 서버의 표를 읽지 못한다. 데이터는 API 로만 주고받는다. 이 경계를 테스트가 지킨다 | `docker/postgres/init/`, `trpg-server/tests/test_schema_isolation.py` |
| 규칙은 회귀 테스트로 굳힌다 | 한 번 고친 문제가 돌아오지 않게 기계가 계속 본다. 예: 외래 키마다 그 칸으로 시작하는 색인이 있는가 | `trpg-server/tests/test_foreign_key_indexes.py` |
| PR 은 관문 하나를 지난다 | 바뀐 서버의 CI 만 돌리고, 모든 서버의 이미지를 함께 띄워 마이그레이션과 서버 사이의 연결까지 본다. 서버마다 커버리지 하한(83~95%)이 있다 | `.github/workflows/ci.yml` |

### 재는 것과 남은 문제

- **서술이 엔진의 상태를 지키는지 잰다.** 실제 모델에 장면 스물일곱 개를 여러 번 맡기고, 죽은 인물이 말하거나 없는 물건을 쥐는 서술을 센다(`trpg-server/evals/state/`, `trpg-server/scripts/eval_state.py`).
- **아직 닫지 못한 문제가 있다.** 행동을 고르지 않고 글로만 "산다"고 선언하면 엔진은 아무것도 바꾸지 않는데 서술은 산 것처럼 쓴다. `gemma4:26b` 로 재면 그런 장면 열 번 가운데 열 번이다(2026-12-25). 소지품과 돈은 바뀌지 않는다. 화면의 이야기와 소지품이 어긋나는 것이 문제다.
- **연습용인 것.** 결제는 가짜 결제 대행사와 토스페이먼츠 테스트 모드까지다. 본인 확인도 실제 업체와 잇지 않았다.
- **종단간 테스트는 일부 흐름만 본다**(`web/e2e/`).

## 현재 상태

백엔드 8개와 React 웹 화면을 개발하고 있다. 아래 표는 현재 구현된 기능의 범위를 적으며, 외부 공개 또는 종단간 검증 완료를 뜻하지 않는다.

| 구성 요소 | 폴더 | 상태 |
| --- | --- | --- |
| 공용 인프라 (PostgreSQL + pgvector, Redis) | 루트 | 완료 |
| 로그와 메트릭 모으기 (Grafana Alloy, Loki, Prometheus, Tempo, Grafana) | 루트 | 컨테이너의 로그를 모아 보는 것, 메트릭의 저장소(OTLP 로 받는 길), 결제 서버의 메트릭(HTTP, DB 풀, 작업, 주문, 결제 대행사, 알림, 원장, 중복 방지 키), 알림 서버의 메트릭(HTTP, DB 풀, 작업, 넣은 알림), TRPG 서버의 메트릭(HTTP, DB 풀, 작업, 실시간 스트림, AI 호출, 라운드와 서술, 서술 값), 인증 서버의 메트릭(HTTP, DB, 작업, 메일, 시도 횟수 제한), 게시판 서버의 메트릭(HTTP, DB 풀, 작업, 쓰기와 신고, 검색), asset 과 chat 서버의 메트릭(HTTP, DB 풀), PostgreSQL 과 Redis 의 메트릭, 대시보드, 경보, 추적의 저장소(Tempo), 여덟 서버의 span(요청, 서버 사이의 호출, 쿼리, 작업)까지 완료(compose 의 프로필 `observability`, [아래](#로그와-메트릭-모으기)) |
| 인증 서버 (Django) | [`auth-server/`](auth-server/README.md) | 회원가입(이메일 인증), 로그인(이메일 인증), 비밀번호 변경과 재설정, 메일 발송, 토큰 갱신, 로그아웃, JWKS, 시도 횟수 제한, 보안 이벤트 기록, 가입한 사용자의 환영 크레딧을 결제 서버에 맡기기, access 토큰에 닉네임 싣기까지 완료 |
| 게임 서버 (FastAPI) | [`trpg-server/`](trpg-server/README.md) | 뼈대(서버 실행, DB, 인증 서버 토큰 검증, CI)와 자산 네 종류(세계관, 룰북, 시나리오, 로어북)의 만들기, 목록, 읽기, 고치기, 지우기와 시나리오 게시(판으로 굳히기, 스타팅 여러 개, 추천 인원과 프리젠), 공개와 소개 페이지, 공개 목록, 테이블 만들기와 참가(초대 코드, 로비와 비밀번호, 캐릭터, 방장), 라운드(선언 모으기, 가짜 서술자), 이벤트 기록, 채팅, 실시간 스트림(SSE, "입력 중" 표시), 룰북의 규칙 데이터(내장 템플릿 `srd5`), 시나리오의 캐릭터 시트와 캐릭터 방식, 테이블의 캐릭터 시트, 주사위와 판정(순수 함수), 선언에 붙이는 행동, 라운드를 닫을 때의 판정, 피해와 회복과 쓰러짐, 능력치를 직접 적는 캐릭터 방식, 점수제로 능력치를 사는 캐릭터 방식, 주사위로 능력치를 정하는 캐릭터 방식과 다시 굴리기, 죽음의 굴림과 캐릭터의 죽음, 죽은 뒤에 새 캐릭터 들이기, 캐릭터 보관함, 라운드의 서술 값 받기(결제 서버의 홀드), 시나리오의 추천 서술 모델과 테이블마다 고르는 서술 모델까지 완료 |
| 게시판 서버 (FastAPI) | [`board-server/`](board-server/README.md) | 뼈대(서버 실행, 설정, DB 연결과 마이그레이션, CI), 인증 서버 토큰 검증, 게시판 넷과 글(쓰기, 목록, 읽기, 고치기, 지우기, 운영자), 댓글과 답글, 글마다의 댓글 수, 글 고정(기한이 지나면 저절로 내려감), 글 검색, 쓰기 횟수 제한, 글과 댓글의 신고(운영자가 묶어 읽고 처리), 글쓴이의 닉네임 표시까지 완료 |
| 결제 서버 (Go) | [`billing-server/`](billing-server/README.md) | 뼈대, 인증 서버 토큰 검증, 지갑과 원장(산 크레딧과 기한이 있는 무료 크레딧), 주문과 충전(가짜 결제 대행사, 중복 방지 키, 알림), 토스페이먼츠 테스트 모드(결제위젯, 승인, 조회, 취소, 알림), 7일 안의 청약철회(주문마다 산 크레딧의 묶음), 환영 크레딧(인증 서버가 맡긴다), 홀드·확정·반환과 서버 간 서명, 홀드와 주문의 만료·연장과 정리 작업, 하루 한 번의 대사, DB 의 가격표(모델별 서술 값)까지 완료. 게임 서버가 라운드의 서술 값을 홀드로 받는다. 실제 결제가 아니라 연습용이다 |
| 알림 서버 (FastAPI) | [`notification-server/`](notification-server/README.md) | 뼈대(서버 실행, 설정, DB 연결과 마이그레이션, 상태 확인, CI), 알림 넣기(서버끼리의 서명), 알림함(목록, 읽지 않은 수, 읽음), 인증 서버 토큰 검증과 끊긴 세션, 공통 관측 규격, 보관 기간(30일) 정리, 컨테이너(compose 의 프로필 `app`)까지 완료. 게임 서버가 서술 모델의 은퇴를 방장에게, 운영자의 제재를 당사자에게 넣고, 결제 서버의 정리 작업이 결제·청약철회·환영 크레딧·곧 사라질 무료 크레딧을, 게시판 서버가 댓글과 답글을 넣는다 |
| asset 서버 (FastAPI) | [`asset-server/`](asset-server/README.md) | 페르소나, 캐릭터·로어북·story 세계관의 초안·게시·판·공개 목록, 이미지 업로드·열람, 서비스 간 사본 제공과 탈퇴 처리 구현. 운영 환경 검증은 별도. |
| chat 서버 (FastAPI) | [`chat-server/`](chat-server/README.md) | 캐릭터 1:1 대화, 모델 선택, 스트리밍·멈추기·다시 생성·이어서 출력, 대화 분기·편집, 요약과 기억 메모, 로어 검색, 갤러리·신고·과금 구현. |
| story 서버 (FastAPI) | [`story-server/`](story-server/README.md) | 세계관 기반 세션, 여러 인물의 대사, 시각·이동·이벤트·선택지·호감도·고백·엔딩, 스트리밍·다시 생성, 기억 요약·메모 제안, 기록·과금 구현. |
| 화면 (Vite, React, TypeScript) | [`web/`](web/README.md) | 로그인·가입·계정·지갑·주문·알림·게시판, TRPG 탐색·테이블·플레이·제작 도구, chat 탐색·대화·캐릭터 제작, story 세계관·장면·제작 도구·기억 화면이 구현돼 있다. 종단간 검증은 별도. |

## 문서

서버마다 설명서를 따로 둔다. 이 문서는 전체 안내와 공용 인프라만 다룬다.

| 문서 | 내용 |
| --- | --- |
| [auth-server/README.md](auth-server/README.md) | 인증 서버의 실행, API, 설계 메모, 운영 메모, 자주 겪는 문제 |
| [trpg-server/README.md](trpg-server/README.md) | 게임 서버의 실행, DB와 마이그레이션, API, 토큰 검증, 자산, 게시와 공개, 테이블, 라운드, 이벤트 기록, 채팅, 실시간 스트림, 설계 메모 |
| [board-server/README.md](board-server/README.md) | 게시판 서버의 실행, DB와 마이그레이션, API(글, 댓글, 고정, 검색, 쓰기 횟수 제한, 신고, 글쓴이의 닉네임), 구조, 로그와 요청 식별자, 설계 메모 |
| [notification-server/README.md](notification-server/README.md) | 알림 서버의 실행, 설정, 상태 확인, 알림함과 알림 넣기 API, 토큰 검증, 보관 기간, 로그, DB 와 마이그레이션, 테스트 |
| [billing-server/README.md](billing-server/README.md) | 결제 서버의 실행, 설정, API, 주문과 결제, 홀드, 크레딧, 정리 작업과 대사, 마이그레이션, 토큰 검증, 테스트, CI, 구조, 설계 메모 |
| [asset-server/README.md](asset-server/README.md) | asset 서버의 실행, 설정, 상태 확인, API(계정 페르소나, 캐릭터와 게시, 공개 목록, 다른 서버에 내주기, 탈퇴), 소개 글의 HTML, 토큰 검증, 로그와 추적과 메트릭, 마이그레이션, 테스트 |
| [chat-server/README.md](chat-server/README.md) | chat 서버의 실행, 설정, 상태 확인, API(대화), 스트리밍의 약속, 토큰 검증, 로그와 추적과 메트릭, 마이그레이션, 테스트 |
| [story-server/README.md](story-server/README.md) | story 서버의 실행, 설정, 상태 확인, 토큰 검증, 로그와 추적과 메트릭, 마이그레이션, 테스트 |
| [web/README.md](web/README.md) | 화면의 실행(개발 서버, 프록시의 이미지), 구조, 서버를 부르는 법과 토큰 갱신, API 의 타입 만들기, 동의 문서, 시험 |
| [CONTRIBUTING.md](CONTRIBUTING.md) | 기여 지침. 서버의 경계, 기본 검사, 브랜치와 PR 의 모양 |
| [SECURITY.md](SECURITY.md) | 보안 정책. 취약점을 비공개로 알리는 길 |
| [docs/observability.md](docs/observability.md) | 서버들이 함께 지키는 관측 규격. 로그의 모양, 요청·추적·작업 식별자, 민감정보, health 와 readiness, 메트릭의 이름, 관리 서버의 경계 |
| [docs/operations/local-screens.md](docs/operations/local-screens.md) | 화면을 실제 서버로 보기. 견본 채우기(`tools/dev_seed.py`), 로그인 코드, 화면마다 볼 것 |
| [docs/README.md](docs/README.md) | 문서 안내. 서비스 구조 명세, 공용 코드 규칙, 플랫폼과 제품 방향, 화면 명세, AI 챗 서비스 조사 |

## 요구 사항

- Docker
- Python 3.13
- [uv](https://docs.astral.sh/uv/)
- Node.js 24 (화면)
- Go 1.27 (결제 서버)

## 실행

인프라를 먼저 띄우고, 그다음 각 서버의 설명서를 따른다.

### 1. 인프라 환경 변수

아홉 개의 `.env`(루트와 서버 여덟)를 `.env.example` 에서 만들고, 비밀번호와 비밀을 난수로 채운다. 저장소 루트에서 실행한다.
이 파일들은 커밋하지 않는다.

```
uv run --no-project python tools/fill_env.py
```

- 비었거나 자리표시자(`바꿔야합니다`, `여기에비밀번호`)인 비밀만 채운다. 이미 적힌 값은 바꾸지 않는다. 몇 번 돌려도 된다
- 두 파일이 함께 아는 값은 같은 값으로 맞춘다. 루트의 DB 비밀번호와 그 서버의 `DATABASE_URL`, 서버끼리의 비밀(결제 서버의 `AUTH_SERVER_SECRET` 과 인증 서버의 `BILLING_SECRET` 등)이다.
  한쪽에만 값이 있으면 그 값을 다른 쪽에 옮겨 적는다. 양쪽이 서로 다르면 고치지 않고 알린다
- 서버끼리의 비밀(짝이 있는 비밀)은 주석으로 막혀 있으면 값을 채우고 주석을 푼다. compose 로 띄우면 서버가 그 비밀을 꼭 읽는다.
  비밀만 켜서는 기능이 켜지지 않는다(결제와 알림은 주소 `BILLING_URL`, `NOTIFICATION_URL` 이 켠다)
- 한 파일만 아는 비밀(`SIGNAL_SECRET`, `AI_LOG_HMAC_KEY`)은 주석인 채로 값만 채운다. 기능은 `#` 를 지울 때 켜진다
- 예전에 만든 `.env` 에 없는 줄(`.env.example` 에 나중에 생긴 것, 예: `ALERT_*`)은 그 위의 설명과 함께 끝에 더한다.
  동작이 바뀌지 않게 주석으로 막아 더한다. 쓸 줄만 `#` 를 지우고 값을 적는다
- 값은 화면에 찍지 않는다. 무엇을 채웠는지 이름만 찍는다. 미리 보려면 `--dry-run` 을 붙인다
- 결제 대행사, 메일 서버, AI 의 키처럼 밖에서 받는 키는 채우지 않는다. 그 이름을 따로 알린다
- Grafana 의 관리자 비밀번호도 난수다. 루트 `.env` 의 `GRAFANA_ADMIN_PASSWORD` 를 읽어 들어간다
- DB 의 볼륨이 이미 있으면 DB 의 계정은 옛 비밀번호 그대로다. 적힌 값을 바꾸지 않으니 평소에는 문제가 없다.
  `.env` 를 잃어버렸을 때만 계정의 비밀번호를 다시 맞춘다(새 비밀번호로 `ALTER ROLE`)

개발 PC 에서는 `AUTH_DB_ALLOW_TEST_DB=true` 를 그대로 둔다. 인증 서버의 테스트가 테스트용 DB 를 만든다. 운영에서는 이 줄을 지운다.
손으로 만들려면 `cp .env.example .env` 로 복사해 값을 채운다. 각 줄의 뜻은 `.env.example` 의 주석에 있다.

### 2. 인프라

```
docker compose up -d
docker compose ps
```

`db`, `redis`, `db-backup`, `object-store`가 모두 `healthy`이면 정상이다. `db-backup`은 첫 백업을 뜬 뒤에 `healthy`가 된다([백업과 복원](#백업과-복원)).

첫 기동 때 `docker/postgres/init/`의 스크립트가 서버별 DB 계정과 스키마를 만든다.
이 스크립트는 데이터 볼륨이 비어 있을 때만 실행된다.

`object-store`는 그림 파일을 두는 S3 의 로컬 흉내(SeaweedFS)다. `127.0.0.1:8333`에 열고 서명한 요청만 받는다.
버킷 `ai-trpg-images`를 뜰 때 만든다. 쓰는 서버는 asset-server 다(그림을 올리고 내주는 일은 #566, [그림 저장소](docs/architecture/deployment.md#그림-저장소)).
그림은 프록시가 저장소에서 받아 캐시하고 내준다. 볼 수 있는지는 asset-server 가 요청마다 본다([asset-server 의 그림](docs/architecture/asset-server.md#그림)).

### 3. 서버

- 인증 서버: [auth-server/README.md](auth-server/README.md#실행)
- 게임 서버: [trpg-server/README.md](trpg-server/README.md#실행)
- 게시판 서버: [board-server/README.md](board-server/README.md#실행)
- 결제 서버: [billing-server/README.md](billing-server/README.md#실행)
- 알림 서버: [notification-server/README.md](notification-server/README.md#실행)
- asset 서버: [asset-server/README.md](asset-server/README.md#실행)
- chat 서버: [chat-server/README.md](chat-server/README.md#실행)
- story 서버: [story-server/README.md](story-server/README.md#실행)
- 화면: [web/README.md](web/README.md#실행). 컨테이너로 띄우면(아래 4) 프록시가 `http://localhost:8080` 에서 내준다

### 4. 모든 서버를 컨테이너로 (선택)

개발은 3번처럼 PC 에서 직접 띄운다. 모든 서버를 한꺼번에 컨테이너로 띄워 보려면 프로필 `app` 을 붙인다.
인증 서버와 같은 포트(8000)를 쓰므로 PC 에서 직접 띄운 인증 서버를 먼저 끈다.

```
docker compose --profile app up -d --build
docker compose --profile app ps -a
```

`*-migrate` 여섯이 `Exited (0)`, `*-server` 여섯과 `proxy` 와 워커 다섯(`auth-mail`, `auth-welcome-credits`, `billing-sweeper`, `billing-autocharge`, `db-backup`)이 `healthy`,
cron 둘(`auth-cron`, `billing-cron`)이 `Up` 이면 된다.
서버의 `healthy` 는 그 서버가 DB 에 닿는다는 뜻이다(healthcheck 가 `/health/ready` 를 부른다). DB 가 죽으면 `unhealthy` 로 보이고, DB 가 돌아오면 저절로 `healthy` 가 된다.
워커의 `healthy` 는 그 워커가 DB 에 닿으며 돈다는 뜻이다(2분 안에 한 바퀴를 끝냈다. `docs/observability.md` 의 "워커의 상태").
끌 때는 `docker compose --profile app down` 이다. 켜 둔 채 Docker Desktop 을 껐다 켜면 다시 뜬다(`restart: unless-stopped`).

- 바깥에서는 프록시 하나로 들어온다. `http://127.0.0.1:8080/api/v1/<auth|game|board|billing|notification>/...` 이다. 서버들의 포트는 열지 않는다.
- 관리자 화면은 프록시가 막는다(404). 인증 서버만 `127.0.0.1:8000` 을 따로 열어 두었으니 `http://localhost:8000/admin/` 으로 연다.
  서버(VM)에 올린 뒤에는 SSH 터널로 붙는다. `ssh -L 8000:127.0.0.1:8000 <서버>` 를 띄워 두고 같은 주소를 연다.
  운영에서는 관리자 화면의 쿠키가 Secure 다. 브라우저는 `localhost` 에서만 HTTP 로도 그 쿠키를 주고받으므로 이 주소로 연다.
- 서버의 설정은 3번에서 만든 각 서버의 `.env` 를 그대로 쓴다. 그 안의 주소(`127.0.0.1`)만 compose 가
  컨테이너의 이름(`db`, `redis`, `auth-server` 등)으로 바꿔 넘긴다. DB 주소는 루트 `.env` 의 비밀번호로 만든다.
- 모든 서버를 함께 띄우므로 게임 서버와 인증 서버는 결제 서버에 붙는다. `trpg-server/.env` 와 `auth-server/.env` 에 `BILLING_SECRET` 이 있어야 한다.
  없으면 게임 서버가 뜨지 않고, 인증 서버의 환영 크레딧 워커가 오류로 끝나 다시 뜨기를 되풀이한다.
- 알림 서버는 `notification-server/.env` 가 있어야 뜬다. 알림을 넣는 서버의 서명 비밀(`*_SERVER_SECRET`)은 비어 있어도 뜨고, 그 서버의 알림만 401 로 받지 않는다.
- 게임 서버는 방장에게 보내는 알림을 알림 서버에 넣는다. `trpg-server/.env` 에 `NOTIFICATION_SECRET` 이 있어야 뜨고,
  그 값이 `notification-server/.env` 의 `GAME_SERVER_SECRET` 과 같아야 알림이 들어간다(다르면 401 로 발송함에 쌓인다).
  두 값을 맞추는 명령은 [게임 서버의 알림 보내기](trpg-server/README.md#알림-보내기)에 있다.
- 결제 서버의 정리 작업도 사용자의 알림을 알림 서버에 넣는다. `billing-server/.env` 의 `NOTIFICATION_SECRET` 이
  `notification-server/.env` 의 `BILLING_SERVER_SECRET` 과 같아야 한다. 없으면 정리 작업은 뜨되 알릴 일을 적기만 한다.
  두 값을 맞추는 명령은 [결제 서버의 정리 작업과 대사](billing-server/README.md#정리-작업과-대사)의 "사용자의 알림함"에 있다.
- 게시판 서버도 댓글의 알림을 알림 서버에 넣는다. `board-server/.env` 에 `NOTIFICATION_SECRET` 이 있어야 뜨고,
  그 값이 `notification-server/.env` 의 `BOARD_SERVER_SECRET` 과 같아야 한다. 명령은 [게시판 서버의 알림 보내기](board-server/README.md#알림-보내기)에 있다.
- 게임·chat·story 서버의 서버 곁 언어 모델은 컨테이너 밖, 이 PC 의 Ollama(`host.docker.internal:11434`)로 간다.
  다른 곳의 모델을 쓰면 루트 `.env` 의 `GAME_LLM_BASE_URL` 에 적는다. 세 서버의 `.env` 에 적은 `LLM_BASE_URL` 은 덮인다.
- 게임 서버는 결제 서버에서 라운드의 서술 값을 받는다. 크레딧 없이 한 판을 돌려 보려면 루트 `.env` 에 `GAME_BILLING_URL=`(빈 값)을 적는다.
  그러면 서술 값을 받지 않는다. 로컬에서만 쓴다([화면을 실제 서버로 보기](docs/operations/local-screens.md)).
- 인증 서버의 JWT 개인키는 `auth-server/keys/` 를 읽기 전용으로 붙인다. 이미지에는 넣지 않는다.
  토큰에 서명하는 `auth-server` 에만 붙인다. 인증의 워커와 마이그레이션은 키 없이 뜬다(`JWT_PRIVATE_KEY_PATH` 를 비운다).
  **리눅스에서는** 키 파일의 주인이 PC 의 사용자라 컨테이너의 사용자(번호 10001)가 읽지 못한다.
  `sudo chown 10001 auth-server/keys/jwt-private.pem` 으로 주인을 바꾼다(권한은 600 그대로). Docker Desktop(Windows, macOS)에서는 그대로 읽힌다.
- 서버의 `.env` 는 통째로 넘어가지만, 비밀은 그것을 쓰는 프로세스에만 간다(#274). 쓰지 않는 비밀은 compose 가 빈 값으로 덮는다.
  예를 들어 결제 서버의 정리 작업은 요청의 서명을 확인하는 비밀을, 게임 서버의 마이그레이션은 모델의 키를 받지 않는다.
  어느 프로세스가 무엇을 받는지는 `.github/scripts/secret_scope.py` 의 표에 있다. 새 비밀을 더하면 그 표에도 적는다. 표에 없으면 CI(`stack`)가 실패한다.
- 포트가 다른 프로그램과 겹치면 루트 `.env` 의 `PROXY_PORT`(8080), `AUTH_PORT`(8000)로 바꾼다.
- 화면을 실제 서버에 붙여 보려면 시험 계정과 공개된 견본 시나리오가 있어야 한다. `uv run --no-project python tools/dev_seed.py` 가 채운다([화면을 실제 서버로 보기](docs/operations/local-screens.md)).

## 백업과 복원

`db-backup` 이 DB 하나를 통째로 한 파일로 뜬다(#274). 인프라를 띄우면 함께 뜨고, 지금 한 번, 그 뒤로 하루에 한 번 뜬다.
파일은 PC 의 폴더(루트 `.env` 의 `BACKUP_DIR`, 기본은 저장소의 `backups/`)에 `trpg-<UTC 시각>.dump` 로 쌓이고 최근 14개(`BACKUP_KEEP`)만 남는다.

```
docker compose run --rm db-backup once     # 지금 한 번 뜬다
docker compose run --rm db-backup check    # 가장 최근 백업을 빈 DB 에 풀어 표마다 줄 수가 원본과 같은지 본다
```

- 모든 서버의 스키마가 같은 순간의 상태로 한 파일에 든다. 서버끼리 짝이 맞아야 하는 줄(게임의 홀드 기록과 결제의 홀드)이 있어서 서버마다 따로 뜨지 않는다
- 테스트용 스키마(`*_test`)와 DB 계정은 뜨지 않는다. 계정은 새 볼륨에서 초기화 스크립트가 만든다
- Redis 는 뜨지 않는다. 시도 횟수와 캐시뿐이라 사라져도 다시 쌓인다
- 복원이 되는지는 CI(`stack`)가 PR 마다 본다. 마이그레이션을 마친 DB 를 뜨고, 같은 DB 서버의 빈 DB 에 풀어 표마다 줄 수를 맞춰 본다
- **백업에는 이메일, 비밀번호 해시, 결제 원장이 들어 있다.** 파일은 주인만 읽게(600) 만든다. 리눅스에서는 주인이 root 라 `sudo` 로 읽는다.
  `docker compose down -v` 로 볼륨을 지워도 백업은 남지만, 같은 디스크라 디스크가 망가지면 함께 사라진다. 다른 장비(NAS 등)에 복사해 둔다.
  옮길 때는 암호화한다. 예: `age -r <공개키> -o trpg-<시각>.dump.age trpg-<시각>.dump`
- **staging(VM)에서는 `backup-offsite` 가 바깥에 한 벌 더 둔다.** 덤프를 age 로 잠가(열쇠 둘) S3 에 올리고, 일주일에 한 번 버킷의 것을 받아 실제로 풀어 본다(`docker/backup-offsite/`). 열쇠와 버킷의 권한, VM 을 잃었을 때 되살리는 법은 [배포 설계의 백업](docs/architecture/deployment.md#백업)에 있다
- `.env` 와 JWT 키(`auth-server/keys/`)는 백업에 넣지 않는다. 백업과 같은 곳에 두면 그 하나로 모든 것이 열린다. 따로, 다른 곳에 둔다

**복원.** 서버를 모두 끄고 DB 를 새로 만든 뒤 푼다. 지금의 데이터는 백업 시점의 것으로 바뀐다.

```
docker compose --profile app stop          # 컨테이너로 띄운 서버가 있으면. PC 에서 띄운 서버도 끈다
docker compose down -v                     # 볼륨이 망가졌을 때만. 지금의 데이터가 사라진다
docker compose up -d db                    # 새 볼륨이면 초기화 스크립트가 계정과 스키마를 만든다
docker compose run --rm --entrypoint pg_restore db-backup --clean --if-exists --exit-on-error --dbname=trpg /backups/trpg-<시각>.dump
```

`--clean --if-exists` 는 백업에 든 것을 지우고 다시 만든다. 초기화 스크립트가 만든 빈 스키마 위에 그대로 풀린다.
`--dbname` 은 루트 `.env` 의 `POSTGRES_DB` 다(기본 `trpg`). 다 풀면 서버를 띄운다. 마이그레이션은 이미 백업에 든 상태라 할 일이 없다.
풀기 전에는 `db` 만 띄운다. `docker compose up -d` 로 모두 띄우면 `db-backup` 이 곧바로 빈 DB 를 하나 떠서 쌓는다.

## 로그와 메트릭 모으기

compose 의 컨테이너 로그와 메트릭, 추적을 모아(Grafana Alloy) 저장하고(Loki, Prometheus, Tempo) 본다(Grafana)(#25). 규칙에 걸리면 경보를 보낸다(Alertmanager). 프로필 `observability` 로 켠다. 기본으로 꺼져 있다.
서버는 지금처럼 stderr 에 JSON 을 쓰고, 메트릭과 추적은 OTLP 로 Alloy 에 민다(메트릭과 추적 모두 여덟 서버). 이것들이 멈춰도 요청은 영향을 받지 않는다.
정한 것과 까닭은 [관측 규격의 수집기](docs/observability.md#수집기grafana-alloy를-붙일-자리)에 있다.

루트 `.env` 에 Grafana 의 관리자 비밀번호를 적고 띄운다. 비밀번호가 비어 있으면 Grafana 가 뜨지 않는다.
서버가 메트릭과 추적을 밀게 하려면 같은 `.env` 에 `OTEL_EXPORTER_OTLP_ENDPOINT=http://alloy:4318` 도 적는다. 이 프로필을 켜지 않을 때는 적지 않는다(없는 Alloy 로 보내며 경고를 남긴다).
DB 의 메트릭을 보려면 `MONITOR_DB_PASSWORD` 도 적는다(영문과 숫자만). 그 비밀번호로 통계만 읽는 계정(`monitor`)이 만들어지고 Alloy 가 그 계정으로 붙는다.

계정은 DB 의 볼륨이 비어 있는 첫 기동 때만 만들어진다. 이미 쓰던 볼륨이면 `.env` 에 적은 뒤 DB 를 새 설정으로 다시 만들고(`docker compose up -d db`, 데이터는 남고 DB 가 잠깐 내려간다), 저장소 루트에서 한 번 실행한다.
`trpg` 는 루트 `.env` 의 `POSTGRES_USER` 와 `POSTGRES_DB` 값이다. 다시 돌려도 된다(계정이 있으면 비밀번호만 맞춘다).

```
docker compose exec db psql -v ON_ERROR_STOP=1 -U trpg -d trpg -f /docker-entrypoint-initdb.d/07-monitor-role.sql
```

```
docker compose --profile app --profile observability up -d --build
docker compose --profile app --profile observability ps
```

`prometheus`, `alertmanager`, `tempo`, `grafana` 가 `healthy`, `alloy`, `loki`, `docker-socket-proxy` 가 `Up` 이면 된다. `http://127.0.0.1:3000` 에서 `admin` 과 그 비밀번호로 들어가
Explore 에서 데이터 소스 Loki(로그), Prometheus(메트릭), Tempo(추적)를 고른다. 로그의 `trace_id` 옆 "추적 보기"를 누르면 그 추적으로, 추적의 span 에서 "Logs for this span"을 누르면 그 로그로 건너간다(서버가 span 을 내보낸 뒤부터). 서버(VM)에서는 사설망(Tailscale)으로 연다. `http://<VM 의 Tailscale 이름>:3000`([staging VM 준비](docs/operations/staging-vm.md)의 4번).
대시보드는 Dashboards 의 폴더 `ai-trpg` 에 있다. 지금은 결제 서버(`/d/billing-server`), 알림 서버(`/d/notification-server`), TRPG 서버(`/d/trpg-server`), 인증 서버(`/d/auth-server`), 게시판 서버(`/d/board-server`), PostgreSQL(`/d/postgres`), Redis(`/d/redis`), 디스크(`/d/disks`)다. 저장소의 `docker/grafana/dashboards/` 가 원본이라 화면에서 고치지 못한다.
고치는 법은 [관측 규격의 대시보드](docs/observability.md#대시보드)에 있다.
끌 때도 두 프로필을 붙인다. `docker compose --profile app --profile observability down`

```
{service="trpg-server", level="error"}                 # 게임 서버의 오류
{container="billing-sweeper"}                           # 결제 서버의 정리 작업(컨테이너 이름)
{service="auth-server"} | trace_id="4bf92f35..."        # 한 요청이나 작업의 줄
{container="db"}                                        # PostgreSQL 의 줄(JSON 이 아니다)
```

메트릭(Prometheus):

```
up                                                      # Alloy 가 긁는 것(alloy, loki, prometheus, alertmanager, grafana)이 살아 있는가
sum by (service) (rate(http_server_requests_total[5m])) # 서버마다 초당 요청(서버에 메트릭을 붙인 뒤)
```

- 서버의 메트릭은 label `service` 로 가른다. 프로세스마다 `instance` 가 다르니 `sum by (service, …)` 로 합친다. 이름과 label 은 [관측 규격의 메트릭](docs/observability.md#메트릭)에 있다
- Prometheus 는 받기만 하고 아무것도 긁지 않는다. 긁는 일과 서버의 OTLP 를 받는 일은 Alloy 가 한다. 그래서 저장소를 Mimir 로 바꿀 때 Alloy 와 Grafana 의 주소만 바뀐다
- 메트릭도 14일 뒤에 지운다(`docker/prometheus/prometheus.yml`). Prometheus 가 멈춘 동안의 메트릭은 Alloy 가 볼륨(`alloydata`)에 두었다가 보낸다

경보:

규칙은 `docker/prometheus/rules/ai-trpg.yml` 이다(무엇이 언제 울리는지는 [관측 규격의 경보](docs/observability.md#경보)). 울리면 Alertmanager 가 루트 `.env` 에 적은 받는 곳으로 보낸다.
적은 것만 켠다. 넷을 다 적으면 같은 경보가 넷에 함께 간다. 하나도 없으면 Grafana 의 Alerting 화면에서만 본다. 모두 비밀값이라 `tools/fill_env.py` 가 만들지 않는다.

| 받는 곳 | 루트 `.env` 에 적는 것 | 만드는 법 |
| --- | --- | --- |
| Discord | `ALERT_DISCORD_WEBHOOK_URL` | 받을 채널의 설정 > 연동 > 웹후크 > 새 웹후크 > 웹후크 URL 복사 |
| Slack | `ALERT_SLACK_WEBHOOK_URL` | https://api.slack.com/apps 에서 앱을 만들고 Incoming Webhooks 를 켠 뒤 채널을 골라 주소(`https://hooks.slack.com/services/…`)를 받는다 |
| Telegram | `ALERT_TELEGRAM_BOT_TOKEN`, `ALERT_TELEGRAM_CHAT_ID` | Telegram 의 @BotFather 에게 `/newbot` 으로 봇을 만들고 토큰을 받는다. 봇에게 말을 한 번 건 뒤 `https://api.telegram.org/bot<토큰>/getUpdates` 를 열어 `chat.id` 를 적는다 |
| 메일 | `ALERT_SMTP_USER`, `ALERT_SMTP_PASSWORD`, 받는 사람을 바꾸려면 `ALERT_EMAIL_TO` | Gmail 이면 2단계 인증을 켠 뒤 https://myaccount.google.com/apppasswords 에서 앱 비밀번호를 하나 더 만든다. 서버들이 사용자에게 보내는 메일의 것과 나눠 둔다 |
| 바깥 감시 | `ALERT_HEARTBEAT_WEBHOOK_URL` | https://healthchecks.io 에 가입하고(무료) 검사(Check)를 하나 만든다. 주기(Period) 5분, 여유(Grace) 5분으로 두고 ping 주소(`https://hc-ping.com/…`)를 적는다. 끊겼을 때 받을 곳(메일, Discord, Slack, Telegram)은 healthchecks.io 의 Integrations 에서 따로 고른다 |

적은 뒤에는 컨테이너를 새로 만든다(`restart` 는 환경 변수를 다시 읽지 않는다). 로그의 첫 줄에 켠 받는 곳이 찍힌다(`alertmanager: 받는 곳: discord telegram`).
반쯤 적으면(토큰만, 계정만) 그 까닭을 찍고 뜨지 않는다.

```
docker compose --profile observability up -d alertmanager
docker compose --profile observability logs alertmanager
```

시험 경보를 하나 넣어 본다. 30초쯤 뒤에 받는 곳마다 오고, 5분 뒤에 풀렸다는 알림이 온다.

```
docker compose --profile observability exec alertmanager amtool alert add alertname=TestAlert severity=warning --annotation=summary=시험 --alertmanager.url=http://127.0.0.1:9093
```

- 잠시 끄려면(점검하는 동안) Grafana 의 Alerting > Silences 에서 데이터 소스 Alertmanager 를 골라 만든다. 끈 것은 볼륨(`alertmanagerdata`)에 남는다
- Alertmanager 는 포트를 열지 않는다. 화면에 로그인이 없어서 열면 누구나 경보를 끈다
- 바깥 감시는 늘 울리는 경보(`Watchdog`)를 1~2분마다 받는다. Prometheus 나 Alertmanager, PC 나 VM, 인터넷이 죽으면 그 신호가 끊겨 바깥 감시가 알린다. 적지 않으면 그런 것은 알리지 못한다
- 바깥 감시가 신호를 받는지는 healthchecks.io 의 그 검사가 초록(up)인지로 본다. 처음 적고 2분쯤 뒤에 초록이 된다
- 받는 곳 가운데 하나로 보내지 못하면 `AlertDeliveryFailing` 이 나머지 받는 곳으로 간다(웹후크를 지웠다, 메일의 비밀번호가 틀렸다)

- label 은 `service`, `container`, `environment`, `level`, `mode` 뿐이다. 식별자(`request_id`, `trace_id`, `job_id`)와 `version` 은 줄의 값(structured metadata)이라 `|` 뒤에서 거른다.
  JSON 이 아닌 줄(DB, Redis, Loki 등)은 `log_format="other"` 이 붙는다
- 이 compose 프로젝트의 컨테이너만 모은다. 로그는 14일 뒤에 지운다(`docker/loki/config.yaml`). 오래 남겨야 하는 기록(운영자의 접속과 조작, 보안 이벤트, 결제)의 원본은 각 서버의 DB 다
- Alloy 는 Docker 의 소켓을 직접 붙이지 않고 읽기만 넘기는 프록시(`docker-socket-proxy`)를 거친다. 그 프록시는 Alloy 만 닿는 망에 있고 서버들은 프록시에도 Loki 에도 닿지 않는다.
  프록시는 컨테이너의 환경 변수(비밀)를 읽을 수 있으므로 다른 서비스를 그 망(`docker-api`)에 붙이지 않는다
- 비밀번호는 볼륨(`grafanadata`)이 비어 있는 첫 기동 때만 반영된다. 나중에 바꿀 때는
  `docker compose --profile observability exec grafana grafana cli admin reset-admin-password <새 비밀번호>` 다
- 포트가 겹치면 루트 `.env` 의 `GRAFANA_PORT`(3000)로 바꾼다
- 끝나고 바로 사라지는 컨테이너(`*-migrate`)는 Alloy 가 찾기 전에(15초마다 찾는다) 끝나면 모이지 않는다. 마이그레이션의 로그는 `docker compose logs <서비스>` 로 본다

## 외부에 열기 전

로컬에서는 모두 이 PC(127.0.0.1)에서만 닿는다. VM 에 올려 바깥에 열 때 지킬 것이다(#274, #353).
VM 의 설정은 로컬의 `docker-compose.yml` 위에 덮어쓰는 `docker-compose.staging.yml` 이다(#451). 어느 서버에 어떤 값으로 올리는지는 [배포 설계](docs/architecture/deployment.md)에 있다.

**바깥에서 닿는 길은 프록시 하나다.** 로컬의 compose 가 여는 포트는 모두 `127.0.0.1` 에 묶었다. staging 에서 모든 주소에 여는 것은 프록시의 80, 443 둘뿐이다.

| 서비스 | 포트 | 까닭 |
| --- | --- | --- |
| `proxy` | `127.0.0.1:8080`. staging 은 `80`(→8080), `443`(→8443) | 바깥의 요청이 들어오는 입구. staging 에서는 모든 주소에 연다. 그 밖은 staging 에서도 `127.0.0.1` 이다 |
| `auth-server` | `127.0.0.1:8000` | 관리자 화면. SSH 터널로만 붙는다(`ssh -L 8000:127.0.0.1:8000 <서버>`) |
| `db`, `redis` | `127.0.0.1` | PC 에서 직접 띄운 서버가 붙는다 |
| `grafana` | `127.0.0.1:3000` | 로그를 보는 화면(프로필 `observability`). VM 에서는 Tailscale 이 사설망에만 넘긴다(`tailscale serve`). 관리 서버가 생기면 그것이 문이 된다 |

- 게임, 게시판, 결제 서버와 워커는 포트를 열지 않는다. 열면 프록시의 요청 수 제한과 경로 차단을 건너뛰는 길이 된다
- **Docker 는 VM 의 방화벽(ufw 등)을 거치지 않고 포트를 연다.** `127.0.0.1:` 을 빼면 방화벽이 있어도 그 포트가 바로 바깥에 열린다.
  CI(`stack`)가 이것을 본다(`.github/scripts/port_scope.py`). 포트를 열어도 되는 서비스는 그 파일의 표에 까닭과 함께 적는다.
  staging 의 설정은 `--public` 으로 본다. 그때만 프록시의 둘(`PUBLIC_PORTS`)을 모든 주소에 열어도 된다
- `network_mode: host` 는 쓰지 않는다. 컨테이너가 VM 의 네트워크를 그대로 쓰면 `ports` 와 상관없이 다 열린다

**프록시는 믿을 수 있는 머리말만 넘긴다.** 프록시 뒤의 서버는 프록시가 정한 머리말만 믿을 수 있다. 클라이언트가 지어 보낸 것은 지우거나 덮는다.

| 머리말 | 프록시가 하는 일 | 읽는 쪽 |
| --- | --- | --- |
| `X-Forwarded-For` | 받은 것 뒤에 연결한 상대의 주소를 덧붙인다. 앞쪽은 클라이언트가 지어낼 수 있다 | 인증 서버가 뒤에서 `TRUSTED_PROXY_COUNT`(1) 번째만 믿는다 |
| `X-Forwarded-Proto` | 프록시의 연결 방식(`$scheme`)으로 덮는다 | 인증 서버(`SECURE_PROXY_SSL_HEADER`, 프록시를 믿을 때만) |
| `X-Real-IP` | 연결한 상대의 주소로 덮는다 | 결제 서버의 gin 이 읽을 수 있다. 덮지 않으면 클라이언트가 주소를 지어낸다 |
| `Forwarded`, `X-Forwarded-Host` | 지운다 | 이 저장소의 서버는 읽지 않는다. 라이브러리가 읽게 되는 날을 막아 둔다 |
| `X-Request-ID` | nginx 가 정한 값으로 덮는다 | 모든 서버의 로그 |

IP 를 쓰는 것은 인증 서버(시도 횟수)와 프록시(요청 수 제한, 연결한 상대의 주소로 센다)뿐이다. 게임, 게시판, 결제, 알림 서버는 IP 를 쓰지 않는다.

**프록시는 모든 응답에 보안 머리말을 붙인다(#361).** 서버의 응답과 프록시가 직접 낸 404·429·502 모두다. 서버가 같은 머리말을 보내면 지우고 이 값 하나만 보낸다.

| 머리말 | 값 | 막는 것 |
| --- | --- | --- |
| `X-Content-Type-Options` | `nosniff` | JSON 을 HTML 이나 스크립트로 짐작해 실행하는 것. 게시판처럼 사용자의 글을 돌려주는 응답에서 특히 |
| `Content-Security-Policy` | `default-src 'none'; frame-ancestors 'none'` | API 응답이 문서로 열려도 아무것도 불러오거나 실행하지 못한다. 다른 사이트의 iframe 에 들어가지 못한다 |
| `Referrer-Policy` | `no-referrer` | 주소에 든 값이 다른 사이트로 새는 것 |
| `Strict-Transport-Security` | `max-age=31536000`(HTTPS 의 응답에만) | 한 번 HTTPS 로 온 브라우저가 1년 동안 HTTP 로 오지 않는다. 하위 도메인과 preload 는 붙이지 않는다 |

- 값은 `docker/nginx/templates/security-headers.inc.template` 한 곳에 있다
- nginx 는 location 에 `add_header` 가 하나라도 있으면 server 의 `add_header` 를 모두 버린다. 그래서 `add_header` 를 쓰는 location 은 그 파일을 `include` 한다.
  빠뜨리면 그 응답에서만 조용히 빠진다. CI(`stack`)가 서버의 응답, 막은 주소의 404, 429 에서 본다
- 이 CSP 는 API 의 것이다. 화면(#290)을 이 프록시로 내주게 되면 화면에는 화면에 맞는 값을 따로 둔다
- HSTS 의 값은 연결이 HTTPS 일 때만 채워진다(`docker/nginx/templates/http.inc.template` 의 `map`). 로컬의 HTTP 응답에는 없다. 인증 서버는 HSTS 를 내지 않는다(`auth-server/config/security.py`)

**프록시는 앱의 출처에만 CORS 를 연다(#429).** 앱(Capacitor 로 감싼 화면)은 페이지의 출처가 우리 사이트와 달라, CORS 없이는 API 를 부르지 못한다([앱에서의 로그인 유지](docs/product/app-refresh.md)). 웹은 같은 출처라 CORS 가 필요 없다.

- 여는 출처는 Capacitor 의 기본값 둘(`https://localhost`, `capacitor://localhost`)뿐이다. 목록은 `docker/nginx/templates/http.inc.template` 의 `map` 한 곳이다. 서버가 CORS 머리말을 보내도 프록시가 지운다
- 쿠키를 싣는 것은 열지 않는다(`Access-Control-Allow-Credentials` 가 없다). 앱은 access 토큰을 `Authorization` 에 싣는다. 그래서 앱의 출처에서는 refresh 쿠키가 실리지 않는다
- 앱의 미리 묻는 요청(OPTIONS)은 서버에 넘기지 않고 프록시가 204 로 답한다. 허용 방식은 GET, POST, PUT, PATCH, DELETE, 머리말은 `Authorization`, `Content-Type`, `Idempotency-Key`, `Last-Event-ID` 다. 앱의 스크립트는 `X-Request-ID`, `Retry-After`, `Content-Disposition` 을 읽을 수 있다
- 머리말은 `docker/nginx/templates/cors.inc.template` 에 있고 보안 머리말과 같은 곳에서 `include` 한다(같은 함정). 화면의 응답에는 붙지 않는다. CI(`stack`)가 서버의 응답, 막은 주소의 404, 미리 묻는 요청, 다른 출처, 화면에서 본다
- staging 의 허용 주소(`deny all`)보다 미리 묻는 요청의 답이 앞선다(nginx 의 rewrite 단계). 허용 주소 밖에서도 앱의 출처로 OPTIONS 를 보내면 본문 없는 204 를 받는다. 그 밖의 요청은 그대로 막힌다

**컨테이너의 로그는 서비스마다 상한이 있다(#358).** Docker 의 기본은 로그 파일을 끝없이 키운다. VM 에서 오래 띄우면 디스크가 차고, 그러면 DB 가 쓰지 못해 멈춘다.

- `docker-compose.yml` 의 `x-logging`(json-file, 파일 하나 10MB, 5개까지)을 모든 서비스가 `logging: *logging` 으로 쓴다. 서비스마다 최대 50MB, 17개면 850MB 쯤이다
- 새 서비스가 이것을 빠뜨리면 CI(`stack`)가 실패한다(`.github/scripts/logging_scope.py`). 띄운 컨테이너에 상한이 실제로 붙었는지도 본다
- 지난 로그는 상한을 넘으면 사라진다. 오래 남기고 찾아보는 일은 [로그와 메트릭 모으기](#로그와-메트릭-모으기)(Loki, 14일)가 한다
- VM 을 만들 때 Docker 의 기본값에도 같은 상한을 둔다. compose 밖에서 띄운 컨테이너(`docker run` 으로 잠깐 띄운 것)도 디스크를 채우지 않는다.
  `/etc/docker/daemon.json` 에 아래를 적고 Docker 를 다시 띄운다. 이미 만든 컨테이너에는 붙지 않는다

  ```json
  { "log-driver": "json-file", "log-opts": { "max-size": "10m", "max-file": "5" } }
  ```

**TLS 는 nginx 가 직접 끝낸다(staging, #451).** VM 한 대라 앞에 한 단계를 더 두지 않는다. 지금의 규칙(프록시가 하나)이 그대로라 바꿀 것이 가장 적다.

- nginx 가 `8443`(TLS)과 `8080`(HTTP)을 듣는다. 이미지(nginx-unprivileged)는 1024 아래의 포트를 열 수 없으므로 compose 가 `443:8443`, `80:8080` 으로 잇는다(`docker/nginx/staging/default.conf.template`)
- nginx 의 설정은 나눠 둔다. 주소를 서버에 나누는 몸통(`api.inc.template`)과 http 단계(`http.inc.template`)는 로컬과 staging 이 함께 쓰고, 듣는 포트와 TLS, 허용 주소만 다르다. 로컬의 몸통을 고치면 staging 도 같이 바뀐다
- 8080 은 인증서의 확인 파일(HTTP-01, `/.well-known/acme-challenge/`)만 답하고 나머지는 정한 도메인의 HTTPS 로 넘긴다(301). 받은 Host 로 넘기지 않는다
- 8443 은 허용 주소(`docker/nginx/allowlist/*.conf`, git 에 올리지 않는다)에서 온 요청만 서버에 넘긴다. 그 밖은 403 이다. 가동 확인(`/healthz`)은 모두에게 답한다
- 인증서는 Let's Encrypt 로 받는다. 처음 한 번은 손으로 받고(`docker compose run --rm -p 80:80 certbot issue`), 그 뒤로는 certbot 컨테이너가 12시간마다 갱신한다(`docker/certbot/`)
- 갱신한 인증서는 프록시가 제 쪽에서 알아채 다시 읽는다(`docker/nginx/staging/start.sh`). certbot 에 Docker 소켓을 주지 않는다
- 인증서는 90일짜리다. 갱신이 조용히 실패하면 석 달 뒤 사이트가 멈춘다. 14일보다 적게 남으면 certbot 컨테이너가 `unhealthy` 다(`docker/certbot/cert_check.py`)
- 인증 서버는 `TRUSTED_PROXY_COUNT=1` 그대로다. `X-Forwarded-Proto` 가 `https` 로 가므로 인증 서버가 HTTPS 를 안다
- CI(`stack`)가 staging 의 프록시를 자체 서명 인증서로 띄워 본다(`stack-smoke.sh check-staging`)

**앞에 한 단계가 더 생기면(다른 프록시, 클라우드 로드밸런서, Cloudflare) 셋을 함께 바꾼다.** 하나라도 빠지면 오류 없이 조용히 틀린다.

1. nginx 가 앞단을 믿고 진짜 주소를 꺼낸다(`set_real_ip_from <앞단의 주소 대역>`, `real_ip_header X-Forwarded-For`).
   빠뜨리면 요청 수 제한이 모든 사용자를 앞단의 주소 하나로 센다
2. 인증 서버의 `TRUSTED_PROXY_COUNT` 를 2 로 올린다. 빠뜨리면 시도 횟수를 앞단의 주소로 센다
3. `X-Forwarded-Proto` 를 앞단이 보낸 것으로 넘긴다(nginx 가 `$scheme` 으로 덮으면 늘 http 다). 빠뜨리면 인증 서버가 HTTPS 요청을 HTTP 로 본다(`request.is_secure()`)

그리고 서버(VM)는 앞단에서 온 요청만 받게 막는다(보안 그룹이나 방화벽). 앞단을 건너뛰어 바로 오면 1번의 믿음이 깨진다.

## 설계 메모

서버 하나에 속하지 않는 결정만 적는다. 서버별 결정은 각 서버의 설명서에 있다.

**설정 파일을 서버마다 따로 둔다.** 루트 `.env`는 인프라용이고, 서버의 비밀값은
각 서버 폴더의 `.env`에 둔다. 한 서버가 다른 서버의 비밀값을 읽을 수 없게 하기 위해서다.

**DB 인스턴스는 하나, 계정과 스키마는 서버마다 따로 쓴다.** 인증 서버는 `auth` 계정으로
`auth` 스키마만, 게임 서버는 `game` 계정으로 `game` 스키마만, 결제 서버는 `billing` 계정으로 `billing` 스키마만, 게시판 서버는 `board` 계정으로 `board` 스키마만, 알림 서버는 `notification` 계정으로 `notification` 스키마만 쓴다. 다른 서버의 테이블을 직접 읽는 코드는 DB 권한에서 거부된다.
게임 서버의 테스트(`trpg-server/tests/test_schema_isolation.py`)가 이 경계를 확인한다. 새 서버를 더하면 그 서버의 테스트에도 자기 계정으로 같은 검사를 둔다.
서버 간 데이터 교환은 API로만 한다.

**로그인은 인증 서버만 한다.** 다른 서버는 인증 서버의 공개키로 토큰을 검증만 한다.
인증 서버의 DB를 보지 않고, 요청마다 인증 서버를 부르지도 않는다. 사용자는 토큰의 `sub`(`public_id`)로만 가리킨다.

**`main` 은 보호 규칙으로 지킨다.** 지우기와 강제 푸시를 막고, PR 로만 넣는다(승인은 0). 소유자도 예외가 아니다.
머지하려면 필수 검사 `ci-ok` 가 통과해야 한다. `ci-ok` 는 PR 의 관문(`.github/workflows/ci.yml`)이 마지막에 내는 결과다.
관문은 바뀐 파일을 보고 그 서버의 CI 만 부른다(`.github/scripts/changed-servers.sh`). 부르지 않은 서버는 건너뛴 것이고 통과로 친다.
서버의 CI 를 따로 필수로 걸지 않은 이유: 서버마다 자기 폴더가 바뀔 때만 돈다. 돌지 않은 필수 검사를 GitHub 은 "기다리는 중"으로 두고 머지를 막는다.
`docker/` 아래(DB 초기화 스크립트, 프록시의 설정, crontab), compose 파일, 관문 자신이 바뀌면 모두 돈다. 파이썬 서버들이 함께 쓰는 ruff 규칙(루트의 `ruff.toml`)이 바뀌면 인증, 게임, 알림이 돈다. 서버 폴더 밖의 파이썬(`tools/`, `.github/scripts/`, `docker/` 의 검사 스크립트)은 관문의 `repo-python` 이 PR 마다 같은 규칙으로 본다. `main` 에 들어간 뒤에는 서버의 CI 가 예전처럼 제 폴더가 바뀔 때만 스스로 돈다. 위의 배지가 그 결과다.
앱 껍데기(`app/`)가 바뀌면 관문의 `app` 이 화면을 앱의 길로 넣고 디버그 APK 를 만든다(`.github/workflows/app.yml`). AppAuth 플러그인이 실제 Android SDK 로 컴파일되는지 본다. 화면만 고친 PR 은 앱을 고르지 않는다.
서버가 하나라도 바뀌면 관문의 `stack` 이 모든 서버의 이미지를 만들어 compose 로 함께 띄우고, 마이그레이션이 성공했는지, 서버끼리 닿는지, 워커가 다시 뜨기를 되풀이하지 않는지, crontab 의 명령이 한 번씩 성공하는지, 인증 서버의 `.env` 에 메일 서버를 적어도 인증의 서비스 모두가 설정을 읽는지, 비밀이 그것을 쓰는 프로세스에만 가는지, 바깥에 여는 포트가 127.0.0.1 에 묶였는지, 모든 컨테이너의 로그에 상한이 있는지, DB 의 백업이 풀리는지, 프록시가 주소를 나누고 막는지, 모든 응답에 보안 머리말을 붙이는지를 본다(`.github/scripts/stack-smoke.sh`).
staging 의 설정(`docker-compose.staging.yml`)도 겹쳐 읽어 같은 규칙으로 보고, staging 의 프록시를 하나 더 띄워 HTTPS, 넘기기, 허용 주소, HSTS 를 본다(`check-staging`). staging 의 설정을 고친 PR 도 모든 서버를 고른다.

**이미지는 서버마다 같은 규칙으로 만든다.** 여러 단계로 빌드해 실행에 필요한 것만 담고, root 가 아닌 사용자(번호로 적는다)로 돌린다.
기본 이미지는 버전을 고정한다. 비밀(`.env`, JWT 키)은 `.dockerignore` 로 막아 이미지에 넣지 않고, 띄울 때 compose 가 넘긴다.
파이썬과 노드는 Debian slim 을 쓴다. 미리 빌드된 패키지(휠)가 대부분 glibc 용이라 alpine 에서는 소스에서 빌드하느라 느리고 잘 깨진다.
결제 서버는 C 라이브러리에 기대지 않는 실행 파일 하나라 alpine 을 쓴다. 상태 확인에 쓰는 `wget` 이 들어 있다.

**바깥에서 들어오는 길은 프록시(nginx) 하나다.** `/api/v1/<서버>/` 앞부분만 보고 그 서버에 보낸다. 서버마다 주소의 앞부분이 이미 나뉘어 있어서 주소를 고쳐 쓰지 않는다.
그 밖의 주소는 모두 404 다. 관리자 화면(`/admin/`, `/static/`), 서버들의 `/health`, 결제 서버끼리만 부르는 `/api/v1/billing/service/` 가 여기에 든다.
막은 주소도 403 이 아니라 404 다. 그런 주소가 있다는 것조차 알리지 않는다. 결제 대행사의 웹훅은 열려 있다.
IP 마다 요청 수를 센다: 인증의 민감한 요청(로그인, 인증 코드, 가입, 비밀번호)은 1분에 10번, 게시판 검색은 1초에 2번, 그 밖은 1초에 20번(몰려도 40번까지), 게임 서버의 SSE 연결은 동시에 10개.
넘으면 429 와 `Retry-After` 다. 인증 서버의 시도 제한(Redis)이 꺼져 있어도 바깥에서 막고, 인증 서버에 제한이 없는 인증 코드 확인과 비밀번호 재설정 확인도 막는다.
요청 식별자(`X-Request-ID`)는 프록시가 정해 서버에 넘긴다. 프록시의 로그도 공통 규격의 JSON 이다([관측 규격](docs/observability.md#프록시의-줄)).
서버의 주소는 요청마다 Docker 의 DNS 에서 찾는다. 서버가 다시 떠서 주소가 바뀌어도 프록시를 다시 띄울 필요가 없다.
이미지는 `nginxinc/nginx-unprivileged` 다. root 가 아닌 사용자로 돈다.

**워커와 주기 명령은 서버와 같은 이미지의 컨테이너로 따로 돈다.** 컨테이너 하나에 프로세스 하나다. 워커가 죽어도 서버는 살아 있고, 따로 다시 뜬다.
계속 도는 것: 인증 서버의 메일 워커(`auth-mail`)와 환영 크레딧 워커(`auth-welcome-credits`), 결제 서버의 정리 작업(`billing-sweeper`)과 자동 충전의 결제 작업(`billing-autocharge`).
정한 시각에 도는 것은 [supercronic](https://github.com/aptible/supercronic)(컨테이너용 cron)이 `docker/cron/` 의 crontab 대로 부른다(`auth-cron`, `billing-cron`).
시각은 UTC 다. 보안 이벤트 요약은 매시 5분, 오래된 가입 코드 정리와 만료된 토큰 정리, 결제의 대사는 매일 한국 시각 새벽 4시대에 10분씩 띄워 돈다.
앞의 실행이 끝나지 않았으면 다음 실행을 건너뛴다. supercronic 은 명령이 남기는 줄을 그대로 내보내고, 제 줄은 실패만 남긴다.
서버(VM)의 cron 에 맡기지 않은 이유: PC 와 CI 에서 돌려 볼 수 없고, 설정이 저장소 밖에 생긴다. Docker 소켓으로 다른 컨테이너를 부르는 도구(Ofelia 등)는 그 컨테이너가 호스트의 root 와 같은 권한을 갖게 되어 쓰지 않았다.

**마이그레이션은 서버가 뜰 때 돌리지 않는다.** 서버마다 한 번 돌고 끝나는 컨테이너(`*-migrate`)가 하고, 서버는 그것이 성공해야 뜬다.
서버를 여럿 띄워도 마이그레이션은 한 번만 돈다. 실패하면 서버가 뜨지 않아서 바로 드러난다.

## 자주 겪는 문제

인프라에 관한 것만 적는다. 서버별 문제는 각 서버의 설명서에 있다.

**`docker compose ps`에서 db의 포트 칸이 비어 있다**

Windows에서 Hyper-V가 해당 포트를 예약한 경우다. 예약 구간을 확인하고
`.env`의 `POSTGRES_PORT`를 구간 밖의 값으로 바꾼다. `auth-server/.env`의
`DATABASE_URL` 포트도 함께 맞춘다.

```
netsh interface ipv4 show excludedportrange protocol=tcp
```

**인증 서버의 테스트가 `permission denied to create database` 로 실패한다**

`auth` 계정에 테스트용 DB 를 만들 권한이 없다. 루트 `.env` 에 `AUTH_DB_ALLOW_TEST_DB=true` 가 없는 채로 볼륨을 만든 경우다.
볼륨을 지워도 되면 그 줄을 넣고 다시 만든다. 데이터를 남겨야 하면 관리 계정으로 권한만 준다.

```
docker compose exec db sh -c 'psql -U "$POSTGRES_USER" -d "$POSTGRES_DB" -c "ALTER ROLE auth CREATEDB"'
```

**`required variable IMAGE_STORE_SECRET_ACCESS_KEY is missing a value`**

그림 저장소가 생기기 전에 만든 루트 `.env` 다. `uv run --no-project python tools/fill_env.py` 를 한 번 돌리면 그 줄을 더하고 채운다.
이미 적힌 값은 바꾸지 않는다.

**`password authentication failed for user "auth"`**

`auth` 계정이 없거나 비밀번호가 다르다. 초기화 스크립트는 볼륨이 비어 있을 때만
실행되므로, 스크립트를 추가하기 전에 만든 볼륨에는 계정이 없다.
데이터를 지워도 되는 상태라면 볼륨을 지우고 다시 띄운다.

```
docker compose down -v
docker compose up -d
```

## 구조

```
.github/workflows/        서버별 CI 와 PR 의 관문(ci.yml)
.github/scripts/          관문이 검사할 서버를 고르는 스크립트와 그 테스트, 컨테이너로 띄워 보는 스크립트, 설정 검사(비밀, 열린 포트, 로그 상한)
auth-server/              Django 인증 서버 (독립된 uv 프로젝트)
trpg-server/              FastAPI 게임 서버 (독립된 uv 프로젝트)
board-server/             FastAPI 게시판 서버 (독립된 uv 프로젝트)
billing-server/           Go 결제 서버 (독립된 Go 모듈). 연습용이고 실제 결제가 아니다
notification-server/      FastAPI 알림 서버 (독립된 uv 프로젝트)
asset-server/             FastAPI 자산 서버. 페르소나, 캐릭터, 세계관, 로어북, 그림 (독립된 uv 프로젝트)
chat-server/              FastAPI 캐릭터 1:1 대화 서버 (독립된 uv 프로젝트)
story-server/             FastAPI 세계관 기반 스토리 서버 (독립된 uv 프로젝트)
shared/                   FastAPI 서버들이 함께 쓰는 코드(server-core, ai-core, conversation-core, catalog-core, reference-core). 서버의 이미지에 빌드할 때 넣는다
web/                      화면(Vite, React, TypeScript, npm workspaces). 빌드한 것을 프록시의 이미지에 담는다(web/Dockerfile)
app/                      앱 껍데기(Capacitor, Android, #429). 화면의 빌드를 담고 refresh 토큰을 쥐는 플러그인(AppAuth)이 있다. 시험 단계다(app/README.md)
docker/postgres/init/     서버별 DB 계정과 스키마를 만드는 초기화 스크립트
docker/nginx/templates/   프록시(nginx)의 설정. 로컬과 staging 이 함께 쓰는 몸통(api.inc), 화면(web.inc), http 단계(http.inc), 보안 머리말, 앱의 CORS(cors.inc)
docker/nginx/staging/     staging 의 프록시: 듣는 포트와 TLS, 허용 주소, 인증서를 지켜보다 다시 읽히는 시작 스크립트
docker/nginx/allowlist/   staging 의 허용 주소. 보기(allow.conf.example)만 올리고 실제 파일(*.conf)은 VM 에만 둔다
docker/certbot/           staging 의 인증서(Let's Encrypt)를 받고 갱신하는 스크립트, 인증서의 남은 날짜 검사
docker/cron/              주기 명령의 crontab (인증, 결제)
docker/backup/            DB 의 백업과 복원 확인 스크립트
docker/backup-offsite/    staging 의 바깥 백업: age 로 잠가 S3 에 올리고 주마다 풀어 보는 스크립트, 그 이미지, S3 접근 키의 권한
docker/alloy/             수집기(Grafana Alloy)의 설정. 로그(config.alloy)와 메트릭(metrics.alloy, 디스크 포함)
docker/disks/             staging 의 데이터 디스크(DB, 관측)에 컨테이너의 폴더를 만드는 스크립트
docker/loki/              로그 저장소(Loki)의 설정
docker/prometheus/        메트릭 저장소(Prometheus)의 설정
docker/grafana/           Grafana 가 뜰 때 붙이는 데이터 소스(Loki, Prometheus)
docs/                     서버들이 함께 지키는 규격 (관측), 설계와 화면 명세, 서버마다의 API 목록(docs/api/, OpenAPI)
tools/                    패치 zip 을 적용하는 도구(apply_ai_update.py), .env 아홉을 만들고 비밀을 채우는 도구(fill_env.py), 그 위에 staging 의 값을 적는 도구(staging_env.py), 서버마다의 API 목록을 뽑는 도구(export_openapi.py)
docker-compose.yml        PostgreSQL, Redis, DB 의 백업, 그림 저장소(SeaweedFS), 모든 서버와 워커, cron, 프록시(프로필 app), 로그와 메트릭 모으기(프로필 observability)
docker-compose.staging.yml  staging(VM)에서 위의 파일에 덮어쓰는 설정. TLS, 허용 주소, certbot, 임베딩의 Ollama, 환경 이름
docker-compose.e2e.yml    종단간 테스트(web/e2e)에서만 덮어쓰는 설정. 메일을 받아 두는 Mailpit, 가짜 언어 모델(tools/e2e/), 게임·chat·story 서버가 그 모델을 부르게, asset 서버가 누구나 작품을 공개하게
.env.example              인프라 환경 변수 목록
```
