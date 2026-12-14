"""hardening_and_auth

Revision ID: 002_hardening_and_auth
Revises: 001_initial_schema
Create Date: 2026-11-13 16:55:00.000000

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision: str = '002_hardening_and_auth'
down_revision: Union[str, Sequence[str], None] = '001_initial_schema'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. users: add hashed_password and is_active, unique constraints & indexes
    op.add_column('users', sa.Column('hashed_password', sa.String(length=255), nullable=False, server_default=''))
    op.add_column('users', sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.text('1')))
    op.create_index(op.f('ix_users_phone'), 'users', ['phone'], unique=True)
    op.drop_index('ix_users_telegram_chat_id', table_name='users')
    op.create_index(op.f('ix_users_telegram_chat_id'), 'users', ['telegram_chat_id'], unique=True)
    op.create_index(op.f('ix_users_role'), 'users', ['role'], unique=False)
    op.create_index(op.f('ix_users_is_active'), 'users', ['is_active'], unique=False)

    # 2. farmer_profiles: index on district
    op.create_index(op.f('ix_farmer_profiles_district'), 'farmer_profiles', ['district'], unique=False)

    # 3. driver_profiles: unique on licence_ref, index on status
    op.create_index(op.f('ix_driver_profiles_licence_ref'), 'driver_profiles', ['licence_ref'], unique=True)
    op.create_index(op.f('ix_driver_profiles_status'), 'driver_profiles', ['status'], unique=False)

    # 4. vehicles: index on status
    op.create_index(op.f('ix_vehicles_status'), 'vehicles', ['status'], unique=False)

    # 5. driver_trips: index on depart_at and status
    op.create_index(op.f('ix_driver_trips_depart_at'), 'driver_trips', ['depart_at'], unique=False)
    op.create_index(op.f('ix_driver_trips_status'), 'driver_trips', ['status'], unique=False)

    # 6. cargo_orders: index on deadline and status
    op.create_index(op.f('ix_cargo_orders_deadline'), 'cargo_orders', ['deadline'], unique=False)
    op.create_index(op.f('ix_cargo_orders_status'), 'cargo_orders', ['status'], unique=False)

    # 7. matches: alter estimated_price_lkr to Numeric(10, 2), index rank & eligible
    op.alter_column('matches', 'estimated_price_lkr',
                    existing_type=sa.Float(),
                    type_=sa.Numeric(precision=10, scale=2),
                    existing_nullable=False)
    op.create_index(op.f('ix_matches_rank'), 'matches', ['rank'], unique=False)
    op.create_index(op.f('ix_matches_eligible'), 'matches', ['eligible'], unique=False)

    # 8. offers: alter offered_price_lkr to Numeric(10, 2), index status
    op.alter_column('offers', 'offered_price_lkr',
                    existing_type=sa.Float(),
                    type_=sa.Numeric(precision=10, scale=2),
                    existing_nullable=False)
    op.create_index(op.f('ix_offers_status'), 'offers', ['status'], unique=False)

    # 9. bookings: alter quoted_price_lkr to Numeric(10, 2), index status
    op.alter_column('bookings', 'quoted_price_lkr',
                    existing_type=sa.Float(),
                    type_=sa.Numeric(precision=10, scale=2),
                    existing_nullable=False)
    op.create_index(op.f('ix_bookings_status'), 'bookings', ['status'], unique=False)

    # 10. trip_events: index event_type and created_at
    op.create_index(op.f('ix_trip_events_event_type'), 'trip_events', ['event_type'], unique=False)
    op.create_index(op.f('ix_trip_events_created_at'), 'trip_events', ['created_at'], unique=False)

    # 11. audit_events: index created_at
    op.create_index(op.f('ix_audit_events_created_at'), 'audit_events', ['created_at'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_audit_events_created_at'), table_name='audit_events')
    op.drop_index(op.f('ix_trip_events_created_at'), table_name='trip_events')
    op.drop_index(op.f('ix_trip_events_event_type'), table_name='trip_events')

    op.drop_index(op.f('ix_bookings_status'), table_name='bookings')
    op.alter_column('bookings', 'quoted_price_lkr',
                    existing_type=sa.Numeric(precision=10, scale=2),
                    type_=sa.Float(),
                    existing_nullable=False)

    op.drop_index(op.f('ix_offers_status'), table_name='offers')
    op.alter_column('offers', 'offered_price_lkr',
                    existing_type=sa.Numeric(precision=10, scale=2),
                    type_=sa.Float(),
                    existing_nullable=False)

    op.drop_index(op.f('ix_matches_eligible'), table_name='matches')
    op.drop_index(op.f('ix_matches_rank'), table_name='matches')
    op.alter_column('matches', 'estimated_price_lkr',
                    existing_type=sa.Numeric(precision=10, scale=2),
                    type_=sa.Float(),
                    existing_nullable=False)

    op.drop_index(op.f('ix_cargo_orders_status'), table_name='cargo_orders')
    op.drop_index(op.f('ix_cargo_orders_deadline'), table_name='cargo_orders')

    op.drop_index(op.f('ix_driver_trips_status'), table_name='driver_trips')
    op.drop_index(op.f('ix_driver_trips_depart_at'), table_name='driver_trips')

    op.drop_index(op.f('ix_vehicles_status'), table_name='vehicles')

    op.drop_index(op.f('ix_driver_profiles_status'), table_name='driver_profiles')
    op.drop_index(op.f('ix_driver_profiles_licence_ref'), table_name='driver_profiles')

    op.drop_index(op.f('ix_farmer_profiles_district'), table_name='farmer_profiles')

    op.drop_index(op.f('ix_users_is_active'), table_name='users')
    op.drop_index(op.f('ix_users_role'), table_name='users')
    op.drop_index(op.f('ix_users_telegram_chat_id'), table_name='users')
    op.create_index('ix_users_telegram_chat_id', 'users', ['telegram_chat_id'], unique=False)
    op.drop_index(op.f('ix_users_phone'), table_name='users')
    op.drop_column('users', 'is_active')
    op.drop_column('users', 'hashed_password')

