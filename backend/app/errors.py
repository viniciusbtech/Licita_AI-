"""Formato único de erros: {"detail": mensagem, "codigo": "...", ["erros": [...]]}."""
import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import OperationalError
from starlette.exceptions import HTTPException as StarletteHTTPException

log = logging.getLogger("licita.erros")

CODIGOS = {
    400: "requisicao_invalida", 401: "nao_autenticado", 403: "sem_permissao",
    404: "nao_encontrado", 405: "metodo_nao_permitido", 413: "arquivo_grande",
    415: "tipo_nao_suportado", 422: "validacao", 429: "limite_excedido",
    502: "falha_externa", 503: "indisponivel",
}


def registrar(app: FastAPI) -> None:
    @app.exception_handler(StarletteHTTPException)
    async def http_erro(request: Request, exc: StarletteHTTPException):
        return JSONResponse(
            {"detail": exc.detail, "codigo": CODIGOS.get(exc.status_code, "erro")},
            status_code=exc.status_code, headers=getattr(exc, "headers", None),
        )

    @app.exception_handler(RequestValidationError)
    async def validacao_erro(request: Request, exc: RequestValidationError):
        erros = [
            {"campo": ".".join(str(p) for p in e["loc"][1:]) or str(e["loc"][0]),
             "mensagem": e["msg"]}
            for e in exc.errors()  # sem o valor enviado: evita ecoar dados do cliente
        ]
        return JSONResponse(
            {"detail": "parâmetros inválidos", "codigo": "validacao", "erros": erros},
            status_code=422,
        )

    @app.exception_handler(OperationalError)
    async def banco_erro(request: Request, exc: OperationalError):
        log.error("banco indisponível: %s", type(exc).__name__)
        return JSONResponse(
            {"detail": "serviço temporariamente indisponível", "codigo": "indisponivel"},
            status_code=503,
        )

    @app.exception_handler(Exception)
    async def erro_interno(request: Request, exc: Exception):
        log.exception("erro não tratado em %s %s", request.method, request.url.path)
        # Esta resposta sai por fora dos middlewares: o identificador é posto aqui.
        rid = getattr(request.state, "request_id", None)
        return JSONResponse(
            {"detail": "erro interno", "codigo": "erro_interno"}, status_code=500,
            headers={"X-Request-ID": rid} if rid else None,
        )
