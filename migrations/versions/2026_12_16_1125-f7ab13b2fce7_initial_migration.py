"""Initial Migration

Revision ID: f7ab13b2fce7
Revises: 
Create Date: 2026-12-16 11:25:30.712915

"""
from typing import Sequence, Union

# noinspection PyPackageRequirements
from alembic import op
import sqlalchemy as sa


revision: str = 'f7ab13b2fce7'
down_revision: Union[str, Sequence[str], None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('users',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('email', sa.String(length=320), nullable=False),
    sa.Column('password_hash', sa.String(length=256), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("email <> ''", name=op.f('ck_users_email_not_empty')),
    sa.CheckConstraint("password_hash <> ''", name=op.f('ck_users_password_hash_not_empty')),
    sa.CheckConstraint('email = lower(btrim(email))', name=op.f('ck_users_email_normalized')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email'))
    )
    op.create_table('boards',
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('name', sa.String(length=64), nullable=True),
    sa.Column('token_hash', sa.LargeBinary(length=32), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('last_seen_at', sa.DateTime(timezone=True), nullable=True),
    sa.Column('pattern_updated_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint("name <> ''", name=op.f('ck_boards_name_not_empty')),
    sa.CheckConstraint('last_seen_at IS NULL OR last_seen_at >= created_at', name=op.f('ck_boards_seen_after_created')),
    sa.CheckConstraint('name = btrim(name)', name=op.f('ck_boards_name_trimmed')),
    sa.CheckConstraint('octet_length(token_hash) = 32', name=op.f('ck_boards_token_hash_length')),
    sa.CheckConstraint('pattern_updated_at IS NULL OR pattern_updated_at >= created_at', name=op.f('ck_boards_pattern_after_created')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_boards_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_boards')),
    sa.UniqueConstraint('token_hash', name=op.f('uq_boards_token_hash'))
    )
    op.create_index(op.f('ix_boards_user_id'), 'boards', ['user_id'], unique=False)
    op.create_table('refresh_tokens',
    sa.Column('token_hash', sa.LargeBinary(length=32), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('expires_at', sa.DateTime(timezone=True), nullable=False),
    sa.Column('used_at', sa.DateTime(timezone=True), nullable=True),
    sa.CheckConstraint('expires_at > created_at', name=op.f('ck_refresh_tokens_expires_after_created')),
    sa.CheckConstraint('octet_length(token_hash) = 32', name=op.f('ck_refresh_tokens_token_hash_length')),
    sa.CheckConstraint('used_at IS NULL OR used_at >= created_at', name=op.f('ck_refresh_tokens_used_after_created')),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_refresh_tokens_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('token_hash', name=op.f('pk_refresh_tokens'))
    )
    op.create_index(op.f('ix_refresh_tokens_user_id'), 'refresh_tokens', ['user_id'], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_refresh_tokens_user_id'), table_name='refresh_tokens')
    op.drop_table('refresh_tokens')
    op.drop_index(op.f('ix_boards_user_id'), table_name='boards')
    op.drop_table('boards')
    op.drop_table('users')
