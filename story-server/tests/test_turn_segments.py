# story-server/tests/test_turn_segments.py

"""
말 조각 나누기(app/turns/segments.py)를 검증한다. 순수 함수라 DB 도 앱도 없다.

보는 것.
  - 표식의 이름: 인물의 id 와 이름, 서술(narration, 서술)을 받는다. 대소문자를 가리지 않는다
  - 장면에 없는 인물의 줄은 버리고 센다. 표식을 어긴 줄은 서술이다. 빈 줄은 버린다
  - 흘러오는 대로 자른다: 머리를 다 받기 전에는 내보내지 않고, 정해지면 받는 대로 내보낸다. 어디서 잘려 와도 같다
  - 끝나면 남은 줄을 마저 자른다. 표식을 붙인 줄로 다시 쓰면 같은 조각이 된다
  - 이어서 출력: 첫 줄에 표식이 없으면 끊긴 마지막 조각을 앞의 빈칸째 이어 쓰고 새 조각을 알리지 않는다.
    첫 줄이 표식이면 새 조각이다. 줄을 바꾼 뒤의 표식 없는 줄은 서술이다. 이어 쓴 것이 없으면 조각이 없다
  - 표정: 표정이 있는 인물의 줄 맨 앞의 표식을 떼어 그 조각의 표정으로 둔다(모르는 이름과 기본은 None).
    서술과 표정이 없는 인물의 줄, 닫히지 않은 표식, 끊긴 조각을 이어 쓰는 줄은 글로 둔다. 저장은 고른 것만 적는다
"""

import pytest

from app.turns.segments import (
    DROPPED,
    Segment,
    SegmentStart,
    SegmentText,
    SpeakerSplitter,
    continuing_splitter,
    merge_events,
    render_segments,
    segment_dicts,
    segments_of,
    speaker_labels,
    split_segments,
)

# 장면에는 미나와 준, 판에는 소라도 있다(장면에 없다)
LABELS = speaker_labels([('mina', '미나'), ('jun', '준')], [('sora', '소라')])


def test_labels_take_ids_and_names_case_insensitively():
    assert LABELS == {'mina': 'mina', 'jun': 'jun', '미나': 'mina', '준': 'jun', 'sora': DROPPED, '소라': DROPPED}
    assert speaker_labels([('Mina', 'MINA')]) == {'mina': 'Mina'}


def test_the_scene_cast_comes_before_the_absent():
    # 장면에 없는 인물의 이름이 장면의 인물의 id 나 이름과 같으면 장면의 인물이다
    labels = speaker_labels([('mina', '미나')], [('rin', 'mina'), ('mina2', '미나')])

    assert labels == {'mina': 'mina', '미나': 'mina', 'rin': DROPPED, 'mina2': DROPPED}


def test_a_name_that_clashes_is_not_a_label():
    # 서술의 표식과 같은 이름, 다른 인물의 id 와 같은 이름은 이름으로 받지 않는다
    labels = speaker_labels([('a', 'narration'), ('b', 'a'), ('c', '')])

    assert labels == {'a': 'a', 'b': 'b', 'c': 'c'}


def test_lines_become_segments():
    text = '@narration: 해가 진다.\n@mina: 늦었네.\n@준: 미안.\n@서술: 바람.'

    segments, dropped = split_segments(text, LABELS)

    assert segments == (
        Segment(None, '해가 진다.'),
        Segment('mina', '늦었네.'),
        Segment('jun', '미안.'),
        Segment(None, '바람.'),
    )
    assert dropped == 0


def test_a_speaker_outside_the_scene_is_dropped_and_counted():
    segments, dropped = split_segments('@mina: 안녕.\n@sora: 나도 있어.\n@sora: 정말로.\n@narration: 끝.', LABELS)

    assert [segment.speaker for segment in segments] == ['mina', None]
    assert dropped == 2


@pytest.mark.parametrize(
    'line',
    [
        '그냥 쓴 줄.',
        '@: 이름이 없다.',
        '@이름이 너무 길어서 표식이 아니라고 봐야 하는 줄은 서술로 돌린다 마침표.',
        '@mina 콜론이 없다',
    ],
)
def test_a_line_breaking_the_marker_is_narration(line: str):
    segments, dropped = split_segments(line, LABELS)

    assert segments == (Segment(None, line),)
    assert dropped == 0


def test_blank_lines_and_empty_markers_are_skipped():
    segments, _ = split_segments('\n\n@mina:   \n  @jun:  응.  \r\n\n', LABELS)

    assert segments == (Segment('jun', '응.'),)


def test_a_name_outside_the_world_is_kept_as_narration():
    text = '@상인: 어서 오세요.\n@상인: "싸게 드려요."\n@상인:\n@mina: 고마워요.'

    segments, dropped = split_segments(text, LABELS)

    assert segments == (
        Segment(None, '상인: "어서 오세요."'),
        Segment(None, '상인: "싸게 드려요."'),
        Segment('mina', '고마워요.'),
    )
    assert dropped == 0


def test_an_extra_line_streams_the_same_however_it_is_cut():
    text = '@상인: 어서 오세요.  \n@mina: 네.'
    whole, _ = split_segments(text, LABELS)

    for size in (1, 2, 5, len(text)):
        events, splitter = stream([text[i : i + size] for i in range(0, len(text), size)])
        assert splitter.segments() == whole == (Segment(None, '상인: "어서 오세요."'), Segment('mina', '네.'))
        assert events[0] == SegmentStart(None)
        assert ''.join(event.text for event in events[1:3] if isinstance(event, SegmentText)).startswith('상인: "어서')


def test_an_extra_line_does_not_read_an_expression():
    segments, _ = split_segments('@상인: <expression>웃음</expression>네.', LABELS, {'mina': ('웃음',)})

    assert segments == (Segment(None, '상인: "<expression>웃음</expression>네."'),)


def stream(pieces: list[str]) -> tuple[list, SpeakerSplitter]:
    splitter = SpeakerSplitter(LABELS)
    events = []
    for piece in pieces:
        events.extend(splitter.feed(piece))
    events.extend(splitter.finish())
    return merge_events(events), splitter


def test_text_waits_for_the_marker_then_flows():
    splitter = SpeakerSplitter(LABELS)

    assert splitter.feed('@mi') == []
    assert merge_events(splitter.feed('na: 안')) == [SegmentStart('mina'), SegmentText('안')]
    assert merge_events(splitter.feed('녕\n@narr')) == [SegmentText('녕')]
    assert merge_events(splitter.feed('ation: 바람')) == [SegmentStart(None), SegmentText('바람')]


def test_streaming_gives_the_same_segments_however_it_is_cut():
    text = '@narration: 문이 열린다.\n@mina: 왔구나!\n@sora: 숨은 사람.\n그리고 정적.'
    whole, _ = split_segments(text, LABELS)

    for size in (1, 2, 3, 7, len(text)):
        events, splitter = stream([text[i : i + size] for i in range(0, len(text), size)])
        assert splitter.segments() == whole
        assert splitter.dropped == 1
        assert events == [
            SegmentStart(None),
            SegmentText('문이 열린다.'),
            SegmentStart('mina'),
            SegmentText('왔구나!'),
            SegmentStart(None),
            SegmentText('그리고 정적.'),
        ]


def test_an_unfinished_last_line_is_kept_on_finish():
    events, splitter = stream(['@mina: 그러니까', ' 말이야'])

    assert splitter.segments() == (Segment('mina', '그러니까 말이야'),)
    assert events == [SegmentStart('mina'), SegmentText('그러니까 말이야')]


def test_a_cut_marker_at_the_end_is_narration():
    _, splitter = stream(['@mi'])

    assert splitter.segments() == (Segment(None, '@mi'),)


def test_rendering_round_trips():
    segments = (Segment(None, '해가 진다.'), Segment('mina', '늦었네.'))

    rendered = render_segments(segments)

    assert rendered == '@narration: 해가 진다.\n@mina: 늦었네.'
    assert split_segments(rendered, LABELS) == (segments, 0)
    assert segment_dicts(segments) == [{'speaker': None, 'text': '해가 진다.'}, {'speaker': 'mina', 'text': '늦었네.'}]


# --- 이어서 출력 ---

CUT = (Segment(None, '바람이 분다.'), Segment('mina', '늦었'))


def continued(pieces: list[str]) -> tuple[list, tuple[Segment, ...]]:
    splitter = continuing_splitter(LABELS, CUT)
    events = []
    for piece in pieces:
        events.extend(splitter.feed(piece))
    events.extend(splitter.finish())
    return merge_events(events), splitter.segments()


def test_an_unmarked_first_line_carries_on_the_cut_segment():
    events, segments = continued(['네. 기다', '렸어.\n@jun: 나도.'])

    # 첫 줄은 새 조각을 알리지 않고 미나의 조각에 붙는다
    assert events[0] == SegmentText('네. 기다렸어.')
    assert segments == (Segment(None, '바람이 분다.'), Segment('mina', '늦었네. 기다렸어.'), Segment('jun', '나도.'))


def test_the_space_at_the_cut_is_kept():
    _, segments = continued([' 정말로.'])

    assert segments[-1] == Segment('mina', '늦었 정말로.')


def test_a_marked_first_line_is_a_new_segment():
    events, segments = continued(['@jun: 왔어?'])

    assert events[0] == SegmentStart('jun')
    assert segments[-2:] == (Segment('mina', '늦었'), Segment('jun', '왔어?'))


def test_after_a_new_line_an_unmarked_line_is_narration():
    _, segments = continued(['\n해가 졌다.'])

    assert segments[-1] == Segment(None, '해가 졌다.')


def test_nothing_carried_on_is_no_segments():
    assert continued(['\n   \n'])[1] == ()
    # 장면에 없는 인물의 줄뿐이어도 이어 쓴 것이 없다
    assert continued(['@sora: 안녕'])[1] == ()


# --- 표정 ---

FACES = {'mina': ('웃음', '화남')}


def test_a_line_may_start_with_its_expression():
    text = '@mina: <expression>웃음</expression> 늦었네.\n@jun: <expression>웃음</expression>나도.\n@narration: 바람.'

    segments, _ = split_segments(text, LABELS, FACES)

    # 표정이 없는 인물(준)과 서술은 표식을 찾지 않고 글로 둔다
    assert segments == (
        Segment('mina', '늦었네.', '웃음'),
        Segment('jun', '<expression>웃음</expression>나도.'),
        Segment(None, '바람.'),
    )


def test_an_unknown_or_base_expression_is_the_base_one():
    text = '@mina: <expression>졸림</expression>음.\n@mina: <expression>기본</expression>응.\n@mina: 그래.'

    segments, _ = split_segments(text, LABELS, FACES)

    assert [(segment.text, segment.expression) for segment in segments] == [
        ('음.', None),
        ('응.', None),
        ('그래.', None),
    ]


def test_the_expression_comes_with_the_segment_start_wherever_the_text_is_cut():
    text = '@mina: <expression>화남</expression>왜 늦었어?'
    splitter = SpeakerSplitter(LABELS, FACES)

    events = [event for char in text for event in splitter.feed(char)] + splitter.finish()

    assert merge_events(events) == [SegmentStart('mina', '화남'), SegmentText('왜 늦었어?')]


def test_an_unclosed_marker_stays_as_text():
    segments, _ = split_segments('@mina: <expression>웃음 늦었네.', LABELS, FACES)

    assert segments == (Segment('mina', '<expression>웃음 늦었네.'),)


def test_the_expression_is_stored_only_when_chosen():
    stored = segment_dicts((Segment('mina', '늦었네.', '웃음'), Segment(None, '바람.')))

    assert stored == [{'speaker': 'mina', 'text': '늦었네.', 'expression': '웃음'}, {'speaker': None, 'text': '바람.'}]
    assert segments_of(stored) == (Segment('mina', '늦었네.', '웃음'), Segment(None, '바람.'))


def test_carrying_on_a_cut_segment_keeps_its_expression():
    splitter = continuing_splitter(LABELS, (Segment('mina', '늦었', '웃음'),), FACES)

    splitter.feed('네. <expression>화남</expression>\n@mina: <expression>화남</expression>왜?')
    splitter.finish()

    # 이어 쓰는 줄은 표정을 찾지 않는다. 새 줄은 찾는다
    assert splitter.segments() == (
        Segment('mina', '늦었네. <expression>화남</expression>', '웃음'),
        Segment('mina', '왜?', '화남'),
    )
