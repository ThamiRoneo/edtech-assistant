"""add topic_prerequisites (Gap 2 prerequisite graph)

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-11

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


# revision identifiers, used by Alembic.
revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        'topic_prerequisites',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('topic_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('prerequisite_topic_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=True),
        sa.CheckConstraint('topic_id != prerequisite_topic_id', name='ck_topic_prerequisite_not_self'),
        sa.ForeignKeyConstraint(['topic_id'], ['topics.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['prerequisite_topic_id'], ['topics.id'], ondelete='CASCADE'),
        sa.PrimaryKeyConstraint('id'),
        sa.UniqueConstraint('topic_id', 'prerequisite_topic_id', name='uq_topic_prerequisite_pair'),
    )
    op.create_index('idx_topic_prereq_topic', 'topic_prerequisites', ['topic_id'])
    op.create_index('idx_topic_prereq_prerequisite', 'topic_prerequisites', ['prerequisite_topic_id'])


def downgrade() -> None:
    op.drop_index('idx_topic_prereq_prerequisite', table_name='topic_prerequisites')
    op.drop_index('idx_topic_prereq_topic', table_name='topic_prerequisites')
    op.drop_table('topic_prerequisites')
