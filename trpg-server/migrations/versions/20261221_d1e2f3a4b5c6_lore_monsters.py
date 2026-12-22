"""lore monsters

Revision ID: d1e2f3a4b5c6
Revises: 1cd15fd4de77
Create Date: 2026-12-21 12:00:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'd1e2f3a4b5c6'
down_revision: str | Sequence[str] | None = '1cd15fd4de77'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

# 몬스터 도감을 로어북에 합친다(F9). 몬스터는 로어북의 몬스터 항목(kind = 'monster')이 된다.
#   - 도감 하나는 같은 id 의 로어북 하나가 된다(assets 의 type 을 lorebook 으로 바꾸고 lorebooks 에 행을 넣는다).
#   - 몬스터 하나는 같은 id 의 항목 하나가 된다. 시나리오의 몬스터 시트, 조우, 무작위 조우, 퀘스트 조건이 가리키는
#     id 가 그대로 맞는다. 타입은 monster_kind, 네임드는 unique 로 옮긴다. 키워드와 지목할 이름은 비어 있다.
#   - 시나리오에 붙인 도감은 붙인 로어북이 된다. 그래서 시나리오 하나의 로어북이 상한(10)을 넘을 수 있다.
#     그 시나리오는 다음에 로어북 목록을 고칠 때 상한 안으로 줄여야 한다(API 가 막는다). 있던 판은 그대로다.
#   - 판(scenario_versions)은 고치지 않는다. 판의 몬스터는 이미 시트와 합쳐 굳혀 두었다(MonsterSnapshot).
# Alembic 은 CHECK 의 변경을 알아채지 못한다. CHECK 와 데이터를 옮기는 부분은 손으로 적었다

KINDS_BEFORE = "kind IN ('person', 'place', 'item', 'faction', 'species', 'legend', 'event', 'other')"
KINDS_AFTER = "kind IN ('person', 'place', 'item', 'faction', 'species', 'legend', 'event', 'monster', 'other')"
TYPES_BEFORE = "type IN ('world', 'rulebook', 'scenario', 'lorebook', 'bestiary', 'campaign')"
TYPES_AFTER = "type IN ('world', 'rulebook', 'scenario', 'lorebook', 'campaign')"
MONSTER_KINDS = "monster_kind IS NULL OR monster_kind IN ('humanoid', 'beast', 'undead', 'construct', 'other')"
MONSTER_FIELDS_PAIRED = "(kind = 'monster') = (monster_kind IS NOT NULL) AND (kind = 'monster' OR NOT \"unique\")"


def add_monster_columns() -> None:
    """항목에 몬스터의 칸(타입, 네임드)과 몬스터 종류를 더한다."""
    op.add_column('lore_entries', sa.Column('monster_kind', sa.String(length=20), nullable=True))
    op.add_column('lore_entries', sa.Column('unique', sa.Boolean(), server_default=sa.text('false'), nullable=False))
    op.drop_constraint(op.f('ck_lore_entries_kind_allowed'), 'lore_entries', type_='check')
    op.create_check_constraint(op.f('ck_lore_entries_kind_allowed'), 'lore_entries', KINDS_AFTER)
    op.create_check_constraint(op.f('ck_lore_entries_monster_kind_allowed'), 'lore_entries', MONSTER_KINDS)
    op.create_check_constraint(op.f('ck_lore_entries_monster_fields_paired'), 'lore_entries', MONSTER_FIELDS_PAIRED)


def move_bestiaries() -> None:
    """도감을 같은 id 의 로어북으로, 몬스터를 같은 id 의 몬스터 항목으로, 시나리오의 도감을 로어북으로 옮긴다."""
    op.execute('INSERT INTO lorebooks (asset_id) SELECT asset_id FROM bestiaries')
    op.execute(
        'INSERT INTO lore_entries (id, lorebook_id, name, keywords, content, kind, true_names, monster_kind, "unique", '
        'copied_source, copied_key, created_at, updated_at) '
        "SELECT id, bestiary_id, name, '{}', content, 'monster', '{}', kind, \"unique\", "
        'copied_source, copied_key, created_at, updated_at FROM monsters'
    )
    op.execute(
        'INSERT INTO scenario_lorebooks (scenario_id, lorebook_id) '
        'SELECT scenario_id, bestiary_id FROM scenario_bestiaries ON CONFLICT DO NOTHING'
    )
    op.execute("UPDATE assets SET type = 'lorebook' WHERE type = 'bestiary'")


def drop_bestiaries() -> None:
    """도감의 테이블들을 지우고 자산의 종류에서 도감을 뺀다."""
    op.drop_index(op.f('ix_scenario_bestiaries_bestiary_id'), table_name='scenario_bestiaries')
    op.drop_table('scenario_bestiaries')
    op.drop_index(op.f('ix_monsters_bestiary_id'), table_name='monsters')
    op.drop_table('monsters')
    op.drop_table('bestiaries')
    op.drop_constraint(op.f('ck_assets_type_allowed'), 'assets', type_='check')
    op.create_check_constraint(op.f('ck_assets_type_allowed'), 'assets', TYPES_AFTER)


def upgrade() -> None:
    add_monster_columns()
    move_bestiaries()
    drop_bestiaries()


def create_bestiaries() -> None:
    """도감의 테이블들을 다시 만든다(기준선과 같은 모양)."""
    op.drop_constraint(op.f('ck_assets_type_allowed'), 'assets', type_='check')
    op.create_check_constraint(op.f('ck_assets_type_allowed'), 'assets', TYPES_BEFORE)
    op.create_table(
        'bestiaries',
        sa.Column('asset_id', sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ['asset_id'], ['assets.id'], name=op.f('fk_bestiaries_asset_id_assets'), ondelete='CASCADE'
        ),
        sa.PrimaryKeyConstraint('asset_id', name=op.f('pk_bestiaries')),
    )
    op.create_table(
        'monsters',
        sa.Column('id', sa.Uuid(), nullable=False),
        sa.Column('bestiary_id', sa.Uuid(), nullable=False),
        sa.Column('name', sa.String(length=50), nullable=False),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('kind', sa.String(length=20), nullable=False),
        sa.Column('unique', sa.Boolean(), server_default=sa.text('false'), nullable=False),
        sa.Column('copied_source', sa.String(length=20), nullable=True),
        sa.Column('copied_key', sa.String(length=100), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
        sa.CheckConstraint(
            "kind IN ('humanoid', 'beast', 'undead', 'construct', 'other')", name=op.f('ck_monsters_kind_allowed')
        ),
        sa.CheckConstraint(
            '(copied_source IS NULL) = (copied_key IS NULL)', name=op.f('ck_monsters_copied_from_paired')
        ),
        sa.CheckConstraint('char_length(content) <= 500', name=op.f('ck_monsters_content_length')),
        sa.ForeignKeyConstraint(
            ['bestiary_id'],
            ['bestiaries.asset_id'],
            name=op.f('fk_monsters_bestiary_id_bestiaries'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('id', name=op.f('pk_monsters')),
    )
    op.create_index(op.f('ix_monsters_bestiary_id'), 'monsters', ['bestiary_id'], unique=False)
    op.create_table(
        'scenario_bestiaries',
        sa.Column('scenario_id', sa.Uuid(), nullable=False),
        sa.Column('bestiary_id', sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ['bestiary_id'],
            ['bestiaries.asset_id'],
            name=op.f('fk_scenario_bestiaries_bestiary_id_bestiaries'),
            ondelete='RESTRICT',
        ),
        sa.ForeignKeyConstraint(
            ['scenario_id'],
            ['scenarios.asset_id'],
            name=op.f('fk_scenario_bestiaries_scenario_id_scenarios'),
            ondelete='CASCADE',
        ),
        sa.PrimaryKeyConstraint('scenario_id', 'bestiary_id', name=op.f('pk_scenario_bestiaries')),
    )
    op.create_index(op.f('ix_scenario_bestiaries_bestiary_id'), 'scenario_bestiaries', ['bestiary_id'], unique=False)


def move_back_monster_books() -> None:
    """
    몬스터 항목만 든 로어북을 도감으로 되돌린다. 다른 항목과 섞인 몬스터 항목은 지운다(되돌릴 곳이 없다).

    되돌리기는 개발용 DB 를 고칠 때 쓴다. 도감과 로어북을 다시 가를 수 없어 이렇게만 한다.
    """
    monster_books = "SELECT lorebook_id FROM lore_entries GROUP BY lorebook_id HAVING bool_and(kind = 'monster')"
    op.execute(f'INSERT INTO bestiaries (asset_id) SELECT lorebook_id FROM ({monster_books}) AS books')
    op.execute(
        'INSERT INTO monsters (id, bestiary_id, name, content, kind, "unique", copied_source, copied_key, '
        'created_at, updated_at) '
        'SELECT id, lorebook_id, left(name, 50), content, monster_kind, "unique", copied_source, copied_key, '
        'created_at, updated_at FROM lore_entries WHERE lorebook_id IN (SELECT asset_id FROM bestiaries)'
    )
    op.execute(
        'INSERT INTO scenario_bestiaries (scenario_id, bestiary_id) '
        'SELECT scenario_id, lorebook_id FROM scenario_lorebooks WHERE lorebook_id IN (SELECT asset_id FROM bestiaries)'
    )
    op.execute('DELETE FROM scenario_lorebooks WHERE lorebook_id IN (SELECT asset_id FROM bestiaries)')
    op.execute("DELETE FROM lore_entries WHERE kind = 'monster'")
    op.execute('DELETE FROM lorebooks WHERE asset_id IN (SELECT asset_id FROM bestiaries)')
    op.execute("UPDATE assets SET type = 'bestiary' WHERE id IN (SELECT asset_id FROM bestiaries)")


def drop_monster_columns() -> None:
    """항목의 몬스터 칸과 몬스터 종류를 뺀다."""
    op.drop_constraint(op.f('ck_lore_entries_monster_fields_paired'), 'lore_entries', type_='check')
    op.drop_constraint(op.f('ck_lore_entries_monster_kind_allowed'), 'lore_entries', type_='check')
    op.drop_constraint(op.f('ck_lore_entries_kind_allowed'), 'lore_entries', type_='check')
    op.create_check_constraint(op.f('ck_lore_entries_kind_allowed'), 'lore_entries', KINDS_BEFORE)
    op.drop_column('lore_entries', 'unique')
    op.drop_column('lore_entries', 'monster_kind')


def downgrade() -> None:
    create_bestiaries()
    move_back_monster_books()
    drop_monster_columns()
