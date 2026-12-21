"""found item

Revision ID: b8d4f0e2a3c5
Revises: 56176d19c40f
Create Date: 2026-12-21 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = 'b8d4f0e2a3c5'
down_revision: str | Sequence[str] | None = '56176d19c40f'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 모델이 제안한 즉흥 물건(F27, app/engine/found.py).
#   - messages.found_item: {"name", "note", "status"}. 있던 말은 제안이 없다(null)
# 되돌리면 칸을 지운다. 소지품에 넣은 즉흥 물건(상태의 items 의 found:이름)은 그대로 남는다


def upgrade() -> None:
    op.add_column('messages', sa.Column('found_item', postgresql.JSONB(astext_type=sa.Text()), nullable=True))


def downgrade() -> None:
    op.drop_column('messages', 'found_item')
