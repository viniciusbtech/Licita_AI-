from collections.abc import Iterator

from sqlalchemy import Connection, create_engine

from app.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)


def get_conn() -> Iterator[Connection]:
    """Uma conexão por requisição; confirma ao final se o handler terminou sem exceção."""
    with engine.connect() as conn:
        yield conn
        conn.commit()
