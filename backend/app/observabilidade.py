"""Logs em JSON com identificador de requisição (T127).

Uma linha por evento. A linha de acesso registra método, rota, status e duração; nunca a query
string, o corpo ou cabeçalhos (podem conter pergunta, senha ou token).
"""

import json
import logging
import re
import sys
import time
import uuid
from contextvars import ContextVar
from datetime import UTC, datetime

from starlette.datastructures import Headers, MutableHeaders
from starlette.types import ASGIApp, Message, Receive, Scope, Send

request_id: ContextVar[str | None] = ContextVar("request_id", default=None)

ID_ACEITO = re.compile(r"[A-Za-z0-9-]{8,64}")
_PADRAO = set(vars(logging.makeLogRecord({}))) | {"message", "asctime", "taskName", "color_message"}
acesso = logging.getLogger("licita.acesso")


class FormatoJSON(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        quando = datetime.fromtimestamp(record.created, UTC)
        linha = {
            "quando": quando.isoformat(timespec="milliseconds"),
            "nivel": record.levelname,
            "origem": record.name,
            "mensagem": record.getMessage(),
        }
        if atual := request_id.get():
            linha["request_id"] = atual
        # campos passados em `extra=`
        linha.update({k: v for k, v in vars(record).items() if k not in _PADRAO})
        if record.exc_info:
            linha["erro"] = self.formatException(record.exc_info)
        return json.dumps(linha, ensure_ascii=False, default=str)


def configurar(nivel: str = "INFO") -> None:
    saida = logging.StreamHandler(sys.stdout)
    saida.setFormatter(FormatoJSON())
    raiz = logging.getLogger("licita")
    raiz.handlers = [saida]
    raiz.setLevel(nivel.upper())
    # O acesso do uvicorn repete a nossa linha e inclui a query string.
    logging.getLogger("uvicorn.access").disabled = True
    for nome in ("uvicorn", "uvicorn.error"):
        for handler in logging.getLogger(nome).handlers:
            handler.setFormatter(FormatoJSON())


class RegistroRequisicoes:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        recebido = Headers(scope=scope).get("x-request-id", "")
        rid = recebido if ID_ACEITO.fullmatch(recebido) else uuid.uuid4().hex
        request_id.set(rid)
        scope.setdefault("state", {})["request_id"] = rid
        inicio = time.perf_counter()
        status = 500

        async def enviar(mensagem: Message) -> None:
            nonlocal status
            if mensagem["type"] == "http.response.start":
                status = mensagem["status"]
                MutableHeaders(scope=mensagem)["X-Request-ID"] = rid
            await send(mensagem)

        try:
            await self.app(scope, receive, enviar)
        finally:
            saude = scope["path"].startswith("/health") and status < 400
            acesso.log(
                logging.DEBUG if saude else logging.INFO,
                "requisição",
                extra={
                    "metodo": scope["method"],
                    "rota": scope["path"],
                    "status": status,
                    "duracao_ms": round((time.perf_counter() - inicio) * 1000, 1),
                },
            )
