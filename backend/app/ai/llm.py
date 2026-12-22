"""Adaptador de LLM com timeout e limite de consumo (T080)."""

import json
import re
import threading
import time
from dataclasses import dataclass
from datetime import date
from typing import Protocol

import httpx

from app.ai.config import AISettings, ai_settings
from app.ai.metricas import Chamada, medir

URL_BASE = "https://generativelanguage.googleapis.com/v1beta/models"
# Sobrecarga e limite por minuto costumam passar em segundos.
TRANSITORIOS = {429, 500, 503}
ESPERAS_S = (2.0, 5.0)


class LLMIndisponivel(Exception):
    """Provedor não configurado, fora do ar, lento ou com resposta inválida."""


class LimiteExcedido(Exception):
    """Teto diário de consumo atingido."""


@dataclass(frozen=True)
class RespostaLLM:
    dados: dict
    tokens_entrada: int = 0
    tokens_saida: int = 0
    latencia_ms: int = 0
    modelo: str = "simulado"


class LLM(Protocol):
    def gerar_json(self, sistema: str, pergunta: str, esquema: dict) -> RespostaLLM: ...


class Orcamento:
    """Contador diário em memória. Zera na virada do dia ou quando a API reinicia."""

    def __init__(self, max_chamadas: int, max_tokens: int) -> None:
        self.max_chamadas = max_chamadas
        self.max_tokens = max_tokens
        self._dia = date.today()
        self.chamadas = 0
        self.tokens = 0
        self._trava = threading.Lock()

    def reservar(self, unidades: int = 1) -> None:
        """`unidades`: quanto do teto de chamadas este pedido gasta (ex.: textos de um lote)."""
        with self._trava:
            if date.today() != self._dia:
                self._dia, self.chamadas, self.tokens = date.today(), 0, 0
            if self.chamadas + unidades > self.max_chamadas or self.tokens >= self.max_tokens:
                raise LimiteExcedido
            self.chamadas += unidades

    def consumir(self, tokens: int) -> None:
        with self._trava:
            self.tokens += tokens


orcamento = Orcamento(ai_settings.llm_max_chamadas_dia, ai_settings.llm_max_tokens_dia)


_ESPERA_SUGERIDA = re.compile(r"retry in ([0-9.]+)s", re.IGNORECASE)


def _espera_sugerida(r: httpx.Response) -> float | None:
    achado = _ESPERA_SUGERIDA.search(r.text)
    return float(achado.group(1)) if achado else None


def post_gemini(
    cfg: AISettings,
    caminho: str,
    corpo: dict,
    http: httpx.Client | None,
    esperar_cota_s: float = 0,
) -> dict:
    """POST ao Gemini. `esperar_cota_s` > 0 (só ingestão em lote) aceita aguardar o tempo que o
    provedor pede quando a cota por minuto acaba; o chat público nunca espera assim."""
    chave = cfg.llm_api_key.get_secret_value()
    if not chave:
        raise LLMIndisponivel("LLM_API_KEY não definida")
    cliente = http or httpx.Client()
    try:
        esperas = list(ESPERAS_S)
        aguardado = 0.0
        while True:
            # A chave vai no cabeçalho, nunca na URL (URLs aparecem em logs).
            r = cliente.post(
                f"{URL_BASE}/{caminho}",
                json=corpo,
                headers={"x-goog-api-key": chave},
                timeout=cfg.llm_timeout_s,
            )
            if r.status_code not in TRANSITORIOS:
                break
            pedida = _espera_sugerida(r) if r.status_code == 429 else None
            if pedida is not None and aguardado + pedida + 1 <= esperar_cota_s:
                aguardado += pedida + 1
                time.sleep(pedida + 1)
            elif esperas:
                time.sleep(esperas.pop(0))
            else:
                break
        r.raise_for_status()
        return r.json()
    except httpx.HTTPStatusError as exc:
        raise LLMIndisponivel(f"provedor respondeu HTTP {exc.response.status_code}") from exc
    except (httpx.HTTPError, ValueError) as exc:
        raise LLMIndisponivel(f"falha na chamada: {type(exc).__name__}") from exc
    finally:
        if http is None:
            cliente.close()


class GeminiLLM:
    def __init__(
        self,
        cfg: AISettings = ai_settings,
        http: httpx.Client | None = None,
        limite: Orcamento = orcamento,
    ) -> None:
        self.cfg, self.http, self.limite = cfg, http, limite

    def gerar_json(self, sistema: str, pergunta: str, esquema: dict) -> RespostaLLM:
        with medir("gerar", self.cfg.llm_model) as chamada:
            return self._gerar(sistema, pergunta, esquema, chamada)

    def _gerar(
        self, sistema: str, pergunta: str, esquema: dict, chamada: Chamada
    ) -> RespostaLLM:
        self.limite.reservar()
        inicio = time.monotonic()
        corpo = {
            "systemInstruction": {"parts": [{"text": sistema}]},
            "contents": [{"role": "user", "parts": [{"text": pergunta}]}],
            "generationConfig": {
                "responseMimeType": "application/json",
                "responseSchema": esquema,
                "maxOutputTokens": self.cfg.llm_max_output_tokens,
                "temperature": self.cfg.llm_temperature,
            },
        }
        dados = post_gemini(self.cfg, f"{self.cfg.llm_model}:generateContent", corpo, self.http)
        uso = dados.get("usageMetadata", {})
        entrada = uso.get("promptTokenCount", 0)
        saida = uso.get("candidatesTokenCount", 0) + uso.get("thoughtsTokenCount", 0)
        self.limite.consumir(entrada + saida)
        chamada.tokens_entrada, chamada.tokens_saida = entrada, saida
        try:
            partes = dados["candidates"][0]["content"]["parts"]
            conteudo = json.loads("".join(p.get("text", "") for p in partes))
            if not isinstance(conteudo, dict):
                raise ValueError
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise LLMIndisponivel("resposta do provedor em formato inesperado") from exc
        latencia = int((time.monotonic() - inicio) * 1000)
        return RespostaLLM(conteudo, entrada, saida, latencia, self.cfg.llm_model)


class _NaoSuportado:
    def gerar_json(self, sistema: str, pergunta: str, esquema: dict) -> RespostaLLM:
        raise LLMIndisponivel(f"provedor não suportado: {ai_settings.llm_provider}")


def get_llm() -> LLM:
    if ai_settings.llm_provider.strip().lower() in ("", "gemini"):
        return GeminiLLM()
    return _NaoSuportado()
