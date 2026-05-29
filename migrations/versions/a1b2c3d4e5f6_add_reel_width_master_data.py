"""add_reel_width_master_data

Revision ID: a1b2c3d4e5f6
Revises: 9f75938dc430
Create Date: 2026-05-29

Changes:
  - Create reel_width table for managing standard widths
  - Seed with the 31 widths previously hardcoded in REEL_WIDTHS constant
  - Also import any approved reel_width suggestions from pending_master_data
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect
from datetime import datetime, timezone

revision = 'a1b2c3d4e5f6'
down_revision = '9f75938dc430'
branch_labels = None
depends_on = None

SEED_WIDTHS = [
    780, 800, 820, 850, 900, 910, 950, 1000, 1015, 1050, 1070, 1100,
    1120, 1150, 1170, 1200, 1250, 1270, 1300, 1320, 1350, 1370, 1400,
    1450, 1500, 1800, 1850, 2000, 2330, 2450, 2500,
]


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)

    # Create the table only if it does not already exist
    if 'reel_width' not in inspector.get_table_names():
        op.create_table(
            'reel_width',
            sa.Column('id', sa.Integer, primary_key=True),
            sa.Column('width_mm', sa.Float, nullable=False, unique=True),
            sa.Column('is_active', sa.Boolean, nullable=False, server_default='1'),
            sa.Column('created_at', sa.DateTime, nullable=False,
                      server_default=sa.func.current_timestamp()),
            sa.Column('updated_at', sa.DateTime, nullable=False,
                      server_default=sa.func.current_timestamp()),
        )

    reel_width_table = sa.table(
        'reel_width',
        sa.column('width_mm', sa.Float),
        sa.column('is_active', sa.Boolean),
        sa.column('created_at', sa.DateTime),
        sa.column('updated_at', sa.DateTime),
    )

    now = datetime.now(timezone.utc).replace(tzinfo=None)

    # Collect widths to seed: standard list + any approved suggestions
    widths_to_seed = set(float(w) for w in SEED_WIDTHS)

    try:
        pending_md = sa.table(
            'pending_master_data',
            sa.column('data_type', sa.String),
            sa.column('status', sa.String),
            sa.column('name', sa.String),
        )
        approved = bind.execute(
            sa.select(pending_md.c.name).where(
                pending_md.c.data_type == 'reel_width',
                pending_md.c.status == 'approved',
            )
        ).fetchall()
        for row in approved:
            try:
                widths_to_seed.add(float(row[0]))
            except (ValueError, TypeError):
                pass
    except Exception:
        pass  # pending_master_data may not exist in all environments

    # Insert missing widths
    existing_rows = bind.execute(
        sa.select(reel_width_table.c.width_mm)
    ).fetchall()
    existing_mm = {row[0] for row in existing_rows}

    rows = [
        {'width_mm': mm, 'is_active': True, 'created_at': now, 'updated_at': now}
        for mm in sorted(widths_to_seed)
        if mm not in existing_mm
    ]
    if rows:
        op.bulk_insert(reel_width_table, rows)


def downgrade():
    op.drop_table('reel_width')
