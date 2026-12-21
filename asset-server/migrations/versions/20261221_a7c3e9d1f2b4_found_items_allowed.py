"""found items allowed

Revision ID: a7c3e9d1f2b4
Revises: fffaadd024cc
Create Date: 2026-12-21 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'a7c3e9d1f2b4'
down_revision: str | Sequence[str] | None = 'fffaadd024cc'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# story 의 즉흥 물건을 허용하는가(F27, 제작자가 정한다).
#   - worlds.found_items_allowed. 있던 것은 허용한다(true, 유저 결정의 기본 켬)
# 되돌리면 칸을 지운다. 이미 게시한 판의 문서에 적힌 값은 그대로다


def upgrade() -> None:
    op.add_column('worlds', sa.Column('found_items_allowed', sa.Boolean(), server_default=sa.true(), nullable=False))


def downgrade() -> None:
    op.drop_column('worlds', 'found_items_allowed')
