"""coded images

Revision ID: c9e5a1f3b4d6
Revises: a7c3e9d1f2b4
Create Date: 2026-12-21 13:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = 'c9e5a1f3b4d6'
down_revision: str | Sequence[str] | None = 'a7c3e9d1f2b4'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 작품의 그림 목록(이미지 코드, F28, app/image_codes.py).
#   - characters.images, worlds.images: [{"code", "name", "description", "image_id", "mode"}]. 있던 것은 빈 목록이다
# 되돌리면 칸을 지운다. 이미 게시한 판의 문서에 적힌 목록은 그대로다


def upgrade() -> None:
    for table in ('characters', 'worlds'):
        op.add_column(
            table,
            sa.Column('images', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
        )


def downgrade() -> None:
    for table in ('worlds', 'characters'):
        op.drop_column(table, 'images')
