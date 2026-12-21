"""Importa os arquivos de data/sample (CSV e XLSX) e confere os resultados esperados."""
import os
from pathlib import Path

import pytest
from sqlalchemy import create_engine, text

from app.etl.loader import importar

AMOSTRAS = Path(__file__).resolve().parents[2] / "data" / "sample"
pytestmark = [
    pytest.mark.integration,
    pytest.mark.skipif(not AMOSTRAS.exists(), reason="data/sample ausente"),
]


@pytest.fixture()
def conn():
    engine = create_engine(os.environ["DATABASE_URL"])
    with engine.connect() as c:
        tx = c.begin()
        c.execute(text("DELETE FROM processo"))
        yield c
        tx.rollback()


@pytest.mark.parametrize("ext", ["csv", "xlsx"])
def test_amostra_valida(conn, ext):
    arq = AMOSTRAS / f"amostra_valida.{ext}"
    r = importar(conn, arq.name, arq.read_bytes(), ext.upper())
    assert (r.linhas_lidas, r.inseridos, r.com_erro) == (6, 6, 0)
    valor = conn.execute(
        text("SELECT valor_estimado FROM processo WHERE numero_processo='AMOSTRA-PE-001/2026'")
    ).scalar_one()
    assert str(valor) == "1250000.00"


@pytest.mark.parametrize("ext", ["csv", "xlsx"])
def test_amostra_invalida(conn, ext):
    arq = AMOSTRAS / f"amostra_invalida.{ext}"
    r = importar(conn, arq.name, arq.read_bytes(), ext.upper())
    assert (r.linhas_lidas, r.inseridos, r.ignorados, r.com_erro) == (10, 3, 1, 6)
    linhas = conn.execute(
        text("SELECT linha FROM erro_importacao WHERE lote_id=:l ORDER BY linha"), {"l": r.lote_id}
    ).scalars().all()
    assert linhas == [3, 4, 5, 6, 7, 8]
    grupo = conn.execute(
        text("SELECT grupo_situacao FROM v_processos WHERE numero_processo='INV-IN-008/2026'")
    ).scalar_one()
    assert grupo == "DESCONHECIDO"
