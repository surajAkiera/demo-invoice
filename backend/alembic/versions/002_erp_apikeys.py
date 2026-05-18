"""add erp_connections and api_keys tables

Revision ID: 002_erp_apikeys
Revises: 001_initial
Create Date: 2026-02-23
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = '002_erp_apikeys'
down_revision = '001_initial'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ── ERP Connections ──
    op.create_table(
        'erp_connections',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('tenant_id', UUID(as_uuid=True), sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('provider', sa.String(30), nullable=False),
        sa.Column('label', sa.String(100), nullable=False),
        sa.Column('credentials_encrypted', sa.Text),
        sa.Column('organization_id', sa.String(255)),
        sa.Column('base_url', sa.String(500)),
        sa.Column('config', JSONB, nullable=False, server_default='{}'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('last_sync_at', sa.DateTime(timezone=True)),
        sa.Column('last_sync_status', sa.String(20)),
        sa.Column('last_sync_count', sa.Integer, server_default='0'),
        sa.Column('total_synced', sa.Integer, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.UniqueConstraint('tenant_id', 'label', name='uq_erp_connections_tenant_label'),
    )
    op.create_index('ix_erp_connections_tenant', 'erp_connections', ['tenant_id'])
    op.create_index('ix_erp_connections_provider', 'erp_connections', ['provider'])

    # ── API Keys ──
    op.create_table(
        'api_keys',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, server_default=sa.text('gen_random_uuid()')),
        sa.Column('tenant_id', UUID(as_uuid=True), sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL')),
        sa.Column('key_hash', sa.String(64), nullable=False, unique=True),
        sa.Column('key_prefix', sa.String(12), nullable=False),
        sa.Column('label', sa.String(100), nullable=False),
        sa.Column('scopes', JSONB, nullable=False, server_default='{"all": true}'),
        sa.Column('rate_limit', sa.Integer, server_default='100'),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('last_used_at', sa.DateTime(timezone=True)),
        sa.Column('last_used_ip', sa.String(45)),
        sa.Column('usage_count', sa.Integer, server_default='0'),
        sa.Column('expires_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('revoked_at', sa.DateTime(timezone=True)),
    )
    op.create_index('ix_api_keys_tenant', 'api_keys', ['tenant_id'])
    op.create_index('ix_api_keys_hash', 'api_keys', ['key_hash'], unique=True)
    op.create_index('ix_api_keys_prefix', 'api_keys', ['key_prefix'])

    # ── Add ERP source columns to invoices ──
    op.add_column('invoices', sa.Column('erp_connection_id', UUID(as_uuid=True),
                  sa.ForeignKey('erp_connections.id', ondelete='SET NULL')))
    op.add_column('invoices', sa.Column('erp_id', sa.String(100)))
    op.add_column('invoices', sa.Column('erp_number', sa.String(100)))
    op.add_column('invoices', sa.Column('erp_sync_at', sa.DateTime(timezone=True)))

    op.create_index('ix_invoices_erp_connection', 'invoices', ['erp_connection_id'])
    op.create_index('ix_invoices_erp_id', 'invoices', ['erp_connection_id', 'erp_id'])


def downgrade() -> None:
    op.drop_index('ix_invoices_erp_id')
    op.drop_index('ix_invoices_erp_connection')
    op.drop_column('invoices', 'erp_sync_at')
    op.drop_column('invoices', 'erp_number')
    op.drop_column('invoices', 'erp_id')
    op.drop_column('invoices', 'erp_connection_id')
    op.drop_table('api_keys')
    op.drop_table('erp_connections')
