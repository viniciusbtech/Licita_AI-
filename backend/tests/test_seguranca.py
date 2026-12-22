"""Proteção das rotas e permissões das contas do banco (T124)."""

import os
import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, text
from sqlalchemy.exc import ProgrammingError

from app.db import get_conn
from app.main import app

# Únicas rotas que mudam algo ou custam caro sem exigir login. Rota nova exige decisão explícita.
ESCRITA_PUBLICA = {("post", "/auth/login"), ("post", "/chat"), ("post", "/chat/documentos")}


def _operacoes():
    for caminho, metodos in app.openapi()["paths"].items():
        for metodo in metodos:
            yield metodo, caminho


def test_rotas_admin_exigem_token():
    app.dependency_overrides[get_conn] = lambda: None  # a recusa vem antes de qualquer consulta
    try:
        http = TestClient(app)
        admin = [(m, c) for m, c in _operacoes() if c.startswith("/admin") or c == "/auth/me"]
        assert len(admin) >= 8
        for metodo, caminho in admin:
            url = re.sub(r"\{[^}]+\}", "1", caminho)
            assert http.request(metodo, url).status_code == 401, (metodo, caminho)
    finally:
        app.dependency_overrides.clear()


def test_fora_do_admin_so_as_escritas_previstas():
    escritas = {(m, c) for m, c in _operacoes() if m != "get" and not c.startswith("/admin")}
    assert escritas == ESCRITA_PUBLICA


@pytest.mark.integration
@pytest.mark.parametrize("variavel,sql", [
    ("READONLY_DATABASE_URL", "CREATE TEMP TABLE t (x int)"),
    ("READONLY_DATABASE_URL", "SELECT lo_create(0)"),
    ("READONLY_DATABASE_URL", "SELECT lo_from_bytea(0, 'x'::bytea)"),
    ("READONLY_DATABASE_URL", "SELECT * FROM usuario"),
    ("DATABASE_URL", "CREATE TEMP TABLE t (x int)"),
    ("DATABASE_URL", "DELETE FROM usuario"),
    ("DATABASE_URL", "DELETE FROM configuracao"),
    ("DATABASE_URL", "DROP TABLE processo"),
])
def test_conta_nao_passa_do_necessario(variavel, sql):
    engine = create_engine(os.environ[variavel])
    with engine.connect() as conn:
        # tenta de propósito sair do modo somente leitura, como faria quem tivesse a senha
        conn.exec_driver_sql("SET TRANSACTION READ WRITE")
        with pytest.raises(ProgrammingError) as erro:
            conn.execute(text(sql))
        conn.rollback()
    assert erro.value.orig.sqlstate in ("42501", "42809")
    engine.dispose()
