"""`embed(textos) -> vetores`: interface usada pela ingestão do RAG (dimensão: DIMENSAO)."""

import math
import time
from functools import wraps

import httpx

from app.ai.config import AISettings, ai_settings
from app.ai.llm import LimiteExcedido, LLMIndisponivel, Orcamento, post_gemini
from app.ai.metricas import medir

DIMENSAO = ai_settings.embed_dim
LOTE = 100
LOTE_CLOUDFLARE = 32
orcamento_embeddings = Orcamento(ai_settings.llm_max_chamadas_dia, ai_settings.llm_max_tokens_dia)


def _cloudflare(
    textos: list[str], cfg: AISettings, http: httpx.Client | None,
    limite: Orcamento, consulta: bool, titulo: str | None,
) -> list[list[float]]:
    token = cfg.cloudflare_api_token.get_secret_value()
    if not cfg.cloudflare_account_id or not token:
        raise LLMIndisponivel("configure CLOUDFLARE_ACCOUNT_ID e CLOUDFLARE_API_TOKEN")
    url = (
        f"https://api.cloudflare.com/client/v4/accounts/{cfg.cloudflare_account_id}"
        f"/ai/run/{cfg.embed_model}"
    )
    prefixo = "task: search result | query: " if consulta else f"title: {titulo or 'none'} | text: "
    vetores = []
    cliente = http or httpx.Client()
    try:
        for i in range(0, len(textos), LOTE_CLOUDFLARE):
            entradas = [prefixo + t for t in textos[i:i + LOTE_CLOUDFLARE]]
            limite.reservar()
            for espera in (2, 5, None):
                resposta = cliente.post(
                    url, headers={"Authorization": f"Bearer {token}"},
                    json={"input": entradas, "dimensions": cfg.embed_dim},
                    timeout=cfg.llm_timeout_s,
                )
                if resposta.status_code == 429:
                    raise LimiteExcedido("Cloudflare respondeu HTTP 429")
                if resposta.status_code not in {500, 502, 503, 504} or espera is None:
                    break
                time.sleep(espera)
            resposta.raise_for_status()
            corpo = resposta.json()
            if corpo.get("success") is False:
                raise LLMIndisponivel("Cloudflare rejeitou a geração de embeddings")
            dados = corpo.get("result", corpo)
            if dados.get("model", cfg.embed_model) != cfg.embed_model:
                raise LLMIndisponivel("Cloudflare retornou embeddings de outro modelo")
            itens = sorted(dados["data"], key=lambda item: item["index"])
            if [item["index"] for item in itens] != list(range(len(entradas))):
                raise LLMIndisponivel("índices de embeddings diferentes do esperado")
            novos = [item["embedding"] for item in itens]
            if any(len(v) != cfg.embed_dim or not all(math.isfinite(x) for x in v)
                   or not any(v) for v in novos):
                raise LLMIndisponivel("dimensão ou valores dos vetores inválidos")
            vetores.extend(novos)
            tokens = dados.get("usage", {}).get("total_tokens")
            limite.consumir(tokens if tokens is not None else sum(len(t) for t in entradas))
    except httpx.HTTPStatusError as exc:
        raise LLMIndisponivel(f"Cloudflare respondeu HTTP {exc.response.status_code}") from exc
    except (httpx.HTTPError, ValueError, KeyError, TypeError, AttributeError) as exc:
        raise LLMIndisponivel(f"falha nos embeddings Cloudflare: {type(exc).__name__}") from exc
    finally:
        if http is None:
            cliente.close()
    return vetores


def _medido(funcao):
    """Métrica por chamada (T128). Tokens só quando o provedor os informa (Cloudflare)."""

    @wraps(funcao)
    def medida(textos, cfg=ai_settings, http=None, limite=orcamento_embeddings, *args, **kwargs):
        if not textos:
            return funcao(textos, cfg, http, limite, *args, **kwargs)
        with medir("embeddings", cfg.embed_model, textos=len(textos)) as chamada:
            antes = limite.tokens
            try:
                return funcao(textos, cfg, http, limite, *args, **kwargs)
            finally:
                chamada.tokens_entrada = limite.tokens - antes

    return medida


@_medido
def embed(
    textos: list[str],
    cfg: AISettings = ai_settings,
    http: httpx.Client | None = None,
    limite: Orcamento = orcamento_embeddings,
    ritmo_por_min: int | None = None,
    esperar_cota_s: float = 0,
    *,
    consulta: bool = False,
    titulo: str | None = None,
) -> list[list[float]]:
    """Gera embeddings de documentos ou consultas, com formato específico de cada modelo."""
    if not textos:
        return []
    if cfg.embed_model.startswith("@cf/"):
        return _cloudflare(textos, cfg, http, limite, consulta, titulo)
    vetores: list[list[float]] = []
    modelo = f"models/{cfg.embed_model}"
    lote = min(LOTE, ritmo_por_min) if ritmo_por_min else LOTE
    for i in range(0, len(textos), lote):
        inicio = time.monotonic()
        # no Gemini cada texto do lote conta na cota diária
        limite.reservar(len(textos[i : i + lote]))
        pedidos = [
            {
                "model": modelo,
                "content": {"parts": [{"text": t}]},
                "outputDimensionality": cfg.embed_dim,
            }
            for t in textos[i : i + lote]
        ]
        dados = post_gemini(
            cfg, f"{cfg.embed_model}:batchEmbedContents", {"requests": pedidos}, http,
            esperar_cota_s,
        )
        try:
            novos = [e["values"] for e in dados["embeddings"]]
        except (KeyError, TypeError) as exc:
            raise LLMIndisponivel("resposta de embeddings em formato inesperado") from exc
        if len(novos) != len(pedidos) or any(len(v) != cfg.embed_dim for v in novos):
            raise LLMIndisponivel("quantidade ou dimensão de vetores diferente do esperado")
        vetores.extend(novos)
        if ritmo_por_min and i + lote < len(textos):
            # cada texto conta como uma requisição na cota por minuto
            sobra = len(pedidos) * 60 / ritmo_por_min - (time.monotonic() - inicio)
            if sobra > 0:
                time.sleep(sobra)
    return vetores
