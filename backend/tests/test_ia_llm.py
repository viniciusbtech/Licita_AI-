"""Adaptador do provedor (T080), com HTTP simulado."""

import json

import httpx
import pytest

from app.ai.config import AISettings
from app.ai.embeddings import embed
from app.ai.llm import GeminiLLM, LimiteExcedido, LLMIndisponivel, Orcamento

CFG = AISettings(llm_api_key="chave-falsa", embed_model="gemini-embedding-2",
                 embed_dim=3, _env_file=None)


@pytest.fixture(autouse=True)
def sem_espera(monkeypatch):
    monkeypatch.setattr("app.ai.llm.time.sleep", lambda _: None)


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


@pytest.mark.parametrize("falhas,chamadas", [(2, 3), (9, 3)])
def test_repete_erro_transitorio(falhas, chamadas):
    feitas = []

    def handler(_):
        feitas.append(1)
        return httpx.Response(503) if len(feitas) <= falhas else httpx.Response(200, json=_ok("{}"))

    llm = GeminiLLM(CFG, _http(handler), Orcamento(5, 1000))
    if falhas < chamadas:
        assert llm.gerar_json("s", "p", {}).dados == {}
    else:
        with pytest.raises(LLMIndisponivel):
            llm.gerar_json("s", "p", {})
    assert len(feitas) == chamadas


def test_embeddings_valida_dimensao():
    def handler(req):
        n = len(json.loads(req.content)["requests"])
        return httpx.Response(200, json={"embeddings": [{"values": [0.1, 0.2, 0.3]}] * n})

    assert len(embed(["a"] * 150, CFG, _http(handler), Orcamento(150, 1000))) == 150
    ruim = _http(lambda _: httpx.Response(200, json={"embeddings": [{"values": [0.1]}]}))
    with pytest.raises(LLMIndisponivel):
        embed(["a"], CFG, ruim, Orcamento(5, 1000))


def test_embeddinggemma_documentos_e_consulta():
    cfg = AISettings(cloudflare_account_id="conta", cloudflare_api_token="token-falso",
                     embed_dim=128, _env_file=None)
    entradas = []

    def handler(req):
        assert req.headers["Authorization"] == "Bearer token-falso"
        assert str(req.url).endswith("/ai/run/@cf/google/embeddinggemma-2")
        corpo = json.loads(req.content)
        assert corpo["dimensions"] == 128
        entradas.extend(corpo["input"])
        return httpx.Response(200, json={"success": True, "result": {
            "model": cfg.embed_model,
            "data": [{"index": i, "embedding": [float(i + 1)] * 128}
                     for i in reversed(range(len(corpo["input"])))],
            "usage": {"total_tokens": 10},
        }})

    limite = Orcamento(10, 1000)
    vetores = embed(["a", "b"], cfg, _http(handler), limite, titulo="Lei")
    assert [v[0] for v in vetores] == [1, 2]
    assert embed(["pergunta"], cfg, _http(handler), limite, consulta=True)
    assert entradas == ["title: Lei | text: a", "title: Lei | text: b",
                        "task: search result | query: pergunta"]
    assert limite.tokens == 20


def test_embeddinggemma_rejeita_vetor_incompleto():
    cfg = AISettings(cloudflare_account_id="conta", cloudflare_api_token="token-falso",
                     _env_file=None)
    http = _http(lambda _: httpx.Response(200, json={"data": [
        {"index": 0, "embedding": [0.1]}
    ]}))
    with pytest.raises(LLMIndisponivel):
        embed(["a"], cfg, http, Orcamento(5, 1000))


def test_embeddinggemma_interrompe_ao_receber_429():
    cfg = AISettings(cloudflare_account_id="conta", cloudflare_api_token="token-falso",
                     _env_file=None)
    chamadas = []

    def handler(req):
        chamadas.append(req)
        return httpx.Response(429)

    with pytest.raises(LimiteExcedido):
        embed(["a"] * 64, cfg, _http(handler), Orcamento(5, 1000))
    assert len(chamadas) == 1


def test_cota_por_minuto_so_espera_na_ingestao(monkeypatch):
    esperas = []
    monkeypatch.setattr("app.ai.llm.time.sleep", esperas.append)
    cota = httpx.Response(429, text="quota exceeded. Please retry in 43.5s.")
    vetor = {"embeddings": [{"values": [0.0] * CFG.embed_dim}]}

    def fazer():
        feitas = []

        def handler(_):
            feitas.append(1)
            return cota if len(feitas) == 1 else httpx.Response(200, json=vetor)

        return _http(handler)

    # chat: não aguarda o que o provedor pediu (só as esperas curtas fixas)
    assert embed(["a"], CFG, fazer(), Orcamento(5, 1000)) and esperas == [2.0]
    esperas.clear()
    # ingestão: aguarda o tempo pedido (+1 s de folga)
    assert embed(["a"], CFG, fazer(), Orcamento(5, 1000), esperar_cota_s=120)
    assert esperas == [44.5]
    esperas.clear()
    # pedido maior que o permitido: desiste da espera longa e cai nas esperas fixas
    cota_longa = httpx.Response(429, text="Please retry in 300s")
    chamadas = []

    def sempre(_):
        chamadas.append(1)
        return cota_longa

    with pytest.raises(LLMIndisponivel):
        embed(["a"], CFG, _http(sempre), Orcamento(5, 1000), esperar_cota_s=120)
    assert esperas == [2.0, 5.0] and len(chamadas) == 3


def test_ritmo_limita_o_tamanho_do_lote_e_espaca_as_chamadas(monkeypatch):
    esperas, lotes = [], []
    monkeypatch.setattr("app.ai.embeddings.time.sleep", esperas.append)

    def handler(req):
        n = len(json.loads(req.content)["requests"])
        lotes.append(n)
        return httpx.Response(200, json={"embeddings": [{"values": [0.0] * CFG.embed_dim}] * n})

    vetores = embed(["t"] * 25, CFG, _http(handler), Orcamento(25, 1000), ritmo_por_min=10)
    assert len(vetores) == 25 and lotes == [10, 10, 5]
    assert len(esperas) == 2 and all(e > 5 for e in esperas)  # 10 textos a 10/min ≈ 60 s por lote


def test_teto_de_embeddings_do_gemini_conta_textos():
    http = _http(lambda req: httpx.Response(200, json={"embeddings": [
        {"values": [0.1, 0.2, 0.3]} for _ in json.loads(req.content)["requests"]
    ]}))
    limite = Orcamento(3, 1000)
    embed(["a", "b"], CFG, http, limite)
    assert limite.chamadas == 2
    with pytest.raises(LimiteExcedido):  # só resta 1 texto: o lote de 2 não sai
        embed(["c", "d"], CFG, http, limite)
    embed(["c"], CFG, http, limite)
