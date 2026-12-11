"""Initial ATS schema with pgvector support

Revision ID: 0001_initial
Revises:
Create Date: 2026-12-08
"""
from alembic import op
from sqlalchemy import text

from backend.app.database.session import Base
from backend.app.models import entities  # noqa: F401

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name == "postgresql":
        op.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
    Base.metadata.create_all(bind=bind)
    if bind.dialect.name == "postgresql":
        op.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_embeddings_vector_hnsw "
                "ON embeddings USING hnsw (vector vector_cosine_ops)"
            )
        )


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
