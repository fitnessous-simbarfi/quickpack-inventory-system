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

# revision identifiers, used by Alembic.
revision = 'd45cf6df2043'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Drop the redundant reel_number column
    with op.batch_alter_table('reel', schema=None) as batch_op:
        batch_op.drop_column('reel_number')
        batch_op.create_index('ix_reel_status',        ['status'])
        batch_op.create_index('ix_reel_vendor',        ['vendor_id'])
        batch_op.create_index('ix_reel_material_type', ['material_type_id'])
        batch_op.create_index('ix_reel_date_received', ['date_received'])
        batch_op.create_index('ix_reel_grade',         ['grade_id'])

    with op.batch_alter_table('reel_movement', schema=None) as batch_op:
        batch_op.create_index('ix_reel_movement_reel_id',       ['reel_id'])
        batch_op.create_index('ix_reel_movement_timestamp',     ['timestamp'])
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
