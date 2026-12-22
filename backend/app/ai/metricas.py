"""Métricas de IA nos logs JSON: tokens, latência, status e custo estimado (T128).

Nunca registra pergunta, resposta, SQL, trechos ou chave.
"""

import logging
import time
from collections.abc import Iterator
from contextlib import contextmanager
from dataclasses import dataclass

from app.config import settings

log = logging.getLogger("licita.metricas")


@dataclass
class Chamada:
    tokens_entrada: int = 0
    tokens_saida: int = 0


def custo_usd(operacao: str, entrada: int, saida: int) -> float | None:
    """None quando o preço não foi configurado: melhor sem número do que com um inventado."""
    if operacao == "embeddings":
        precos = [(entrada, settings.preco_embedding_usd_milhao)]
    else:
        precos = [
            (entrada, settings.preco_llm_entrada_usd_milhao),
            (saida, settings.preco_llm_saida_usd_milhao),
        ]
    if any(preco is None for _, preco in precos):
        return None
    return round(sum(tokens * preco for tokens, preco in precos) / 1_000_000, 8)


@contextmanager
def medir(operacao: str, modelo: str, **extras) -> Iterator[Chamada]:
    """Registra uma chamada ao provedor, tenha ela dado certo ou não."""
    chamada = Chamada()
    inicio = time.perf_counter()
    status = "ok"
    try:
        yield chamada
    except BaseException as exc:
        status = type(exc).__name__
        raise
    finally:
        log.info(
            "chamada de IA",
            extra={
                "operacao": operacao,
                "modelo": modelo,
                "status": status,
                "latencia_ms": round((time.perf_counter() - inicio) * 1000, 1),
                "tokens_entrada": chamada.tokens_entrada,
                "tokens_saida": chamada.tokens_saida,
                "custo_estimado_usd": custo_usd(
                    operacao, chamada.tokens_entrada, chamada.tokens_saida
                ),
                **extras,
            },
        )


def resposta_do_assistente(rota: str, status: str) -> None:
    log.info("resposta do assistente", extra={"rota": rota, "status": status})
