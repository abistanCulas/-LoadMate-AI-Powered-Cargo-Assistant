"""phase2_fields

Revision ID: 003_phase2_fields
Revises: 002_hardening_and_auth
Create Date: 2026-11-13 17:10:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '003_phase2_fields'
down_revision: Union[str, Sequence[str], None] = '002_hardening_and_auth'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Add expires_at and pricing_breakdown_json to offers
    op.add_column('offers', sa.Column('pricing_breakdown_json', sa.JSON(), nullable=True))
    op.add_column('offers', sa.Column('expires_at', sa.DateTime(timezone=True), nullable=True))
    op.create_index(op.f('ix_offers_expires_at'), 'offers', ['expires_at'], unique=False)

    # 2. Add pricing_breakdown_json to bookings
    op.add_column('bookings', sa.Column('pricing_breakdown_json', sa.JSON(), nullable=True))


def downgrade() -> None:
    op.drop_column('bookings', 'pricing_breakdown_json')
    op.drop_index(op.f('ix_offers_expires_at'), table_name='offers')
    op.drop_column('offers', 'expires_at')
    op.drop_column('offers', 'pricing_breakdown_json')

