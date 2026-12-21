"""`embed(textos) -> vetores`: interface usada pela ingestão do RAG (dimensão: DIMENSAO)."""

import time

import httpx

from app.ai.config import AISettings, ai_settings
from app.ai.llm import LLMIndisponivel, Orcamento, orcamento, post_gemini

DIMENSAO = ai_settings.embed_dim
LOTE = 100


def embed(
    textos: list[str],
    cfg: AISettings = ai_settings,
    http: httpx.Client | None = None,
    limite: Orcamento = orcamento,
    ritmo_por_min: int | None = None,
    esperar_cota_s: float = 0,
) -> list[list[float]]:
    """`ritmo_por_min` e `esperar_cota_s` são para ingestão em lote (cota gratuita: 100 textos/min);
    o chat usa os padrões, que não esperam."""
    vetores: list[list[float]] = []
    modelo = f"models/{cfg.embed_model}"
    lote = min(LOTE, ritmo_por_min) if ritmo_por_min else LOTE
    for i in range(0, len(textos), lote):
        inicio = time.monotonic()
        limite.reservar()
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
