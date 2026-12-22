"""Métricas de IA sem conteúdo sensível (T128)."""

import json
import logging

import httpx
import pytest

from app.ai.config import AISettings
from app.ai.embeddings import embed
from app.ai.llm import GeminiLLM, LimiteExcedido, LLMIndisponivel, Orcamento
from app.ai.metricas import custo_usd
from app.config import settings
from app.observabilidade import FormatoJSON

CFG = AISettings(llm_api_key="chave-secreta", embed_model="gemini-embedding-2", embed_dim=3,
                 _env_file=None)


@pytest.fixture()
def linhas():
    saida: list[dict] = []

    class Captura(logging.Handler):
        def emit(self, record):
            saida.append(json.loads(FormatoJSON().format(record)))

    log = logging.getLogger("licita.metricas")
    handler, nivel = Captura(), log.level
    log.addHandler(handler)
    log.setLevel(logging.INFO)
    yield saida
    log.removeHandler(handler)
    log.setLevel(nivel)


def _http(resposta: httpx.Response) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(lambda _: resposta))


def _gemini(texto: str) -> httpx.Response:
    return httpx.Response(200, json={
        "candidates": [{"content": {"parts": [{"text": texto}]}}],
        "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 4},
    })


def test_sucesso_registra_tokens_sem_conteudo(linhas):
    llm = GeminiLLM(CFG, _http(_gemini('{"r": "resposta-sigilosa"}')), Orcamento(5, 1000))
    llm.gerar_json("sistema-sigiloso", "pergunta-sigilosa", {})
    [m] = linhas
    assert (m["operacao"], m["status"], m["tokens_entrada"], m["tokens_saida"]) == (
        "gerar", "ok", 10, 4)
    assert m["latencia_ms"] >= 0 and m["custo_estimado_usd"] is None
    assert "sigilos" not in json.dumps(linhas) and "chave-secreta" not in json.dumps(linhas)


def test_falhas_tambem_sao_registradas(linhas):
    with pytest.raises(LLMIndisponivel):  # resposta inválida ainda consome tokens
        GeminiLLM(CFG, _http(_gemini("nao e json")), Orcamento(5, 1000)).gerar_json("s", "p", {})
    with pytest.raises(LimiteExcedido):
        GeminiLLM(CFG, _http(_gemini("{}")), Orcamento(0, 1000)).gerar_json("s", "p", {})
    assert [(m["status"], m["tokens_entrada"]) for m in linhas] == [
        ("LLMIndisponivel", 10), ("LimiteExcedido", 0)]


def test_embeddings_registrados(linhas):
    resposta = httpx.Response(200, json={"embeddings": [{"values": [0.1, 0.2, 0.3]}]})
    embed(["texto-sigiloso"], CFG, _http(resposta), Orcamento(5, 1000))
    [m] = linhas
    assert (m["operacao"], m["status"], m["textos"]) == ("embeddings", "ok", 1)
    assert "sigiloso" not in json.dumps(linhas)


def test_custo_so_com_preco_configurado(monkeypatch):
    assert custo_usd("gerar", 1000, 1000) is None
    monkeypatch.setattr(settings, "preco_llm_entrada_usd_milhao", 1.0)
    assert custo_usd("gerar", 1000, 1000) is None  # falta o preço da saída
    monkeypatch.setattr(settings, "preco_llm_saida_usd_milhao", 4.0)
    assert custo_usd("gerar", 1_000_000, 500_000) == 3.0
    monkeypatch.setattr(settings, "preco_embedding_usd_milhao", 2.0)
    assert custo_usd("embeddings", 500_000, 0) == 1.0
