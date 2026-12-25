# shared/reference-core/src/reference_core/credits.py

"""
화면에 보일 참고 자료의 출처 목록. 함께 싣는 데이터 파일(reference_core/data/)에서 만든다. DB 를 모른다.

참고 자료는 서술에 섞인다. 섞인 글이 어디서 왔는지 사용자가 볼 수 있어야 한다.
SRD 5.1 은 CC BY 4.0, 위키백과는 CC BY-SA 4.0 이고 둘 다 출처를 밝히게 한다.
  - 자료마다 출처 표시의 글 하나(reference_core/attributions.py 의 것과 같다)
  - 위키백과는 줄마다 원문이 다르다. 문서의 제목, 언어판, 원문의 주소, 받은 판(revision)을 함께 싣는다.
    SRD 는 문서 하나라 줄마다의 주소가 없다

서버의 표가 아니라 파일에서 읽는다. 서버 셋(trpg, chat, story)이 같은 파일을 넣으므로 어느 서버가 내줘도 같다.
운영자가 아직 넣지 않았으면 쓰지 않는 자료의 출처까지 보이지만, 덜 밝히는 것보다 낫다.
파일은 프로세스에서 한 번만 읽는다(SRD 파일이 크다).
"""

from collections.abc import Sequence
from dataclasses import dataclass
from functools import cache
from pathlib import Path

from reference_core.attributions import ATTRIBUTIONS
from reference_core.data import DATA_FILES
from reference_core.records import ReferenceDocument, ReferenceRecord, read_document


@dataclass(frozen=True)
class CreditedPage:
    """원문 하나. name 은 문서의 제목, lang 은 언어판(ko, en), url 은 원문의 주소, revision_id 는 받은 판이다."""

    name: str
    lang: str
    url: str
    revision_id: int


@dataclass(frozen=True)
class SourceCredit:
    """자료 하나의 출처. attribution 은 출처 표시의 글, license 는 라이선스의 이름, pages 는 줄마다의 원문이다."""

    source: str
    license: str
    attribution: str
    pages: tuple[CreditedPage, ...]


def page_of(record: ReferenceRecord) -> CreditedPage | None:
    """줄의 원문. 원문의 주소가 없는 줄(SRD)이면 None 이다."""
    url = record.data.get('url')
    if not url:
        return None
    return CreditedPage(
        name=record.name,
        lang=str(record.data.get('lang', '')),
        url=str(url),
        revision_id=int(record.data.get('revision_id', 0)),
    )


def credit_of(document: ReferenceDocument) -> SourceCredit:
    """데이터 파일 하나의 출처. 원문은 제목의 차례다."""
    pages = [page for page in map(page_of, document.entries) if page is not None]
    return SourceCredit(
        source=document.source,
        license=document.origin.license,
        attribution=ATTRIBUTIONS.get(document.source, document.origin.attribution),
        pages=tuple(sorted(pages, key=lambda page: (page.name, page.lang))),
    )


def read_credits(paths: Sequence[Path]) -> tuple[SourceCredit, ...]:
    """데이터 파일들의 출처. 파일의 차례다."""
    return tuple(credit_of(read_document(path)) for path in paths)


@cache
def packaged_credits() -> tuple[SourceCredit, ...]:
    """함께 싣는 데이터 파일들의 출처. 한 번 읽고 기억한다."""
    return read_credits(DATA_FILES)
