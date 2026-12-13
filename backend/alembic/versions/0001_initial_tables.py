"""initial tables: channels, episodes, sources, jobs

Revision ID: 0001
Revises: 
Create Date: 2026-12-13 12:38:45.398587
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = '0001'
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table('channels',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('slug', sa.String(length=64), nullable=False),
    sa.Column('name', sa.String(length=200), nullable=False),
    sa.Column('color', sa.String(length=7), nullable=False),
    sa.Column('default_profile', sa.String(length=64), nullable=False),
    sa.Column('feed_title', sa.String(length=200), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_channels')),
    sa.UniqueConstraint('slug', name=op.f('uq_channels_slug'))
    )
    op.create_table('episodes',
    sa.Column('id', sa.String(length=80), nullable=False),
    sa.Column('channel_id', sa.Integer(), nullable=False),
    sa.Column('number', sa.Integer(), nullable=True),
    sa.Column('title', sa.String(length=300), nullable=True),
    sa.Column('status', sa.String(length=16), server_default='new', nullable=False),
    sa.Column('current_step', sa.SmallInteger(), nullable=True),
    sa.Column('profile', sa.String(length=64), nullable=False),
    sa.Column('cast', sa.String(length=32), server_default='duo', nullable=False),
    sa.Column('banter', sa.String(length=16), nullable=False),
    sa.Column('cold_open', sa.Boolean(), server_default='true', nullable=False),
    sa.Column('director_note', sa.Text(), nullable=True),
    sa.Column('signoff_by', sa.String(length=8), nullable=True),
    sa.Column('duration_s', sa.Float(), nullable=True),
    sa.Column('cost_chars', sa.Integer(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('finished_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('published_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('error', sa.Text(), nullable=True),
    sa.CheckConstraint("signoff_by IN ('nora', 'theo')", name=op.f('ck_episodes_signoff_by')),
    sa.CheckConstraint("status IN ('new', 'running', 'failed', 'finished', 'published')", name=op.f('ck_episodes_status')),
    sa.CheckConstraint('current_step BETWEEN 0 AND 8', name=op.f('ck_episodes_current_step')),
    sa.ForeignKeyConstraint(['channel_id'], ['channels.id'], name=op.f('fk_episodes_channel_id_channels'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_episodes')),
    sa.UniqueConstraint('channel_id', 'number', name='uq_episodes_channel_number')
    )
    op.create_index(op.f('ix_episodes_channel_id'), 'episodes', ['channel_id'], unique=False)
    op.create_index(op.f('ix_episodes_finished_at'), 'episodes', ['finished_at'], unique=False)
    op.create_table('jobs',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('episode_id', sa.String(length=80), nullable=False),
    sa.Column('start_step', sa.SmallInteger(), server_default='0', nullable=False),
    sa.Column('state', sa.String(length=16), server_default='queued', nullable=False),
    sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
    sa.Column('locked_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('log', sa.Text(), nullable=True),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("state IN ('queued', 'running', 'done', 'failed')", name=op.f('ck_jobs_state')),
    sa.CheckConstraint('start_step BETWEEN 0 AND 8', name=op.f('ck_jobs_start_step')),
    sa.ForeignKeyConstraint(['episode_id'], ['episodes.id'], name=op.f('fk_jobs_episode_id_episodes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_jobs'))
    )
    op.create_index(op.f('ix_jobs_episode_id'), 'jobs', ['episode_id'], unique=False)
    op.create_index('ix_jobs_state_created_at', 'jobs', ['state', 'created_at'], unique=False)
    op.create_table('sources',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('episode_id', sa.String(length=80), nullable=False),
    sa.Column('position', sa.Integer(), nullable=False),
    sa.Column('kind', sa.String(length=16), nullable=False),
    sa.Column('title', sa.String(length=500), nullable=True),
    sa.Column('authors', postgresql.JSONB(astext_type=sa.Text()), server_default='[]', nullable=False),
    sa.Column('year', sa.Integer(), nullable=True),
    sa.Column('url', sa.Text(), nullable=True),
    sa.Column('doi', sa.String(length=200), nullable=True),
    sa.Column('arxiv_id', sa.String(length=32), nullable=True),
    sa.Column('path', sa.Text(), nullable=True),
    sa.CheckConstraint("kind IN ('pdf', 'arxiv', 'text')", name=op.f('ck_sources_kind')),
    sa.ForeignKeyConstraint(['episode_id'], ['episodes.id'], name=op.f('fk_sources_episode_id_episodes'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_sources')),
    sa.UniqueConstraint('episode_id', 'position', name='uq_sources_episode_position')
    )
    op.create_index(op.f('ix_sources_episode_id'), 'sources', ['episode_id'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_sources_episode_id'), table_name='sources')
    op.drop_table('sources')
    op.drop_index('ix_jobs_state_created_at', table_name='jobs')
    op.drop_index(op.f('ix_jobs_episode_id'), table_name='jobs')
    op.drop_table('jobs')
    op.drop_index(op.f('ix_episodes_finished_at'), table_name='episodes')
    op.drop_index(op.f('ix_episodes_channel_id'), table_name='episodes')
    op.drop_table('episodes')
    op.drop_table('channels')
