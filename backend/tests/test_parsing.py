from datetime import date
from decimal import Decimal

import pytest

from app.etl import parsing as p


@pytest.mark.parametrize("bruto,esperado", [
    ("R$ 1.250,00", Decimal("1250.00")),
    ("1.250,5", Decimal("1250.50")),
    ("21713.00", Decimal("21713.00")),
    ("1.250.000", Decimal("1250000.00")),
    ("0", Decimal("0.00")),
    ("", None),
    (None, None),
    (12.3, Decimal("12.30")),
])
def test_parse_moeda(bruto, esperado):
    assert p.parse_moeda(bruto) == esperado


@pytest.mark.parametrize("bruto", ["abc", "R$ x", "NaN", "Infinity"])
def test_parse_moeda_invalida(bruto):
    with pytest.raises(p.ValorInvalido):
        p.parse_moeda(bruto)


@pytest.mark.parametrize("bruto,esperado", [
    ("2026-12-01", date(2026, 12, 1)),
    ("01/12/2026", date(2026, 12, 1)),
    ("2026-12-01 10:30:00", date(2026, 12, 1)),
    ("", None),
])
def test_parse_data(bruto, esperado):
    assert p.parse_data(bruto) == esperado


@pytest.mark.parametrize("bruto", ["31/02/2026", "2026-13-01", "ontem"])
def test_parse_data_impossivel(bruto):
    with pytest.raises(p.ValorInvalido):
        p.parse_data(bruto)


def test_normalizacao():
    assert p.norm_modalidade(" PREGAO ") == "Pregão"
    assert p.norm_tipo("servicos") == "SERVIÇOS"
    assert p.norm_upper("  pgf  ") == "PGF"
    with pytest.raises(p.ValorInvalido):
        p.norm_modalidade("concorrência")
