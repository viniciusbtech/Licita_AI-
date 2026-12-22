"""Limite de requisições por IP em janela deslizante (T126, RF13).

Os contadores ficam em memória: valem por processo e zeram ao reiniciar a API. O IP é o da conexão
(`scope["client"]`); atrás de proxy, o uvicorn só aceita `X-Forwarded-For` dos endereços listados
em `FORWARDED_ALLOW_IPS`, então o cliente não consegue forjar o próprio IP.

Em hospedagem cujo proxy apenas acrescenta ao `X-Forwarded-For` enviado pelo cliente (Render), use
`IP_HEADER` com um cabeçalho que a borda sempre sobrescreve, como `cf-connecting-ip`.
"""

import ipaddress
import math
import time
from collections import deque

from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.types import ASGIApp, Receive, Scope, Send

from app.config import Settings, settings

ISENTAS = ("/health", "/health/db")
FAXINA_S = 300


def _cliente(scope: Scope, cabecalho: str = "") -> str:
    host = (scope.get("client") or ("desconhecido", 0))[0]
    if cabecalho:
        valor = Headers(scope=scope).get(cabecalho, "").strip()
        try:
            host = str(ipaddress.ip_address(valor))
        except ValueError:
            pass  # ausente ou inválido: vale o IP da conexão
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return host
    # Um assinante IPv6 costuma receber um /64 inteiro: conta como um cliente só.
    if ip.version == 6:
        return str(ipaddress.ip_network(f"{ip}/64", strict=False))
    return host


def _regras(metodo: str, caminho: str, cfg: Settings) -> tuple[str, list[tuple[int, int]]]:
    """Nome do contador e suas regras (máximo, janela em segundos)."""
    caminho = caminho.rstrip("/")
    if metodo == "POST" and caminho in ("/chat", "/chat/documentos"):
        return "chat", [(cfg.limite_chat_min, 60), (cfg.limite_chat_dia, 86_400)]
    if metodo == "POST" and caminho == "/auth/login":
        return "login", [(cfg.limite_login_5min, 300)]
    if caminho == "/processos/exportar.csv":
        return "exportar", [(cfg.limite_exportar_min, 60)]
    return "geral", [(cfg.limite_geral_min, 60)]


class Limitador:
    def __init__(self, relogio=time.monotonic):
        self.relogio = relogio
        self._usos: dict[tuple[str, str], deque[float]] = {}
        self._faxina = 0.0

    def limpar(self) -> None:
        self._usos.clear()

    def _descartar_inativos(self, agora: float) -> None:
        if agora - self._faxina < FAXINA_S:
            return
        self._faxina = agora
        for chave, usos in list(self._usos.items()):
            janela = 86_400 if chave[0] == "chat" else 300
            if not usos or agora - usos[-1] >= janela:
                del self._usos[chave]

    def registrar(self, nome: str, cliente: str, regras: list[tuple[int, int]]) -> int:
        """Registra o uso e devolve 0, ou os segundos de espera (sem registrar)."""
        agora = self.relogio()
        self._descartar_inativos(agora)
        usos = self._usos.setdefault((nome, cliente), deque())
        maior = max(janela for _, janela in regras)
        while usos and agora - usos[0] >= maior:
            usos.popleft()
        espera = 0.0
        for maximo, janela in regras:
            recentes = [t for t in usos if agora - t < janela]
            if len(recentes) >= maximo:
                # libera quando o uso mais antigo que ainda excede o teto sair da janela
                libera = recentes[len(recentes) - maximo] if maximo > 0 else agora
                espera = max(espera, libera + janela - agora)
        if espera > 0:
            return max(1, math.ceil(espera))
        usos.append(agora)
        return 0


limitador = Limitador()


class LimiteRequisicoes:
    def __init__(self, app: ASGIApp):
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if (
            scope["type"] == "http"
            and settings.limite_ativo
            and scope["method"] != "OPTIONS"
            and scope["path"] not in ISENTAS
        ):
            nome, regras = _regras(scope["method"], scope["path"], settings)
            espera = limitador.registrar(nome, _cliente(scope, settings.ip_header), regras)
            if espera:
                resposta = JSONResponse(
                    {"detail": "muitas requisições; tente novamente mais tarde",
                     "codigo": "limite_excedido"},
                    status_code=429,
                    headers={"Retry-After": str(espera)},
                )
                await resposta(scope, receive, send)
                return
        await self.app(scope, receive, send)
