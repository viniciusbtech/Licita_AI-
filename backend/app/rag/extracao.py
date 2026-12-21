"""Extração de texto de PDF com número de página (T097–T098)."""

import io
import re
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.errors import PyPdfError

_ESPACOS = re.compile(r"\s+")
MIN_CHARS_PAGINA = 30


class PDFInvalido(Exception):
    """Arquivo que não é um PDF legível (ou está protegido por senha)."""


@dataclass(frozen=True)
class Pagina:
    numero: int  # começa em 1
    texto: str


def limpar(texto: str) -> str:
    """Remove NUL (o PostgreSQL rejeita) e normaliza espaços."""
    return _ESPACOS.sub(" ", texto.replace("\x00", " ")).strip()


def validar_cabecalho(conteudo: bytes) -> None:
    if b"%PDF-" not in conteudo[:1024]:
        raise PDFInvalido("o arquivo não é um PDF")


def extrair(conteudo: bytes) -> list[Pagina]:
    validar_cabecalho(conteudo)
    try:
        leitor = PdfReader(io.BytesIO(conteudo))
        if leitor.is_encrypted:
            raise PDFInvalido("PDF protegido por senha")
        paginas = []
        for i, p in enumerate(leitor.pages, start=1):
            try:
                texto = limpar(p.extract_text() or "")
            except Exception:  # noqa: BLE001 - uma página ruim não derruba o documento
                texto = ""
            paginas.append(Pagina(i, texto))
    except PDFInvalido:
        raise
    except (PyPdfError, ValueError, OSError, KeyError, TypeError, RecursionError) as exc:
        raise PDFInvalido("PDF corrompido ou ilegível") from exc
    if not paginas:
        raise PDFInvalido("PDF sem páginas")
    return paginas


def tem_texto_util(paginas: list[Pagina]) -> bool:
    """PDF escaneado (só imagem) quase não tem texto: exige texto em ≥ 20% das páginas."""
    com_texto = sum(1 for p in paginas if len(p.texto) >= MIN_CHARS_PAGINA)
    return com_texto >= max(1, len(paginas) // 5)
