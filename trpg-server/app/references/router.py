# trpg-server/app/references/router.py

"""
참고 자료 API(#482 4단계). 찾기와, 고른 줄을 내 로어북으로 복사하기, 그리고 출처 목록(#1338).

복사의 주소는 로어북의 주소 아래에 둔다(/lorebooks/{id}/entries/copies). 결과가 그 로어북의 항목이라서다.
라우터는 여기 둔다. 로어북(app/assets/)은 참고 자료를 모르게 한다.
찾기와 복사는 로그인을 요구한다. 참고 자료는 누구나 찾고 복사한다. 넣는 곳은 자기 로어북뿐이다.
출처 목록(/references/credits)만 로그인 없이 열린다. 서술에 섞인 글이 어디서 왔는지는 누구나 볼 수 있어야 한다.
"""

import uuid
from typing import Annotated

from fastapi import APIRouter, Query, Request, status
from fastapi.responses import JSONResponse
from reference_core.attributions import attributions_of
from reference_core.credits import SourceCredit, packaged_credits
from reference_core.records import ReferenceKind, StoredReference
from server_core.auth.dependencies import CurrentUser

from app.assets.lorebooks.router import to_entry_detail
from app.assets.routing import Paging, Session
from app.references import service
from app.references.copying import NotCopyableError
from app.references.schemas import (
    SEARCH_TEXT_MAX_LENGTH,
    CreditedPageItem,
    LoreCopyResult,
    MonsterSheetProposal,
    ReferenceCopy,
    ReferenceCredits,
    ReferenceItem,
    ReferencePage,
    SourceCreditItem,
)
from app.references.service import NoRulebookError, NotCopiedError, ReferenceNotFoundError
from app.references.sheets import RulesNotSrdError

router = APIRouter()


def to_item(reference: StoredReference) -> ReferenceItem:
    """줄 하나를 응답의 모양으로. 보이는 이름과 글(한국어, 없으면 원본)이다."""
    return ReferenceItem(
        id=reference.id,
        source=reference.source,
        key=reference.key,
        kind=ReferenceKind(reference.kind),
        name=reference.shown_name,
        original_name=reference.name,
        content=reference.shown_content,
    )


def to_credit(credit: SourceCredit) -> SourceCreditItem:
    """자료 하나의 출처를 응답의 모양으로."""
    pages = [
        CreditedPageItem(name=page.name, lang=page.lang, url=page.url, revision_id=page.revision_id)
        for page in credit.pages
    ]
    return SourceCreditItem(source=credit.source, license=credit.license, attribution=credit.attribution, pages=pages)


async def handle_reference_not_found(request: Request, error: ReferenceNotFoundError) -> JSONResponse:
    """보낸 id 중 없는 줄이 있으면 404 다. 어느 것인지 싣는다. 앱에 한 번 등록한다(app/main.py)."""
    return JSONResponse(
        status_code=status.HTTP_404_NOT_FOUND,
        content={
            'detail': '참고 자료를 찾을 수 없습니다.',
            'code': 'reference_not_found',
            'reference_ids': [str(reference_id) for reference_id in error.ids],
        },
    )


async def handle_not_copyable(request: Request, error: NotCopyableError) -> JSONResponse:
    """복사할 수 없는 자료(위키백과)의 줄을 고르면 422 다. 그 줄의 key 를 싣는다. 앱에 한 번 등록한다(app/main.py)."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            'detail': '이 참고 자료는 서술에만 쓰고 복사할 수 없습니다.',
            'code': 'not_copyable',
            'keys': error.keys,
        },
    )


async def handle_no_rulebook(request: Request, error: NoRulebookError) -> JSONResponse:
    """시나리오에 룰북이 없으면 409 다. 룰북을 붙이면 풀린다. 앱에 한 번 등록한다(app/main.py)."""
    return JSONResponse(
        status_code=status.HTTP_409_CONFLICT,
        content={'detail': '룰북을 붙인 시나리오에만 시트를 제안할 수 있습니다.', 'code': 'no_rulebook'},
    )


async def handle_not_copied(request: Request, error: NotCopiedError) -> JSONResponse:
    """참고 자료에서 복사한 몬스터가 아니면 422 다. 앱에 한 번 등록한다(app/main.py)."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={'detail': '참고 자료에서 복사한 몬스터에만 시트를 제안할 수 있습니다.', 'code': 'not_copied'},
    )


async def handle_rules_not_srd(request: Request, error: RulesNotSrdError) -> JSONResponse:
    """룰북의 규칙에 SRD 의 능력치가 없으면 422 다. 빠진 이름표를 싣는다. 앱에 한 번 등록한다(app/main.py)."""
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
        content={
            'detail': '룰북의 능력치가 SRD 와 달라 시트를 제안할 수 없습니다.',
            'code': 'rules_not_srd',
            'missing': error.missing,
        },
    )


@router.get('/references/credits', response_model=ReferenceCredits, status_code=status.HTTP_200_OK, tags=['references'])
def read_reference_credits() -> ReferenceCredits:
    """
    참고 자료의 출처 목록. 로그인 없이 열린다. 자료마다 출처 표시의 글과, 위키백과 줄마다의 원문 주소다.

    함께 싣는 데이터 파일에서 읽는다(reference_core/credits.py). DB 를 읽지 않는다. chat 과 story 도 같은 파일을 넣는다.
    처음 부를 때 파일을 읽으므로 동기 함수로 둔다(스레드에서 돈다). 그 뒤로는 기억한 것을 준다.
    """
    return ReferenceCredits(sources=[to_credit(credit) for credit in packaged_credits()])


@router.get('/references', response_model=ReferencePage, status_code=status.HTTP_200_OK, tags=['references'])
async def search_references(
    user: CurrentUser,
    session: Session,
    paging: Paging,
    q: Annotated[str, Query(max_length=SEARCH_TEXT_MAX_LENGTH)] = '',
    kind: ReferenceKind | None = None,
) -> ReferencePage:
    """
    참고 자료를 이름(한국어 이름, 원본의 이름, 다른 이름)으로 찾는다. q 가 비면 전부다. kind 로 종류를 거른다.
    복사할 것을 고르는 곳이라 복사할 수 있는 자료의 줄만 보인다(위키백과는 서술에만 쓴다).

    보이는 이름의 차례다. 쪽마다 출처 표시(attributions)가 함께 온다.
    """
    references, total = await service.search_references(session, q, kind, paging.limit, paging.offset)
    return ReferencePage(
        items=[to_item(reference) for reference in references],
        total=total,
        attributions=attributions_of(references),
    )


@router.post(
    '/lorebooks/{lorebook_id}/entries/copies',
    response_model=LoreCopyResult,
    status_code=status.HTTP_201_CREATED,
    tags=['lorebooks'],
)
async def copy_to_lorebook(
    lorebook_id: uuid.UUID, data: ReferenceCopy, user: CurrentUser, session: Session
) -> LoreCopyResult:
    """
    고른 참고 자료를 자기 로어북의 항목으로 복사한다. 물건은 물건, 몬스터는 몬스터 항목이다(타입은 원본의 생물 분류).

    이미 복사해 둔 줄은 건너뛴다(skipped). 다 넣으면 상한을 넘으면 하나도 넣지 않고 409 다.
    없는 줄이 있으면 404(reference_not_found), 복사할 수 없는 자료의 줄이 있으면 422(not_copyable)다.
    """
    outcome = await service.copy_to_lorebook(session, user.user_id, lorebook_id, data.reference_ids)
    return LoreCopyResult(created=[to_entry_detail(entry) for entry in outcome.created], skipped=outcome.skipped)


@router.get(
    '/scenarios/{scenario_id}/monsters/{monster_id}/sheet-proposal',
    response_model=MonsterSheetProposal,
    status_code=status.HTTP_200_OK,
    tags=['scenarios'],
)
async def propose_monster_sheet(
    scenario_id: uuid.UUID, monster_id: uuid.UUID, user: CurrentUser, session: Session
) -> MonsterSheetProposal:
    """
    참고 자료(SRD)에서 복사한 몬스터에 시나리오의 룰북으로 시트를 제안한다. 저장하지 않는다.

    sheet 는 시나리오의 monster_sheets 에 그대로 넣을 수 있다. notes 는 원본과 다르게 옮긴 것들이다.
    몬스터는 시나리오에 붙인 로어북의 몬스터 항목이어야 한다(아니면 404). 룰북이 없으면 409(no_rulebook),
    복사한 몬스터가 아니면 422(not_copied), 룰북의 능력치가 SRD 와 다르면 422(rules_not_srd)다.
    """
    sheet, notes, origin = await service.propose_monster_sheet(session, user.user_id, scenario_id, monster_id)
    return MonsterSheetProposal(sheet=sheet, notes=notes, copied_from=origin)
