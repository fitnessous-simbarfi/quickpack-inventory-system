"""add_indexes_drop_reel_number

Revision ID: d45cf6df2043
Revises:
Create Date: 2026-05-28

Changes:
  - Drop redundant reel.reel_number column (duplicate of reel_id_number)
  - Add indexes on reel: status, vendor_id, material_type_id, date_received, grade_id
  - Add indexes on reel_movement: reel_id, timestamp, movement_type
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

# revision identifiers, used by Alembic.
revision = 'd45cf6df2043'
down_revision = None
branch_labels = None
depends_on = None


def _existing_indexes(inspector, table):
    return {idx['name'] for idx in inspector.get_indexes(table)}


def upgrade():
    bind = op.get_bind()
    inspector = inspect(bind)
    reel_columns = [c['name'] for c in inspector.get_columns('reel')]
    reel_indexes = _existing_indexes(inspector, 'reel')
    rm_indexes = _existing_indexes(inspector, 'reel_movement')

    with op.batch_alter_table('reel', schema=None) as batch_op:
        if 'reel_number' in reel_columns:
            batch_op.drop_column('reel_number')
        if 'ix_reel_status' not in reel_indexes:
            batch_op.create_index('ix_reel_status',        ['status'])
        if 'ix_reel_vendor' not in reel_indexes:
            batch_op.create_index('ix_reel_vendor',        ['vendor_id'])
        if 'ix_reel_material_type' not in reel_indexes:
            batch_op.create_index('ix_reel_material_type', ['material_type_id'])
        if 'ix_reel_date_received' not in reel_indexes:
            batch_op.create_index('ix_reel_date_received', ['date_received'])
        if 'ix_reel_grade' not in reel_indexes:
            batch_op.create_index('ix_reel_grade',         ['grade_id'])

    with op.batch_alter_table('reel_movement', schema=None) as batch_op:
        if 'ix_reel_movement_reel_id' not in rm_indexes:
            batch_op.create_index('ix_reel_movement_reel_id',       ['reel_id'])
        if 'ix_reel_movement_timestamp' not in rm_indexes:
            batch_op.create_index('ix_reel_movement_timestamp',     ['timestamp'])
        if 'ix_reel_movement_movement_type' not in rm_indexes:
            batch_op.create_index('ix_reel_movement_movement_type', ['movement_type'])


def downgrade():
    with op.batch_alter_table('reel_movement', schema=None) as batch_op:
        batch_op.drop_index('ix_reel_movement_movement_type')
        batch_op.drop_index('ix_reel_movement_timestamp')
        batch_op.drop_index('ix_reel_movement_reel_id')

    with op.batch_alter_table('reel', schema=None) as batch_op:
        batch_op.drop_index('ix_reel_grade')
        batch_op.drop_index('ix_reel_date_received')
        batch_op.drop_index('ix_reel_material_type')
        batch_op.drop_index('ix_reel_vendor')
        batch_op.drop_index('ix_reel_status')
        batch_op.add_column(sa.Column('reel_number', sa.String(100), nullable=True))
