"""Conta somente leitura, limites e avaliação determinística no dataset sintético (T084–T093).

Precisa de um banco com data/mock importado e DATA_BASE=2026-12-01; sem isso, é pulado.
"""

import pytest

from app.ai.evals.avaliar import LLMReferencia, rodar
from app.ai.executor import ConsultaDemorada, ConsultaFalhou, executar

pytestmark = pytest.mark.integration


@pytest.fixture(scope="module", autouse=True)
def dataset():
    try:
        r = executar("SELECT COUNT(*) FROM v_processos WHERE natureza_dados = 'SINTÉTICO'")
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"banco indisponível: {type(exc).__name__}")
    if r.linhas[0][0] != 300:
        pytest.skip("dataset sintético não carregado")


# Estes SQLs vão direto ao executor, sem validador: provam a segunda barreira.
@pytest.mark.parametrize(
    "sql",
    [
        "SELECT * FROM usuario",
        "SELECT * FROM processo",
        "SELECT * FROM documento",
        "SELECT pg_read_file('/etc/passwd')",
        "WITH x AS (DELETE FROM v_processos RETURNING *) SELECT * FROM x",
    ],
)
def test_banco_recusa_mesmo_sem_validador(sql):
    with pytest.raises(ConsultaFalhou):
        executar(sql)


def test_timeout_cancela():
    with pytest.raises(ConsultaDemorada):
        executar("SELECT pg_sleep(5)", timeout_ms=200)
    assert executar("SELECT 1 AS um").linhas == [[1]]


def test_limite_de_linhas_e_percentual():
    r = executar("SELECT numero_processo FROM v_processos WHERE objeto ILIKE '%%'", max_linhas=7)
    assert len(r.linhas) == 7 and r.truncado


def test_perguntas_de_referencia():
    falhas = [x for x in rodar(LLMReferencia) if not x["ok"]]
    assert not falhas
