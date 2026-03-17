"""
Add fit_score, fit_level, fit_notes to tailored_resumes table
"""
from alembic import op
import sqlalchemy as sa

revision = 'phase2_fit_fields'
down_revision = 'add_phase1_fields'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('tailored_resumes', sa.Column('fit_score', sa.Integer(), nullable=True))
    op.add_column('tailored_resumes', sa.Column('fit_level', sa.String(length=20), nullable=True))
    op.add_column('tailored_resumes', sa.Column('fit_notes', sa.Text(), nullable=True))

def downgrade():
    op.drop_column('tailored_resumes', 'fit_score')
    op.drop_column('tailored_resumes', 'fit_level')
    op.drop_column('tailored_resumes', 'fit_notes')
