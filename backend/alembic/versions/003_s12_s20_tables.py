"""add ocr_extractions, email_logs, async_tasks tables

Revision ID: 003_s12_s20_tables
Revises: 002_erp_apikeys
Create Date: 2026-02-24

Sessions 12-20 introduced OCR extraction, email notifications,
and Celery async task tracking. These tables persist their state.
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = '003_s12_s20_tables'
down_revision = '002_erp_apikeys'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ══════════════════════════════════════════════
    # 1. OCR EXTRACTIONS (Session 12)
    # Stores raw OCR results linked to invoices
    # ══════════════════════════════════════════════
    op.create_table(
        'ocr_extractions',
        sa.Column('id', UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('tenant_id', UUID(as_uuid=True),
                  sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('invoice_id', UUID(as_uuid=True),
                  sa.ForeignKey('invoices.id', ondelete='SET NULL')),
        sa.Column('provider', sa.String(20), nullable=False),          # tesseract, azure
        sa.Column('source_filename', sa.String(500)),
        sa.Column('source_hash', sa.String(64)),                       # SHA-256 of input file
        sa.Column('source_size_bytes', sa.Integer),
        sa.Column('raw_text', sa.Text),
        sa.Column('extracted_fields', JSONB, nullable=False, server_default='{}'),
        sa.Column('line_items', JSONB, server_default='[]'),
        sa.Column('overall_confidence', sa.Numeric(4, 3)),             # 0.000–1.000
        sa.Column('field_count', sa.Integer, server_default='0'),
        sa.Column('processing_ms', sa.Integer, server_default='0'),
        sa.Column('validation_input', JSONB),                          # ready-to-validate dict
        sa.Column('status', sa.String(20), nullable=False, server_default="'completed'"),
        sa.Column('error_message', sa.Text),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_ocr_extractions_tenant', 'ocr_extractions', ['tenant_id'])
    op.create_index('ix_ocr_extractions_invoice', 'ocr_extractions', ['invoice_id'])
    op.create_index('ix_ocr_extractions_hash', 'ocr_extractions', ['source_hash'])

    # ══════════════════════════════════════════════
    # 2. EMAIL LOGS (Session 14)
    # Tracks every notification sent
    # ══════════════════════════════════════════════
    op.create_table(
        'email_logs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('tenant_id', UUID(as_uuid=True),
                  sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('email_type', sa.String(50), nullable=False),        # exception_alert, submission_confirmation, batch_complete
        sa.Column('recipients', JSONB, nullable=False),                # ["a@b.com"]
        sa.Column('subject', sa.String(500)),
        sa.Column('provider', sa.String(20), nullable=False),          # console, sendgrid, smtp
        sa.Column('message_id', sa.String(255)),                       # provider message ID
        sa.Column('status', sa.String(20), nullable=False, server_default="'sent'"),
        sa.Column('error_message', sa.Text),
        sa.Column('related_entity_type', sa.String(30)),               # invoice, exception, batch
        sa.Column('related_entity_id', UUID(as_uuid=True)),
        sa.Column('metadata', JSONB, server_default='{}'),
        sa.Column('sent_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
    )
    op.create_index('ix_email_logs_tenant', 'email_logs', ['tenant_id'])
    op.create_index('ix_email_logs_type', 'email_logs', ['email_type'])
    op.create_index('ix_email_logs_sent', 'email_logs', ['sent_at'])

    # ══════════════════════════════════════════════
    # 3. ASYNC TASKS (Session 17)
    # Tracks Celery task lifecycle for UI polling
    # ══════════════════════════════════════════════
    op.create_table(
        'async_tasks',
        sa.Column('id', UUID(as_uuid=True), primary_key=True,
                  server_default=sa.text('gen_random_uuid()')),
        sa.Column('tenant_id', UUID(as_uuid=True),
                  sa.ForeignKey('tenants.id', ondelete='CASCADE'), nullable=False),
        sa.Column('celery_task_id', sa.String(255), unique=True),      # Celery task UUID
        sa.Column('task_type', sa.String(50), nullable=False),         # batch_validation, ocr_batch, report_generation
        sa.Column('status', sa.String(20), nullable=False, server_default="'PENDING'"),
        sa.Column('progress_current', sa.Integer, server_default='0'),
        sa.Column('progress_total', sa.Integer, server_default='0'),
        sa.Column('result', JSONB),                                    # final result payload
        sa.Column('error_message', sa.Text),
        sa.Column('input_params', JSONB, server_default='{}'),         # what was submitted
        sa.Column('notify_email', sa.String(255)),
        sa.Column('started_at', sa.DateTime(timezone=True)),
        sa.Column('completed_at', sa.DateTime(timezone=True)),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()')),
        sa.Column('created_by', UUID(as_uuid=True),
                  sa.ForeignKey('users.id', ondelete='SET NULL')),
    )
    op.create_index('ix_async_tasks_tenant', 'async_tasks', ['tenant_id'])
    op.create_index('ix_async_tasks_celery', 'async_tasks', ['celery_task_id'], unique=True)
    op.create_index('ix_async_tasks_status', 'async_tasks', ['status'])
    op.create_index('ix_async_tasks_type', 'async_tasks', ['task_type'])


def downgrade() -> None:
    op.drop_table('async_tasks')
    op.drop_table('email_logs')
    op.drop_table('ocr_extractions')
