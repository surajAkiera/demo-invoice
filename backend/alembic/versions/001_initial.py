"""001 initial schema — generated from SQLAlchemy models

Revision ID: 001_initial
Revises: (none)
Create Date: 2026-02-23
Rewritten: 2026-05-08 (live-fire fix — schema was hand-written and drifted from models)

Approach:
    Use Base.metadata.create_all() so the migration is, by definition, in
    sync with whatever the SQLAlchemy models declare. The previous version
    of this migration was hand-written and drifted out of sync with the
    models in 9 tables (the audit_log table was missing entirely). That
    bug only surfaced under live integration testing.

    Subsequent migrations (002, 003) add columns to existing tables. They
    have been stubbed out here because the model now declares the final
    state of every table, and create_all() produces it directly.
"""
from alembic import op
import sqlalchemy as sa

# Import the models so their metadata is registered on Base.
import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from app.database import Base
from app.models import *  # noqa: F401,F403 — registers tables on Base.metadata

revision = "001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """Create every table the models declare, exactly as declared."""
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    """Drop every table the models declare, in dependency-aware reverse order."""
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
