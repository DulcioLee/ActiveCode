"""add duplicate_group_key to jobs and collector_runs table

Revision ID: add_phase1_fields
Revises: dd25d78af065
Create Date: 2026-03-16 14:00:00.000000

"""
from alembic import op
import sqlalchemy as sa

revision = 'add_phase1_fields'
down_revision = 'dd25d78af065'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('jobs', sa.Column('duplicate_group_key', sa.String(length=255), nullable=True))
    op.create_table(
        'collector_runs',
        sa.Column('id', sa.Integer, primary_key=True, index=True),
        sa.Column('source', sa.String(length=100), nullable=False, index=True),
        sa.Column('started_at', sa.DateTime, nullable=False),
        sa.Column('finished_at', sa.DateTime, nullable=True),
        sa.Column('status', sa.String(length=50), nullable=False),
        sa.Column('jobs_fetched', sa.Integer, nullable=True),
        sa.Column('jobs_inserted', sa.Integer, nullable=True),
        sa.Column('jobs_skipped', sa.Integer, nullable=True),
        sa.Column('error_message', sa.Text, nullable=True)
    )

def downgrade():
    op.drop_column('jobs', 'duplicate_group_key')
    op.drop_table('collector_runs')
