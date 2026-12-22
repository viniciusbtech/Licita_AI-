from collections.abc import Iterator

from sqlalchemy import Connection, Engine, create_engine

from app.config import settings

# Sem limite, um banco que não responde prenderia cada requisição por minutos (T133).
ESPERA_CONEXAO_S = 5


def criar_engine(url: str, espera_s: int = ESPERA_CONEXAO_S, **opcoes) -> Engine:
    opcoes.setdefault("pool_timeout", espera_s)
    return create_engine(
        url, pool_pre_ping=True,
        hide_parameters=True,  # erro de SQL no log não leva os valores
        connect_args={"connect_timeout": espera_s}, **opcoes,
    )


engine = criar_engine(settings.database_url)


def get_conn() -> Iterator[Connection]:
    """Uma conexão por requisição; confirma ao final se o handler terminou sem exceção."""
    with engine.connect() as conn:
        yield conn
        conn.commit()
