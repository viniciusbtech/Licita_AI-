"""Chat público (ADR-002): sem login; protegido por validador, conta readonly e teto diário."""

import logging
from collections.abc import Callable
from functools import partial

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field
from sqlalchemy import Connection
from sqlalchemy.exc import SQLAlchemyError

from app.ai.embeddings import embed
from app.ai.executor import BancoIndisponivel
from app.ai.llm import LLM, LimiteExcedido, LLMIndisponivel, get_llm
from app.ai.metricas import resposta_do_assistente
from app.ai.rag import RespostaDocumental, responder_documental
from app.ai.servico import RespostaChat, responder
from app.db import get_conn
from app.rag import repositorio

router = APIRouter(tags=["assistente"])
log = logging.getLogger("licita.ia")


def get_embedder_consulta() -> Callable[[list[str]], list[list[float]]]:
    return partial(embed, consulta=True)


class Pergunta(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True, extra="forbid")

    pergunta: str = Field(min_length=3, max_length=500)


@router.post("/chat", response_model=RespostaChat)
def chat(
    corpo: Pergunta,
    llm: LLM = Depends(get_llm),
    conn: Connection = Depends(get_conn),
    embedder: Callable[[list[str]], list[list[float]]] = Depends(get_embedder_consulta),
) -> RespostaChat:
    def documental(pergunta: str) -> RespostaChat:
        r = responder_documental(
            pergunta, llm, lambda p: repositorio.buscar(conn, embedder([p])[0], p)
        )
        return RespostaChat(
            status=r.status,
            resposta=r.resposta,
            referencias=r.referencias,
            auditoria_documental=r.auditoria,
        )

    try:
        resposta = responder(corpo.pergunta, llm, documental=documental)
        resposta_do_assistente("/chat", resposta.status)
        return resposta
    except LimiteExcedido as exc:
        raise HTTPException(429, "limite diário do assistente atingido") from exc
    except LLMIndisponivel as exc:
        log.warning("IA indisponível: %s", exc)
        raise HTTPException(503, "assistente indisponível no momento") from exc
    except (BancoIndisponivel, SQLAlchemyError) as exc:
        log.warning("banco indisponível: %s", type(exc).__name__)
        raise HTTPException(503, "banco indisponível") from exc



@router.post("/chat/documentos", response_model=RespostaDocumental)
def chat_documentos(
    corpo: Pergunta,
    llm: LLM = Depends(get_llm),
    conn: Connection = Depends(get_conn),
    embedder: Callable[[list[str]], list[list[float]]] = Depends(get_embedder_consulta),
) -> RespostaDocumental:
    """Pergunta sobre os PDFs cadastrados (RAG); responde com documento e página."""

    def buscar(pergunta: str):
        return repositorio.buscar(conn, embedder([pergunta])[0], pergunta)

    try:
        resposta = responder_documental(corpo.pergunta, llm, buscar)
        resposta_do_assistente("/chat/documentos", resposta.status)
        return resposta
    except LimiteExcedido as exc:
        raise HTTPException(429, "limite diário do assistente atingido") from exc
    except LLMIndisponivel as exc:
        log.warning("IA indisponível: %s", exc)
        raise HTTPException(503, "assistente indisponível no momento") from exc
    except SQLAlchemyError as exc:
        log.warning("banco indisponível (RAG): %s", type(exc).__name__)
        raise HTTPException(503, "banco indisponível") from exc
