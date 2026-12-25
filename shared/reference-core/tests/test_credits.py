# shared/reference-core/tests/test_credits.py

"""
화면에 보일 출처 목록(reference_core/credits.py)을 검증한다. 함께 싣는 데이터 파일을 그대로 읽는다.
"""

from reference_core.attributions import ATTRIBUTIONS
from reference_core.credits import CreditedPage, credit_of, packaged_credits, page_of, read_credits
from reference_core.data import DATA_FILES, WIKIPEDIA_FILE
from reference_core.records import (
    ReferenceDocument,
    ReferenceKind,
    ReferenceOrigin,
    ReferenceRecord,
    ReferenceSource,
    read_document,
)


def record(name: str, **data: object) -> ReferenceRecord:
    return ReferenceRecord(key=f'k/{name}', kind=ReferenceKind.TOPIC, name=name, data=data)


def document(source: ReferenceSource, entries: list[ReferenceRecord]) -> ReferenceDocument:
    origin = ReferenceOrigin(dataset='d', revision='r', license='CC-BY-SA-4.0', attribution='from the file')
    return ReferenceDocument(format=1, source=source, origin=origin, entries=entries)


def test_a_line_with_a_source_address_becomes_a_page():
    url = 'https://ko.wikipedia.org/wiki/범선'
    line = record('범선', lang='ko', page_id=1, revision_id=42, url=url)

    assert page_of(line) == CreditedPage(name='범선', lang='ko', url=url, revision_id=42)


def test_a_line_without_a_source_address_has_no_page():
    # SRD 는 문서 하나라 줄마다의 주소가 없다
    assert page_of(record('고블린', challenge='1/4')) is None
    assert page_of(record('빈 주소', url='')) is None


def test_the_pages_of_a_source_come_in_the_order_of_their_names():
    lines = [record('Carrack', lang='en', revision_id=2, url='u2'), record('가마', lang='ko', revision_id=1, url='u1')]

    credit = credit_of(document(ReferenceSource.WIKIPEDIA, lines))

    assert [page.name for page in credit.pages] == ['Carrack', '가마']
    assert (credit.source, credit.license) == ('wikipedia', 'CC-BY-SA-4.0')
    # 출처 표시의 글은 화면의 다른 곳(찾기)과 같은 것이다
    assert credit.attribution == ATTRIBUTIONS[ReferenceSource.WIKIPEDIA]


def test_every_shipped_source_is_credited_in_the_order_of_the_files():
    credits = packaged_credits()

    assert [credit.source for credit in credits] == [read_document(path).source for path in DATA_FILES]
    assert all(credit.attribution == ATTRIBUTIONS[credit.source] for credit in credits)
    assert packaged_credits() is credits


def test_every_wikipedia_line_points_at_its_article_and_revision():
    # CC BY-SA 는 원문을 가리키게 한다. 줄 하나라도 주소나 받은 판이 빠지면 여기서 걸린다
    (credit,) = read_credits([WIKIPEDIA_FILE])
    entries = read_document(WIKIPEDIA_FILE).entries

    assert len(credit.pages) == len(entries) > 0
    assert all(page.lang in ('ko', 'en') for page in credit.pages)
    assert all(page.url.startswith(f'https://{page.lang}.wikipedia.org/wiki/') for page in credit.pages)
    assert all(page.revision_id > 0 for page in credit.pages)
