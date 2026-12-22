"""Menor privilégio (T124): sem tabelas temporárias, sem criar large objects, sem DELETE à toa."""

from alembic import op

revision = "0004"
down_revision = "0003"

# Criam objetos no banco mesmo em contas só de leitura (basta abrir uma transação READ WRITE).
CRIAM_LARGE_OBJECT = ("lo_creat(integer)", "lo_create(oid)", "lo_from_bytea(oid, bytea)")


def _temporarias(acao: str, preposicao: str) -> None:
    op.execute(f"""
    DO $$ BEGIN
        EXECUTE format('{acao} TEMPORARY ON DATABASE %I {preposicao} PUBLIC', current_database());
    END $$;
    """)


def upgrade() -> None:
    _temporarias("REVOKE", "FROM")
    # Em banco gerenciado sem superusuário o PostgreSQL só emite um aviso e segue.
    for funcao in CRIAM_LARGE_OBJECT:
        op.execute(f"REVOKE EXECUTE ON FUNCTION pg_catalog.{funcao} FROM PUBLIC")
    op.execute("REVOKE DELETE ON usuario, configuracao FROM licita_app")


def downgrade() -> None:
    op.execute("GRANT DELETE ON usuario, configuracao TO licita_app")
    for funcao in CRIAM_LARGE_OBJECT:
        op.execute(f"GRANT EXECUTE ON FUNCTION pg_catalog.{funcao} TO PUBLIC")
    _temporarias("GRANT", "TO")
