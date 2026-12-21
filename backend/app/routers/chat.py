"""Chat público (ADR-002): sem login; protegido por validador, conta readonly e teto diário."""

import logging

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from app.ai.executor import BancoIndisponivel
from app.ai.llm import LLM, LimiteExcedido, LLMIndisponivel, get_llm
from app.ai.servico import RespostaChat, responder

router = APIRouter(tags=["assistente"])
log = logging.getLogger("licita.ia")


class Pergunta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    pergunta: str = Field(min_length=3, max_length=500)


@router.post("/chat", response_model=RespostaChat)
def chat(corpo: Pergunta, llm: LLM = Depends(get_llm)) -> RespostaChat:
    try:
        return responder(corpo.pergunta, llm)
    except LimiteExcedido as exc:
        raise HTTPException(429, "limite diário do assistente atingido") from exc
    except LLMIndisponivel as exc:
        log.warning("IA indisponível: %s", exc)
        raise HTTPException(503, "assistente indisponível no momento") from exc
    except BancoIndisponivel as exc:
        log.warning("banco indisponível: %s", exc)
        raise HTTPException(503, "banco indisponível") from exc
