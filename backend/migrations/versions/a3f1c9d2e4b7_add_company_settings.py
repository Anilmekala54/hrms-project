"""add company settings (working hours and attendance policy)

Creates ONE new table and fills its single row with the current .env values,
so attendance works exactly as before right after the upgrade.
No existing table or column is changed; nothing is deleted.

Revision ID: a3f1c9d2e4b7
Revises: 26c039d34d4a
Create Date: 2026-12-05 14:30:00

"""
from datetime import time
from decimal import Decimal
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from app.core.config import settings


# revision identifiers, used by Alembic.
revision: str = 'a3f1c9d2e4b7'
down_revision: Union[str, Sequence[str], None] = '26c039d34d4a'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    table = op.create_table('company_settings',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('work_day_start', sa.Time(), nullable=False),
    sa.Column('work_day_end', sa.Time(), nullable=False),
    sa.Column('late_grace_minutes', sa.Integer(), nullable=False),
    sa.Column('min_work_hours', sa.Numeric(precision=4, scale=2), nullable=False),
    sa.Column('weekly_off_days', sa.String(length=30), nullable=False),
    sa.Column('updated_by_id', sa.Integer(), nullable=True),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['updated_by_id'], ['users.id'], name=op.f('fk_company_settings_updated_by_id_users'), ondelete='SET NULL'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_company_settings'))
    )
    # Start from today's .env values, so nothing changes until Admin edits them
    op.bulk_insert(table, [{
        'id': 1,
        'work_day_start': time.fromisoformat(settings.work_day_start),
        'work_day_end': time.fromisoformat(settings.work_day_end),
        'late_grace_minutes': settings.late_grace_minutes,
        'min_work_hours': Decimal(str(settings.min_work_hours)),
        'weekly_off_days': settings.weekly_off_days,
    }])


def downgrade() -> None:
    """Downgrade schema. Removes only the new table; attendance falls back to the .env values."""
    op.drop_table('company_settings')
