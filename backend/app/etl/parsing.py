"""Funções puras de limpeza e conversão de valores."""
import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation


class ValorInvalido(ValueError):
    pass


def sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto)
    return "".join(c for c in decomposto if unicodedata.category(c) != "Mn")


def limpar_texto(valor: object) -> str:
    """Remove espaços nas pontas e repetidos; None vira ''."""
    if valor is None:
        return ""
    return re.sub(r"\s+", " ", str(valor)).strip()


def parse_moeda(valor: object) -> Decimal | None:
    """'R$ 1.250,00' -> Decimal('1250.00'); '21713.00' -> Decimal('21713.00'); '' -> None."""
    if isinstance(valor, Decimal):
        return valor.quantize(Decimal("0.01"))
    if isinstance(valor, int | float):
        return Decimal(str(valor)).quantize(Decimal("0.01"))
    s = limpar_texto(valor).replace("R$", "").replace(" ", "")
    if not s:
        return None
    if "," in s:  # formato brasileiro: ponto = milhar, vírgula = decimal
        s = s.replace(".", "").replace(",", ".")
    elif s.count(".") > 1:  # 1.250.000 sem decimais
        s = s.replace(".", "")
    try:
        d = Decimal(s)
    except InvalidOperation as exc:
        raise ValorInvalido(f"valor monetário inválido: {valor!r}") from exc
    if not d.is_finite():
        raise ValorInvalido(f"valor monetário inválido: {valor!r}")
    return d.quantize(Decimal("0.01"))


def parse_data(valor: object) -> date | None:
    """Aceita AAAA-MM-DD, DD/MM/AAAA, datetime e date. Vazio -> None. Data civil, sem fuso."""
    if isinstance(valor, datetime):
        return valor.date()
    if isinstance(valor, date):
        return valor
    s = limpar_texto(valor)
    if not s:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
        try:
            return datetime.strptime(s[:10], fmt).date()
        except ValueError:
            continue
    raise ValorInvalido(f"data inválida: {valor!r}")


_MODALIDADES = {"pregao": "Pregão", "dispensa": "Dispensa", "inexigibilidade": "Inexigibilidade"}
_TIPOS = {"bens": "BENS", "servicos": "SERVIÇOS", "servico": "SERVIÇOS"}


def norm_modalidade(valor: object) -> str:
    chave = sem_acento(limpar_texto(valor)).lower()
    if chave not in _MODALIDADES:
        raise ValorInvalido(f"modalidade desconhecida: {valor!r}")
    return _MODALIDADES[chave]


def norm_tipo(valor: object) -> str:
    chave = sem_acento(limpar_texto(valor)).lower()
    if chave not in _TIPOS:
        raise ValorInvalido(f"tipo desconhecido: {valor!r}")
    return _TIPOS[chave]


def norm_upper(valor: object) -> str:
    return limpar_texto(valor).upper()
