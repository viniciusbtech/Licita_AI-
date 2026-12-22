"""Identifica o modelo dos vetores, preservando os índices legados."""

from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade() -> None:
    op.execute("ALTER TABLE documento ADD COLUMN embedding_model text")
    op.execute("""
        UPDATE documento SET embedding_model = 'gemini-embedding-2'
        WHERE EXISTS (SELECT 1 FROM documento_trecho t WHERE t.documento_id = documento.id)
    """)


def downgrade() -> None:
    op.execute("ALTER TABLE documento DROP COLUMN embedding_model")
