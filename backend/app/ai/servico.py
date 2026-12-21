"""Fluxo do chat Text-to-SQL: pergunta → modelo → validador → banco → resposta (T082–T090)."""

import logging
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from typing import Literal
from zoneinfo import ZoneInfo

from pydantic import BaseModel

from app.ai import respostas
from app.ai.config import ai_settings
from app.ai.contexto import ESQUEMA_RESPOSTA, VIEW, prompt_sistema
from app.ai.executor import ConsultaDemorada, ConsultaFalhou, Resultado, executar
from app.ai.llm import LLM, RespostaLLM
from app.ai.rag import AuditoriaRag, Referencia
from app.ai.validador import SQLBloqueado, validar

log = logging.getLogger("licita.ia")

Status = Literal[
    "ok", "sem_resultado", "esclarecer", "fora_do_escopo", "bloqueada",
    "respondida", "sem_evidencia",
]


class Tabela(BaseModel):
    colunas: list[str]
    linhas: list[list[str | int | float | bool | None]]


class Auditoria(BaseModel):
    sql: str
    fonte: str = VIEW
    consultado_em: datetime
    limite_linhas: int
    truncado: bool
    timeout_ms: int
    modelo: str
    tokens_entrada: int
    tokens_saida: int
    latencia_llm_ms: int


class RespostaChat(BaseModel):
    status: Status
    resposta: str
    tabela: Tabela | None = None
    auditoria: Auditoria | None = None
    # Perguntas documentais (RAG): citações e metadados no lugar de tabela e SQL.
    referencias: list[Referencia] = []
    auditoria_documental: AuditoriaRag | None = None


def _celula(valor):
    # Contrato da API: valores são números JSON e datas AAAA-MM-DD.
    if isinstance(valor, Decimal):
        return int(valor) if valor == valor.to_integral_value() else float(valor)
    if isinstance(valor, date):
        return valor.isoformat()
    if valor is None or isinstance(valor, (str, int, float, bool)):
        return valor
    return str(valor)


def _auditoria(sql: str, llm: RespostaLLM, truncado: bool) -> Auditoria:
    return Auditoria(
        sql=sql,
        consultado_em=datetime.now(ZoneInfo("America/Sao_Paulo")),
        limite_linhas=ai_settings.chat_max_linhas,
        truncado=truncado,
        timeout_ms=ai_settings.chat_timeout_ms,
        modelo=llm.modelo,
        tokens_entrada=llm.tokens_entrada,
        tokens_saida=llm.tokens_saida,
        latencia_llm_ms=llm.latencia_ms,
    )


def responder(
    pergunta: str,
    llm: LLM,
    executor: Callable[[str], Resultado] = executar,
    referencia: date | None = None,
    documental: Callable[[str], RespostaChat] | None = None,
) -> RespostaChat:
    """Roteia pela classificação do modelo: dados (SQL), documentos (RAG) ou recusa/esclarecimento.

    `documental` responde as perguntas sobre PDFs; sem ele, elas são recusadas.
    """
    saida = llm.gerar_json(prompt_sistema(referencia), pergunta, ESQUEMA_RESPOSTA)
    tipo = saida.dados.get("tipo")
    if tipo == "documental" and documental is not None:
        return documental(pergunta)
    if tipo == "mista":
        # Responder só uma metade passaria a impressão de ter respondido tudo.
        mensagem = str(saida.dados.get("mensagem") or "").strip()[:300]
        return RespostaChat(status="esclarecer", resposta=mensagem or respostas.MISTA)
    if tipo == "esclarecer":
        mensagem = str(saida.dados.get("mensagem") or "").strip()[:300]
        return RespostaChat(status="esclarecer", resposta=mensagem or respostas.ESCLARECER)
    if tipo != "sql":
        # A mensagem do modelo é descartada: a recusa é sempre o texto fixo.
        return RespostaChat(status="fora_do_escopo", resposta=respostas.FORA_DO_ESCOPO)

    try:
        sql = validar(str(saida.dados.get("sql") or ""))
        resultado = executor(sql)
    except SQLBloqueado as exc:
        log.warning("consulta bloqueada: %s", exc)
        return RespostaChat(status="bloqueada", resposta=respostas.BLOQUEADA)
    except ConsultaDemorada:
        log.warning("consulta cancelada por tempo")
        return RespostaChat(status="bloqueada", resposta=respostas.DEMORADA)
    except ConsultaFalhou as exc:
        log.warning("consulta recusada pelo banco: %s", exc)
        return RespostaChat(status="bloqueada", resposta=respostas.BLOQUEADA)

    auditoria = _auditoria(sql, saida, resultado.truncado)
    if respostas.vazio(resultado):
        return RespostaChat(
            status="sem_resultado", resposta=respostas.SEM_RESULTADO, auditoria=auditoria
        )
    return RespostaChat(
        status="ok",
        resposta=respostas.redigir(str(saida.dados.get("titulo") or ""), resultado),
        tabela=Tabela(
            colunas=resultado.colunas,
            linhas=[[_celula(v) for v in linha] for linha in resultado.linhas],
        ),
        auditoria=auditoria,
    )
