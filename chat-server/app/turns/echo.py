# chat-server/app/turns/echo.py

"""
답의 맨 앞에 모델이 흉내 낸 행동 표시를 뗀다(F29). DB 도 모델도 모른다.

사람의 행동 말은 모델에 보낼 때 앞에 [행동] 을 붙인다(prompt.py 의 ACTION_PREFIX). 어떤 모델은 이것을 보고
자기 답의 맨 앞에도 "[행동] …" 을 쓴다(로컬 모델 시험, 2026-12-20). 사람에게는 서버의 표시가 그대로 보인다.
프롬프트에서 쓰지 말라고 하지만(RULES), 모델이 어기면 여기서 뗀다.

  - 표시만 뗀다. 그 줄의 나머지는 남긴다. 캐릭터의 행동일 수도 있어 글을 잃지 않게 한다
  - 맨 앞(앞의 빈칸은 빼고)만 본다. 답 가운데의 [행동] 은 그대로 둔다
  - 흘려 받을 때는 표시인지 알 때까지 몇 글자를 붙잡는다. 표시가 아니면 바로 내보낸다
  - 표시 바로 뒤의 빈칸과 줄바꿈은 본문이 시작할 때까지 뗀다
이어서 출력에는 쓰지 않는다(끊긴 답의 가운데부터 잇는다).
"""

from dataclasses import dataclass

from app.turns.prompt import ACTION_PREFIX


@dataclass
class EchoHead:
    """흘려 받는 글의 맨 앞에서 행동 표시를 뗀다. 정하기 전에는 받은 글을 붙잡고, 정한 뒤에는 그대로 내보낸다."""

    held: str = ''
    decided: bool = False
    trimming: bool = False

    def feed(self, piece: str) -> str:
        """조각 하나를 받는다. 지금 내보낼 본문(비어 있을 수 있다)."""
        if self.decided:
            return self.trim(piece)
        self.held += piece
        start = self.held.lstrip()
        if not start or ACTION_PREFIX.startswith(start):
            return ''
        self.decided = True
        if not start.startswith(ACTION_PREFIX):
            return self.give_up()
        self.held = ''
        self.trimming = True
        return self.trim(start[len(ACTION_PREFIX) :])

    def trim(self, piece: str) -> str:
        """표시 뒤의 빈칸을 본문이 시작할 때까지 뗀다."""
        if not self.trimming:
            return piece
        text = piece.lstrip()
        self.trimming = not text
        return text

    def release(self) -> str:
        """끝났다. 아직 정하지 않았으면 붙잡은 글을 그대로 내보낸다(표시만 있는 답이면 표시를 뗀다)."""
        if self.decided:
            return ''
        self.decided = True
        return '' if self.held.strip() == ACTION_PREFIX else self.give_up()

    def give_up(self) -> str:
        """표시가 없다. 붙잡은 글을 그대로 내보낸다."""
        text, self.held = self.held, ''
        return text


def strip_echo(text: str) -> str:
    """다 받은 글에서 맨 앞의 행동 표시를 뗀다. 흘려 받을 때와 같은 규칙이다."""
    head = EchoHead()
    return head.feed(text) + head.release()
