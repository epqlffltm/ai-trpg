# story-server/app/turns/found_items.py

"""
즉흥 물건의 [넣기]·[두기]와 버리기(F27, app/engine/found.py). 모델을 부르지 않고 청구하지 않는다.

  - [넣기]·[두기]는 모델이 제안한 답(found_item 이 offered)에서만 한다. 그 답이 지금 가지의 끝이어야 한다
    (뒤에 말이 붙었으면 상태가 그 뒤로 흘렀다). [넣기]면 그때 다시 검사하고(자리, 허용, 이름) 그 답에 상태를 붙인다
  - 버리기는 지금 가지의 끝의 상태에서 즉흥 물건 하나를 뺀다. 끝의 말에 상태를 붙인다(이미 있으면 바꾼다)
  - 답을 쓰는 중이면 ConversationBusyError. 세션의 행을 잠가 차례를 잡으려는 말과 겹치지 않는다
"""

import uuid
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.conversations import repository as conversations
from app.conversations.models import Conversation, ImportedWorld, Message, Role
from app.conversations.schemas import FoundItemStatus, StateOut
from app.conversations.service import (
    GENERATION_STALE,
    ConversationBusyError,
    MessageNotFoundError,
    allowed_ratings,
    get_conversation,
)
from app.conversations.views import affection_shown, met_on
from app.core.dependencies import Viewer
from app.engine import found
from app.engine.state import StoryState
from app.engine.world import World, read_world
from app.turns.briefing import read_briefing
from app.turns.states import state_on_path, state_to_json, state_view

NOT_OFFERED = 'found_not_offered'
NOT_LATEST = 'not_latest'


class FoundItemError(Exception):
    """즉흥 물건을 넣거나 두거나 버릴 수 없다. code 가 까닭이다(409 또는 422)."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


@dataclass(frozen=True)
class FoundDecision:
    """[넣기]·[두기]의 결과. 그 답의 제안(바뀐 상태)과 가지의 끝의 상태."""

    found_item: dict
    state: StateOut


async def require_idle(conversation: Conversation, now: datetime) -> None:
    """답을 쓰는 중이면 ConversationBusyError. 쥔 지 오래된 차례는 놓인 것으로 본다."""
    since = conversation.generating_since
    if since is not None and since >= now - GENERATION_STALE:
        raise ConversationBusyError


async def leaf_state(
    session: AsyncSession, conversation: Conversation, world: World
) -> tuple[list[Message], StoryState]:
    """지금 가지의 말들과 끝의 상태."""
    path = await conversations.active_path(session, conversation.active_leaf_id)
    states = await conversations.states_on(session, [message.id for message in path])
    return path, state_on_path(world, states, frozenset(conversation.cleared_endings or ()))


def view_of(imported: ImportedWorld, world: World, path: list[Message], state: StoryState) -> StateOut:
    """
    응답의 상태. 장면의 인물은 가지의 마지막 답의 것이고, 호감도는 가지에서 만난 인물 가운데 보이는 인물 것이다
    (app/turns/service.py 의 shown_in_turn 과 같다).
    """
    answers = [message for message in path if message.role == Role.ASSISTANT]
    cast = tuple(answers[-1].cast or ()) if answers else ()
    met = met_on(message.cast or () for message in answers)
    return state_view(world, state, cast, affection_shown(imported.document, met))


def require_offer(message: Message, conversation: Conversation) -> dict:
    """제안이 남은 답이고 가지의 끝이어야 한다. 아니면 FoundItemError."""
    offer = message.found_item
    if message.role != Role.ASSISTANT or not offer or offer.get('status') != FoundItemStatus.OFFERED:
        raise FoundItemError(NOT_OFFERED)
    if conversation.active_leaf_id != message.id:
        raise FoundItemError(NOT_LATEST)
    return offer


def taken_state(imported: ImportedWorld, world: World, state: StoryState, name: str) -> StoryState:
    """넣은 뒤의 상태. 다시 검사한다(그 사이에 자리가 찼거나 판이 바뀌었을 수 있다)."""
    briefing = read_briefing(imported.document)
    try:
        cleaned = found.check_found(world, state, name, briefing.world_items())
    except found.FoundRefused as refused:
        raise FoundItemError(refused.reason.value) from refused
    return found.add_found(state, cleaned)


async def decide_found(
    session: AsyncSession, viewer: Viewer, message_id: uuid.UUID, take: bool, now: datetime
) -> FoundDecision:
    """
    답의 즉흥 물건을 넣거나(take) 둔다. 말이 없으면 MessageNotFoundError, 제안이 없거나 이미 골랐으면
    FoundItemError(found_not_offered), 가지의 끝이 아니면 FoundItemError(not_latest),
    넣을 수 없으면 FoundItemError(found.FoundRefusal 의 값). 아무것도 저장하지 않는다.
    """
    message = await conversations.find_visible_message(
        session, viewer.claims.user_id, allowed_ratings(viewer.claims), message_id
    )
    if message is None:
        raise MessageNotFoundError
    await conversations.lock_conversation(session, message.conversation_id)
    conversation, imported = await get_conversation(session, viewer, message.conversation_id)
    await session.refresh(conversation)
    await require_idle(conversation, now)
    offer = require_offer(message, conversation)
    world = read_world(imported.document)
    path, state = await leaf_state(session, conversation, world)
    if take:
        state = taken_state(imported, world, state, offer['name'])
        await conversations.put_state(session, message.id, state_to_json(state))
    decided = {**offer, 'status': (FoundItemStatus.TAKEN if take else FoundItemStatus.LEFT).value}
    message.found_item = decided
    await session.commit()
    return FoundDecision(found_item=decided, state=view_of(imported, world, path, state))


async def drop_found_item(
    session: AsyncSession, viewer: Viewer, conversation_id: uuid.UUID, item: str, now: datetime
) -> StateOut:
    """
    가지의 끝의 상태에서 즉흥 물건 하나를 버린다. 세션이 없으면 ConversationNotFoundError, 답을 쓰는 중이면
    ConversationBusyError, 즉흥 물건이 아니거나 없으면 FoundItemError(not_held), 말이 하나도 없으면 같은 까닭이다.
    """
    return await change_leaf_state(session, viewer, conversation_id, now, lambda state: found.drop_found(state, item))


async def picture_found_item(
    session: AsyncSession,
    viewer: Viewer,
    conversation_id: uuid.UUID,
    item: str,
    image_id: uuid.UUID | None,
    now: datetime,
) -> StateOut:
    """
    가지의 끝의 즉흥 물건에 사용자가 올린 그림을 붙이거나 뗀다(F28-b). 실패는 drop_found_item 과 같다.
    """
    image = str(image_id) if image_id is not None else None
    return await change_leaf_state(
        session, viewer, conversation_id, now, lambda state: found.picture_found(state, item, image)
    )


async def change_leaf_state(
    session: AsyncSession,
    viewer: Viewer,
    conversation_id: uuid.UUID,
    now: datetime,
    change: Callable[[StoryState], StoryState],
) -> StateOut:
    """가지의 끝의 상태를 change 로 바꿔 끝의 말에 붙인다. 바꿀 수 없으면 FoundItemError."""
    await conversations.lock_conversation(session, conversation_id)
    conversation, imported = await get_conversation(session, viewer, conversation_id)
    await session.refresh(conversation)
    await require_idle(conversation, now)
    world = read_world(imported.document)
    path, state = await leaf_state(session, conversation, world)
    if not path:
        raise FoundItemError(found.FoundRefusal.NOT_HELD.value)
    try:
        state = change(state)
    except found.FoundRefused as refused:
        raise FoundItemError(refused.reason.value) from refused
    leaf = path[-1]
    await conversations.put_state(session, leaf.id, state_to_json(state))
    await session.commit()
    return view_of(imported, world, path, state)
