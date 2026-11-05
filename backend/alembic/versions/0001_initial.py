"""Initial schema for ingestion, retrieval and conversations.

Revision ID: 0001_initial
Revises:
"""
from alembic import op

from app.db.base import Base
from app.db import models  # noqa: F401

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # All tables defined in ORM metadata; this is an initial snapshot migration.
    # Later revisions must use explicit Alembic operations, never create_all.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)
    op.execute("CREATE INDEX ix_chunks_fts ON chunks USING GIN (to_tsvector('english', content))")


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_chunks_fts")
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
