"""add designations table and link employees

Turns the free-text employees.designation into a proper designations table.
Existing data is kept: every distinct (designation text, department) pair
becomes a designation record, and each employee is linked to it.
The downgrade copies the titles back into a text column.

Revision ID: 0b94cf17c2a4
Revises: c548841c8b3f
Create Date: 2026-12-04 13:24:09.340519

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '0b94cf17c2a4'
down_revision: Union[str, Sequence[str], None] = 'c548841c8b3f'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. The new table
    op.create_table('designations',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('title', sa.String(length=100), nullable=False),
    sa.Column('department_id', sa.Integer(), nullable=False),
    sa.Column('level', sa.String(length=10), nullable=True),
    sa.Column('is_active', sa.Boolean(), server_default='1', nullable=False),
    sa.Column('created_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(), server_default=sa.text('now()'), nullable=False),
    sa.ForeignKeyConstraint(['department_id'], ['departments.id'], name=op.f('fk_designations_department_id_departments'), ondelete='RESTRICT'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_designations')),
    sa.UniqueConstraint('department_id', 'title', name='uq_designations_department_title')
    )
    op.create_index(op.f('ix_designations_department_id'), 'designations', ['department_id'], unique=False)

    # 2. Add the link column, empty for now
    op.add_column('employees', sa.Column('designation_id', sa.Integer(), nullable=True))

    # 3. Move the data: one designation per distinct (title, department) already in use,
    #    then point each employee at its designation
    op.execute("""
        INSERT INTO designations (title, department_id)
        SELECT DISTINCT TRIM(designation), department_id FROM employees
    """)
    op.execute("""
        UPDATE employees e
        JOIN designations d
          ON d.title = TRIM(e.designation) AND d.department_id = e.department_id
        SET e.designation_id = d.id
    """)

    # 4. Now every employee has one: make it required and add the constraints
    op.alter_column('employees', 'designation_id', existing_type=sa.Integer(), nullable=False)
    op.create_index(op.f('ix_employees_designation_id'), 'employees', ['designation_id'], unique=False)
    op.create_foreign_key(op.f('fk_employees_designation_id_designations'), 'employees', 'designations', ['designation_id'], ['id'], ondelete='RESTRICT')

    # 5. The old text column is no longer needed
    op.drop_column('employees', 'designation')


def downgrade() -> None:
    # Put the titles back into a text column before removing the table
    op.add_column('employees', sa.Column('designation', sa.String(length=100), nullable=True))
    op.execute("""
        UPDATE employees e
        JOIN designations d ON d.id = e.designation_id
        SET e.designation = d.title
    """)
    op.alter_column('employees', 'designation', existing_type=sa.String(length=100), nullable=False)

    op.drop_constraint(op.f('fk_employees_designation_id_designations'), 'employees', type_='foreignkey')
    op.drop_index(op.f('ix_employees_designation_id'), table_name='employees')
    op.drop_column('employees', 'designation_id')
    op.drop_index(op.f('ix_designations_department_id'), table_name='designations')
    op.drop_table('designations')
