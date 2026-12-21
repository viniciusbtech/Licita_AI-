"""`embed(textos) -> vetores`: interface usada pela ingestão do RAG (dimensão: DIMENSAO)."""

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
) -> list[list[float]]:
    vetores: list[list[float]] = []
    modelo = f"models/{cfg.embed_model}"
    for i in range(0, len(textos), LOTE):
        limite.reservar()
        pedidos = [
            {
                "model": modelo,
                "content": {"parts": [{"text": t}]},
                "outputDimensionality": cfg.embed_dim,
            }
            for t in textos[i : i + LOTE]
        ]
        dados = post_gemini(
            cfg, f"{cfg.embed_model}:batchEmbedContents", {"requests": pedidos}, http
        )
        try:
            novos = [e["values"] for e in dados["embeddings"]]
        except (KeyError, TypeError) as exc:
            raise LLMIndisponivel("resposta de embeddings em formato inesperado") from exc
        if len(novos) != len(pedidos) or any(len(v) != cfg.embed_dim for v in novos):
            raise LLMIndisponivel("quantidade ou dimensão de vetores diferente do esperado")
        vetores.extend(novos)
    return vetores
