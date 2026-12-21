"""RAG: metadados extras em `documento` e tabela de trechos com embeddings (pgvector)."""
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    # A dimensão do vetor (768) deve ser igual a EMBED_DIM; trocar exige nova migração e reindexação.
    op.execute("""
    ALTER TABLE documento
        ADD COLUMN titulo text,
        ADD COLUMN tamanho_bytes bigint,
        ADD COLUMN enviado_por integer REFERENCES usuario(id) ON DELETE SET NULL,
        ADD COLUMN mensagem text,
        ADD COLUMN atualizado_em timestamptz NOT NULL DEFAULT now();
    CREATE UNIQUE INDEX ux_documento_nome ON documento (nome);

    -- ON DELETE CASCADE: apagar o documento apaga seus vetores (nunca sobram órfãos).
    CREATE TABLE documento_trecho (
        id bigserial PRIMARY KEY,
        documento_id integer NOT NULL REFERENCES documento(id) ON DELETE CASCADE,
        versao integer NOT NULL,
        ordem integer NOT NULL,
        pagina integer NOT NULL CHECK (pagina >= 1),
        texto text NOT NULL,
        embedding vector(768) NOT NULL,
        -- busca por palavras (complementa a vetorial: artigos, números, siglas)
        tsv tsvector GENERATED ALWAYS AS (to_tsvector('portuguese', texto)) STORED,
        UNIQUE (documento_id, versao, ordem)
    );
    CREATE INDEX ix_trecho_tsv ON documento_trecho USING gin (tsv);
    CREATE INDEX ix_trecho_embedding ON documento_trecho
        USING hnsw (embedding vector_cosine_ops);

    GRANT SELECT, INSERT, UPDATE, DELETE ON documento_trecho TO licita_app;
    GRANT USAGE, SELECT ON SEQUENCE documento_trecho_id_seq TO licita_app;
    -- licita_readonly (agente SQL) continua sem acesso: só enxerga v_processos.
    """)


def downgrade() -> None:
    op.execute("""
    DROP TABLE IF EXISTS documento_trecho;
    DROP INDEX IF EXISTS ux_documento_nome;
    ALTER TABLE documento
        DROP COLUMN IF EXISTS titulo,
        DROP COLUMN IF EXISTS tamanho_bytes,
        DROP COLUMN IF EXISTS enviado_por,
        DROP COLUMN IF EXISTS mensagem,
        DROP COLUMN IF EXISTS atualizado_em;
    """)
