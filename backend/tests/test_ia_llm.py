"""Adaptador do provedor (T080), com HTTP simulado."""

import json

import httpx
import pytest

from app.ai.config import AISettings
from app.ai.embeddings import embed
from app.ai.llm import GeminiLLM, LimiteExcedido, LLMIndisponivel, Orcamento

CFG = AISettings(llm_api_key="chave-falsa", embed_dim=3, _env_file=None)


def _http(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def _ok(texto: str) -> dict:
    return {
        "candidates": [{"content": {"parts": [{"text": texto}]}}],
        "usageMetadata": {"promptTokenCount": 10, "candidatesTokenCount": 4,
                          "thoughtsTokenCount": 1},
    }  # fmt: skip


def test_chave_no_cabecalho_e_tokens_contados():
    visto = {}

    def handler(req):
        visto["url"], visto["chave"] = str(req.url), req.headers["x-goog-api-key"]
        visto["corpo"] = json.loads(req.content)
        return httpx.Response(200, json=_ok('{"tipo": "sql"}'))

    limite = Orcamento(5, 1000)
    r = GeminiLLM(CFG, _http(handler), limite).gerar_json("sistema", "pergunta", {})
    assert r.dados == {"tipo": "sql"} and (r.tokens_entrada, r.tokens_saida) == (10, 5)
    assert visto["chave"] == "chave-falsa" and "chave-falsa" not in visto["url"]
    assert visto["corpo"]["generationConfig"]["maxOutputTokens"] == CFG.llm_max_output_tokens
    assert limite.tokens == 15


def test_limite_diario_de_chamadas_e_tokens():
    http = _http(lambda _: httpx.Response(200, json=_ok("{}")))
    llm = GeminiLLM(CFG, http, Orcamento(1, 1000))
    llm.gerar_json("s", "p", {})
    with pytest.raises(LimiteExcedido):
        llm.gerar_json("s", "p", {})
    llm = GeminiLLM(CFG, http, Orcamento(10, 15))
    llm.gerar_json("s", "p", {})
    with pytest.raises(LimiteExcedido):
        llm.gerar_json("s", "p", {})


@pytest.mark.parametrize(
    "resposta",
    [httpx.Response(500), httpx.Response(200, text="x"), httpx.Response(200, json={}),
     httpx.Response(200, json=_ok("[1]"))],
)  # fmt: skip
def test_falhas_do_provedor(resposta):
    llm = GeminiLLM(CFG, _http(lambda _: resposta), Orcamento(5, 1000))
    with pytest.raises(LLMIndisponivel):
        llm.gerar_json("s", "p", {})


def test_timeout_e_chave_ausente():
    def lento(req):
        raise httpx.ReadTimeout("lento", request=req)

    with pytest.raises(LLMIndisponivel):
        GeminiLLM(CFG, _http(lento), Orcamento(5, 1000)).gerar_json("s", "p", {})
    sem_chave = AISettings(llm_api_key="", _env_file=None)
    with pytest.raises(LLMIndisponivel):
        GeminiLLM(sem_chave, limite=Orcamento(5, 1000)).gerar_json("s", "p", {})


def test_embeddings_valida_dimensao():
    def handler(req):
        n = len(json.loads(req.content)["requests"])
        return httpx.Response(200, json={"embeddings": [{"values": [0.1, 0.2, 0.3]}] * n})

    assert len(embed(["a"] * 150, CFG, _http(handler), Orcamento(5, 1000))) == 150
    ruim = _http(lambda _: httpx.Response(200, json={"embeddings": [{"values": [0.1]}]}))
    with pytest.raises(LLMIndisponivel):
        embed(["a"], CFG, ruim, Orcamento(5, 1000))
