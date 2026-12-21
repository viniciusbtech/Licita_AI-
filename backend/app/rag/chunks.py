"""Divisão em trechos que preservam a página de origem (T099).

Um trecho nunca atravessa páginas: assim a citação "documento, página N" é exata.
"""

from dataclasses import dataclass

from app.rag.config import rag_settings
from app.rag.extracao import Pagina

MIN_CHARS = 40
_QUEBRAS = (". ", "; ", ": ", "? ", "! ", ", ", " ")


@dataclass(frozen=True)
class Trecho:
    ordem: int
    pagina: int
    texto: str


def _corte(texto: str, ini: int, fim: int) -> int:
    """Melhor ponto de corte em (ini, fim]: fim de frase, senão espaço; nunca no meio da palavra."""
    if fim >= len(texto):
        return len(texto)
    piso = ini + (fim - ini) * 6 // 10
    for sep in _QUEBRAS:
        pos = texto.rfind(sep, piso, fim)
        if pos != -1:
            return pos + len(sep.rstrip())
    return fim


def dividir_pagina(texto: str, alvo: int, sobreposicao: int) -> list[str]:
    if len(texto) <= alvo:
        return [texto] if len(texto) >= MIN_CHARS else []
    pedacos, ini = [], 0
    while ini < len(texto):
        fim = _corte(texto, ini, min(ini + alvo, len(texto)))
        if fim <= ini:
            fim = min(ini + alvo, len(texto))
        pedaco = texto[ini:fim].strip()
        if len(pedaco) >= MIN_CHARS:
            pedacos.append(pedaco)
        if fim >= len(texto):
            break
        ini = max(fim - sobreposicao, ini + 1)
        # começa na próxima palavra inteira
        espaco = texto.find(" ", ini, fim)
        if espaco != -1:
            ini = espaco + 1
    return pedacos


def dividir(
    paginas: list[Pagina],
    alvo: int | None = None,
    sobreposicao: int | None = None,
) -> list[Trecho]:
    alvo = alvo or rag_settings.rag_chunk_chars
    sobreposicao = rag_settings.rag_chunk_overlap if sobreposicao is None else sobreposicao
    if sobreposicao >= alvo:
        raise ValueError("a sobreposição deve ser menor que o tamanho do trecho")
    trechos: list[Trecho] = []
    for p in paginas:
        for texto in dividir_pagina(p.texto, alvo, sobreposicao):
            trechos.append(Trecho(len(trechos), p.numero, texto))
    return trechos
