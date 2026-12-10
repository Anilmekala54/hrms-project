"""add account security: token version, email links, rate limits

Additive only. Nothing existing is changed or deleted:
- users.token_version (new column, 0 for everyone, so current sign-ins keep working)
- account_tokens   (new table: password reset and email change links, hashed)
- rate_limit_hits  (new table: counted sign-in / recovery attempts)

Revision ID: b7e2d4f1a9c3
Revises: a3f1c9d2e4b7
Create Date: 2026-12-10 11:00:00

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'b7e2d4f1a9c3'
down_revision: Union[str, Sequence[str], None] = 'a3f1c9d2e4b7'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.add_column('users', sa.Column('token_version', sa.Integer(), server_default='0', nullable=False))

    op.create_table('account_tokens',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('user_id', sa.Integer(), nullable=False),
    sa.Column('purpose', sa.Enum('password_reset', 'email_change', name='token_purpose'), nullable=False),
    sa.Column('token_hash', sa.CHAR(length=64), nullable=False),
    sa.Column('new_email', sa.String(length=255), nullable=True),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.Column('expires_at', sa.DateTime(), nullable=False),
    sa.Column('used_at', sa.DateTime(), nullable=True),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_account_tokens_user_id_users'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_account_tokens')),
    sa.UniqueConstraint('token_hash', name=op.f('uq_account_tokens_token_hash'))
    )
    op.create_index('ix_account_tokens_user_purpose', 'account_tokens', ['user_id', 'purpose'], unique=False)
    op.create_index(op.f('ix_account_tokens_expires_at'), 'account_tokens', ['expires_at'], unique=False)

    op.create_table('rate_limit_hits',
    sa.Column('id', sa.BigInteger(), nullable=False),
    sa.Column('bucket', sa.CHAR(length=64), nullable=False),
    sa.Column('created_at', sa.DateTime(), nullable=False),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_rate_limit_hits'))
    )
    op.create_index('ix_rate_limit_hits_bucket_created', 'rate_limit_hits', ['bucket', 'created_at'], unique=False)
    op.create_index(op.f('ix_rate_limit_hits_created_at'), 'rate_limit_hits', ['created_at'], unique=False)


def downgrade() -> None:
    """Downgrade schema. Removes only what upgrade() added (a table's indexes go with it)."""
    op.drop_table('rate_limit_hits')
    op.drop_table('account_tokens')
    op.drop_column('users', 'token_version')
