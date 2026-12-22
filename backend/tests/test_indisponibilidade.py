"""Banco e provedor de IA fora do ar: resposta rápida, mensagem útil, nada interno vazado (T133).

O Google Sheets está em test_sheets.py; o provedor de IA em test_ia_llm.py e test_ia_chat.py.
"""

import socket
import time

import httpx
import pytest
from fastapi.testclient import TestClient

import app.db
import app.main
from app.ai import executor
from app.ai.config import AISettings, ai_settings
from app.ai.llm import GeminiLLM, LLMIndisponivel, Orcamento, get_llm
from app.db import criar_engine

# Porta sem servidor: conexão recusada na hora.
RECUSADO = "postgresql+psycopg://licita_app:senha-secreta@127.0.0.1:1/licita"


@pytest.fixture()
def http():
    yield TestClient(app.main.app, raise_server_exceptions=False)
    app.main.app.dependency_overrides.clear()


@pytest.fixture()
def banco_fora(monkeypatch):
    engine = criar_engine(RECUSADO, espera_s=2)
    monkeypatch.setattr(app.db, "engine", engine)
    monkeypatch.setattr(app.main, "engine", engine)


def _sem_detalhe_interno(r):
    for interno in ("senha-secreta", "psycopg", "127.0.0.1", "Traceback", "licita_app"):
        assert interno not in r.text


@pytest.mark.parametrize("caminho", [
    "/health/db", "/processos", "/processos/exportar.csv", "/kpis", "/filtros",
    "/graficos/etapas",
])
def test_banco_fora_do_ar(http, banco_fora, caminho):
    r = http.get(caminho)
    assert r.status_code == 503 and r.json()["codigo"] == "indisponivel"
    _sem_detalhe_interno(r)


def test_api_continua_viva_sem_banco(http, banco_fora):
    assert http.get("/health").status_code == 200


def test_chat_sem_a_conta_de_leitura(http, monkeypatch):
    class Modelo:
        def gerar_json(self, *_):
            from app.ai.llm import RespostaLLM

            return RespostaLLM({"tipo": "sql", "sql": "SELECT 1 AS um FROM v_processos"})

    monkeypatch.setattr(ai_settings, "readonly_database_url",
                        RECUSADO.replace("licita_app", executor.USUARIO_LEITURA))
    app.main.app.dependency_overrides[get_llm] = Modelo
    app.main.app.dependency_overrides[app.db.get_conn] = lambda: None
    executor._engine.cache_clear()
    r = http.post("/chat", json={"pergunta": "quantos processos?"})
    executor._engine.cache_clear()
    assert r.status_code == 503 and r.json()["detail"] == "banco indisponível"
    _sem_detalhe_interno(r)


def test_banco_que_nao_responde_nao_prende_a_requisicao():
    # aceita a conexão TCP e nunca fala o protocolo do PostgreSQL
    with socket.socket() as mudo:
        mudo.bind(("127.0.0.1", 0))
        mudo.listen()
        porta = mudo.getsockname()[1]
        engine = criar_engine(f"postgresql+psycopg://u:s@127.0.0.1:{porta}/x", espera_s=2)
        inicio = time.monotonic()
        with pytest.raises(Exception, match="timeout"):
            engine.connect()
        assert time.monotonic() - inicio < 6


@pytest.mark.parametrize("erro", [httpx.ConnectError, httpx.ReadTimeout])
def test_provedor_de_ia_inalcancavel(erro):
    def falhar(request):
        raise erro("detalhe de rede", request=request)

    llm = GeminiLLM(AISettings(llm_api_key="chave-falsa", _env_file=None),
                    httpx.Client(transport=httpx.MockTransport(falhar)), Orcamento(5, 1000))
    with pytest.raises(LLMIndisponivel, match=erro.__name__):
        llm.gerar_json("s", "p", {})
