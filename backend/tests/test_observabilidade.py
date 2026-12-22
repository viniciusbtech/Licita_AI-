"""Logs JSON e identificador de requisição (T127)."""

import json
import logging

import pytest
from fastapi.testclient import TestClient

from app.db import get_conn
from app.main import app
from app.observabilidade import FormatoJSON


@pytest.fixture()
def linhas():
    saida: list[dict] = []

    class Captura(logging.Handler):
        def emit(self, record):
            saida.append(json.loads(FormatoJSON().format(record)))

    handler = Captura()
    log = logging.getLogger("licita")
    log.addHandler(handler)
    yield saida
    log.removeHandler(handler)


def test_linha_de_acesso_sem_query_string(linhas):
    r = TestClient(app).get("/nao-existe?token=segredo", headers={"X-Request-ID": "abc-12345"})
    assert r.headers["X-Request-ID"] == "abc-12345"
    [linha] = [x for x in linhas if x["origem"] == "licita.acesso"]
    assert linha["request_id"] == "abc-12345"
    assert (linha["metodo"], linha["rota"], linha["status"]) == ("GET", "/nao-existe", 404)
    assert linha["duracao_ms"] >= 0
    assert "segredo" not in json.dumps(linhas)


@pytest.mark.parametrize("enviado", ["curto", "a" * 65, 'x"},{"nivel":"ERROR', ""])
def test_identificador_invalido_e_substituido(enviado):
    r = TestClient(app).get("/health", headers={"X-Request-ID": enviado})
    assert r.headers["X-Request-ID"] != enviado and len(r.headers["X-Request-ID"]) == 32


def test_erro_interno_leva_o_identificador(linhas):
    def quebrado():
        raise RuntimeError("falha de teste")

    app.dependency_overrides[get_conn] = quebrado
    try:
        r = TestClient(app, raise_server_exceptions=False).get("/kpis")
    finally:
        app.dependency_overrides.clear()
    assert r.status_code == 500
    rid = r.headers["X-Request-ID"]
    erro = next(x for x in linhas if x["origem"] == "licita.erros")
    assert erro["request_id"] == rid and "falha de teste" in erro["erro"]
    assert next(x for x in linhas if x["origem"] == "licita.acesso")["status"] == 500
