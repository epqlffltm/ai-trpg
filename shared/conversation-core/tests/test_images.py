# shared/conversation-core/tests/test_images.py

"""
그림 목록의 규칙(conversation_core/images.py, F28)을 검증한다. DB 도 모델도 쓰지 않는다.

보는 것.
  - 판의 문서를 읽고, 코드가 없는 줄은 버린다
  - 지시에는 auto 인 그림만 들고, 없으면 지시가 없다. 상한이 있다
  - 답의 {img:…} 는 아는 코드나 이름(대소문자 무시)이면 코드로 남고, 모르면 지운다. 주소는 남지 않는다
"""

from conversation_core.images import LISTED_MAX, CodedImage, instruction, keep_known, lookup, read_images

ROWS = [
    {'code': 'ab2cd', 'name': 'face/smile', 'description': '웃는 얼굴', 'mode': 'auto'},
    {'code': 'zz9yy', 'name': '', 'description': '비밀의 방', 'mode': 'manual'},
    {'name': '코드 없음'},
]


def test_rows_without_a_code_are_dropped():
    assert read_images(ROWS) == (
        CodedImage('ab2cd', 'face/smile', '웃는 얼굴', 'auto'),
        CodedImage('zz9yy', '', '비밀의 방', 'manual'),
    )


def test_only_auto_images_are_listed():
    text = instruction(read_images(ROWS)) or ''

    assert '{img:ab2cd} 웃는 얼굴' in text
    assert 'zz9yy' not in text
    assert instruction([CodedImage('zz9yy', mode='manual')]) is None
    many = [CodedImage(f'c{index:04d}') for index in range(LISTED_MAX + 5)]
    assert (instruction(many) or '').count('{img:') == LISTED_MAX + 1  # 지시의 예 한 줄 + 목록


def test_known_tokens_stay_as_codes_and_others_go():
    known = lookup(read_images(ROWS))
    text = '{img:AB2CD} 안녕 {img:FACE/smile} {img:nope} {img:https://x.y/a.png} {img:zz9yy}'

    assert keep_known(text, known) == '{img:ab2cd} 안녕 {img:ab2cd}   {img:zz9yy}'
