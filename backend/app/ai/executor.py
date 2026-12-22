"""Execução com a conta somente leitura, com limites (T084, T085)."""

from dataclasses import dataclass
from functools import lru_cache

import psycopg
from sqlalchemy import Engine
from sqlalchemy.engine import make_url
from sqlalchemy.exc import SQLAlchemyError

from app.ai.config import ai_settings
from app.db import criar_engine

USUARIO_LEITURA = "licita_readonly"
MAX_CELULA = 2000


class BancoIndisponivel(Exception):
    pass


class ConsultaDemorada(Exception):
    pass


class ConsultaFalhou(Exception):
    pass


@dataclass(frozen=True)
class Resultado:
    colunas: list[str]
    linhas: list[list]
    truncado: bool


@lru_cache(maxsize=4)
def _engine(url: str) -> Engine:
    if not url or make_url(url).username != USUARIO_LEITURA:
        raise BancoIndisponivel(f"READONLY_DATABASE_URL deve usar a conta {USUARIO_LEITURA}")
    # Pool pequeno e fixo: o chat nunca ocupa mais que 3 conexões do banco.
    return criar_engine(url, pool_size=3, max_overflow=0)


def executar(sql: str, max_linhas: int | None = None, timeout_ms: int | None = None) -> Resultado:
    """Recebe SQL já validado. A transação é sempre desfeita."""
    limite = max_linhas or ai_settings.chat_max_linhas
    timeout = int(timeout_ms or ai_settings.chat_timeout_ms)
    try:
        conexao = _engine(ai_settings.readonly_database_url).raw_connection()
    except (SQLAlchemyError, psycopg.Error) as exc:  # raw_connection não embrulha o driver
        raise BancoIndisponivel("sem conexão com o banco") from exc
    try:
        with conexao.cursor() as cursor:
            cursor.execute("SET TRANSACTION READ ONLY")
            # statement_timeout cancela a consulta no servidor.
            cursor.execute(f"SET LOCAL statement_timeout = {timeout}")
            cursor.execute("SET LOCAL lock_timeout = '1s'")
            cursor.execute("SET LOCAL work_mem = '4MB'")
            cursor.execute("SET LOCAL max_parallel_workers_per_gather = 0")
            # Sem parâmetros: o '%' de ILIKE não é interpretado pelo driver.
            cursor.execute(f"SELECT * FROM ({sql}) AS _consulta LIMIT {int(limite) + 1}")
            colunas = [d.name for d in cursor.description]
            linhas = [[_cortar(v) for v in linha] for linha in cursor.fetchall()]
    except psycopg.errors.QueryCanceled as exc:
        raise ConsultaDemorada from exc
    except psycopg.Error as exc:
        raise ConsultaFalhou(exc.sqlstate or type(exc).__name__) from exc
    finally:
        conexao.rollback()
        conexao.close()
    return Resultado(colunas, linhas[:limite], len(linhas) > limite)


def _cortar(valor):
    if isinstance(valor, str) and len(valor) > MAX_CELULA:
        return valor[:MAX_CELULA] + "…"
    return valor
